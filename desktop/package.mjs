import { packager } from '@electron/packager';
import { execFileSync } from 'node:child_process';
import { copyFile, cp, mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

const project = resolve(import.meta.dirname, '..');
const source = join(project, 'build', 'electron-app');
const dist = join(project, 'dist');
const mac = process.platform === 'darwin';
const { name, productName, main, devDependencies } = JSON.parse(
  await readFile(join(import.meta.dirname, 'package.json'), 'utf8'));
const version = execFileSync(process.env.PYTHON || 'python', [join(project, 'game_version.py')],
  { encoding: 'utf8' }).trim();

// Only the main process and its manifest go into app.asar.
await mkdir(source, { recursive: true });
await copyFile(join(import.meta.dirname, main), join(source, main));
await writeFile(join(source, 'package.json'), JSON.stringify({ name, productName, main, version }));
const [output] = await packager({
  dir: source, out: join(project, 'build', 'electron'), name: productName,
  electronVersion: devDependencies.electron, appVersion: version,
  win32metadata: { CompanyName: productName },
  appBundleId: 'org.fortunechess.game', icon: join(project, 'packaging', 'icon'),
  asar: true, prune: false, overwrite: true
});

const target = productName + (mac ? '.app' : '');
const bundle = mac ? join(output, target) : output;
const resources = mac ? join(bundle, 'Contents', 'Resources') : join(bundle, 'resources');
// Preserve relative links inside PyInstaller's dependency tree across extraction.
await cp(join(dist, 'fortune-server'), join(resources, 'fortune-server'),
  { recursive: true, verbatimSymlinks: true });
if (mac) {
  execFileSync('codesign', ['--force', '--deep', '--sign', '-', bundle], { stdio: 'inherit' });
}
await rm(join(dist, target), { recursive: true, force: true });
await rename(bundle, join(dist, target));
console.log('Packaged ' + target + ' v' + version);
