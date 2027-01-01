'use strict';

const { app, BrowserWindow, dialog, Menu, shell } = require('electron');
const { spawn } = require('node:child_process');
const { join } = require('node:path');
const { createInterface } = require('node:readline');

const windows = process.platform === 'win32';
const smoke = process.argv.includes('--smoke-test');
let backend, window, starting, deadline;
let stopping = false;
let closing = false;
let exitCode = 0;

function stop() {
  if (stopping) return;
  stopping = true;
  clearTimeout(starting);
  if (!backend) return app.exit(exitCode);
  // The pipe belongs to this main process alone. EOF is also the crash path.
  backend.stdin.end();
  deadline = setTimeout(() => {
    exitCode = 1;
    if (windows) backend.kill(); // The server's Job Object includes Stockfish.
    else killGroup(backend.pid);
  }, 8000);
}

function killGroup(pid) {
  if (!pid || windows) return;
  try { process.kill(-pid, 'SIGKILL'); }
  catch (error) { if (error.code !== 'ESRCH') console.error(error); }
}

function fail(error) {
  if (stopping) return;
  exitCode = 1;
  console.error(error);
  if (!smoke) dialog.showErrorBox('Fortune Chess', error.message);
  stop();
}

function startServer() {
  const exe = join(process.resourcesPath, 'fortune-server', windows ? 'fortune-server.exe' : 'fortune-server');
  const python = process.env.PYTHON || (windows ? 'python' : 'python3');
  const child = spawn(app.isPackaged ? exe : python,
    app.isPackaged ? ['--desktop'] : [join(__dirname, '..', 'server.py'), '--desktop'],
    { windowsHide: true, detached: !windows, stdio: ['pipe', 'pipe', 'pipe'] });
  backend = child;
  child.stderr.pipe(process.stderr, { end: false });
  child.stdin.on('error', fail);
  child.once('error', fail);
  child.once('close', (code, signal) => {
    clearTimeout(deadline);
    backend = null;
    if (code !== 0) {
      killGroup(child.pid);
      exitCode = 1;
    }
    if (!stopping) return fail(new Error('Game server stopped (' + (signal || code) + ').'));
    app.exit(exitCode);
  });
  const output = createInterface({ input: child.stdout });
  output.once('line', line => {
    if (stopping) return;
    if (!/^[1-9][0-9]{0,4}$/.test(line) || Number(line) > 65535) {
      return fail(new Error('Invalid game server address.'));
    }
    openGame('http://127.0.0.1:' + line + '/').catch(fail);
  });
}

async function openGame(url) {
  window = new BrowserWindow({
    width: 1260, height: 900, minWidth: 390, minHeight: 520,
    title: 'Fortune Chess', show: false, backgroundColor: '#101d19',
    webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false }
  });
  const page = window.webContents;
  page.setWindowOpenHandler(() => ({ action: 'deny' }));
  page.session.setPermissionRequestHandler((_page, _permission, respond) => respond(false));
  page.session.setPermissionCheckHandler(() => false);
  page.on('will-navigate', event => {
    const target = event.url;
    if (target === url) return;
    event.preventDefault();
    // Preserve the user-initiated error report without permitting arbitrary schemes.
    if (target.startsWith('mailto:tfan0715@gmail.com?subject=') && target.length < 4096) {
      shell.openExternal(target).catch(console.error);
    }
  });
  page.on('will-redirect', event => event.preventDefault());
  page.on('render-process-gone', (_event, details) => fail(new Error('Game window stopped: ' + details.reason)));
  // Keep the loopback server alive until the last move reaches disk. A
  // stalled or crashed renderer must never strand the server or Stockfish.
  window.on('close', event => {
    if (stopping) return;
    event.preventDefault();
    if (closing) return;
    closing = true;
    window.hide();
    const timeout = setTimeout(stop, 4000);
    page.executeJavaScript('globalThis.flushGameSaves?.()').catch(console.error).finally(() => {
      clearTimeout(timeout);
      stop();
    });
  });
  await window.loadURL(url);
  if (stopping) return;
  if (smoke) {
    const version = await page.executeJavaScript(`(async () => {
      if (typeof require !== 'undefined' || typeof process !== 'undefined') throw Error('Renderer isolation failed');
      await document.getElementById('cover').decode();
      document.getElementById('settings').click();
      if (!document.getElementById('settingsDialog').open) throw Error('Game failed to initialize');
      // Close while the idle engine is still warm, well before its 60 s timer.
      const response = await fetch('/choose', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
          moves: ['e2e4', 'd2d4'], rating: 'warlord'
        })
      });
      if (!['e2e4', 'd2d4'].includes((await response.json()).move)) throw Error('Stockfish failed');
      return document.getElementById('gameVersion').textContent;
    })()`);
    if (app.isPackaged && version !== 'v' + app.getVersion()) throw Error('Version mismatch: ' + version);
    console.log('Electron loaded Fortune Chess ' + version);
    if (process.argv.includes('--test-quit-home') || process.argv.includes('--test-quit-mode')) {
      const mode = process.argv.includes('--test-quit-mode');
      await page.executeJavaScript(`(() => {
        document.getElementById('closeSettings').click();
        if (${mode}) document.getElementById('begin').click();
        const quit = document.getElementById('${mode ? 'quitMode' : 'quitHome'}');
        if (!quit?.offsetWidth) throw Error('Quit action unavailable');
        quit.click();
      })()`);
    } else window.close();
  } else {
    clearTimeout(starting);
    window.show();
  }
}

app.on('window-all-closed', stop);
app.on('before-quit', event => {
  if (backend) {
    event.preventDefault();
    if (window && !window.isDestroyed()) window.close();
    else stop();
  }
});
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
app.whenReady().then(() => {
  if (stopping) return;
  Menu.setApplicationMenu(process.platform === 'darwin' ? Menu.buildFromTemplate([
    { role: 'appMenu' }, { role: 'editMenu' }, { role: 'windowMenu' }
  ]) : null);
  starting = setTimeout(() => fail(new Error('Game startup timed out.')), 45000);
  startServer();
}).catch(fail);
