"""Watch a real Electron window, loopback server and Stockfish through shutdown."""
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import psutil


def exercise(command, crash):
    with TemporaryDirectory() as profile:
        args = [*command, '--smoke-test', '--user-data-dir=' + profile]
        if sys.platform == 'linux':
            args.extend(['--ozone-platform=headless', '--disable-gpu'])
        with subprocess.Popen(args, env=dict(os.environ, PYTHON=sys.executable)) as app:
            root = psutil.Process(app.pid)
            deadline = time.monotonic() + 60
            observed = set()
            engine = None
            try:
                while app.poll() is None and time.monotonic() < deadline:
                    for child in root.children(recursive=True):
                        observed.add(child)
                        try:
                            if child.name().lower() in ('stockfish', 'stockfish.exe'):
                                engine = child
                        except psutil.NoSuchProcess:
                            pass
                    if engine and crash:
                        app.kill()
                        break
                    time.sleep(.05)
                code = app.wait(timeout=10)
                assert (crash and engine) or code == 0, f'Electron exited with {code}'
                assert engine, 'Stockfish never started'
                # A container init may defer reaping zombies after a simulated crash.
                for _ in range(100):
                    live = []
                    for child in observed:
                        try:
                            if child.is_running() and child.status() != psutil.STATUS_ZOMBIE:
                                live.append(child)
                        except psutil.NoSuchProcess:
                            pass
                    if not live:
                        break
                    time.sleep(.1)
                assert not live, f'Processes still running after exit: {live}'
            finally:
                if app.poll() is None:
                    app.kill()
            print('Crash cleanup' if crash else 'Window close', 'passed for', len(observed), 'processes')


if __name__ == '__main__':
    command = sys.argv[1:]
    if not command:
        binary = subprocess.check_output(['node', '-p', "require('electron')"], cwd='desktop', text=True)
        command = [binary.splitlines()[-1], str(Path('desktop').resolve())]
    exercise(command, False)
    exercise([*command, '--test-quit-home'], False)
    exercise([*command, '--test-quit-mode'], False)
    exercise(command, True)
