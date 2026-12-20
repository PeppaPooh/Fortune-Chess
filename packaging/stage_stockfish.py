"""Stage the official Stockfish 19 release for offline play and packaging."""
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from opening_books import download

RELEASE = 'https://github.com/official-stockfish/Stockfish/releases/download/sf_19/'
DIGESTS = {
    'stockfish-linux-arm64-universal.tar.gz':
        'fe26cfd1d9db4c8af3d21e24d9ff34cacb31c1f940085a7583da11796f2bac01',
    'stockfish-linux-x86-64-universal.tar.gz':
        '9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f',
    'stockfish-macos-universal.tar.gz':
        'a1f0e3bcc5a6927a11fe6fc8e54a779754645f3c2bae2cf13420fd1957adaa77',
    'stockfish-windows-arm64-universal.zip':
        '8372ad3f0d7276deb2c70f801f541ec7db463219fc6d9c7592864e542aa4f401',
    'stockfish-windows-x86-64-universal.zip':
        '3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7',
}
OUT = PROJECT / 'build' / 'stockfish'
CACHE = PROJECT / 'build' / 'stockfish-cache'
EXE = 'stockfish.exe' if os.name == 'nt' else 'stockfish'


def release_name():
    if sys.platform == 'darwin':
        return 'stockfish-macos-universal.tar.gz'
    arch = {'x86_64': 'x86-64', 'amd64': 'x86-64', 'arm64': 'arm64',
            'aarch64': 'arm64'}[platform.machine().lower()]
    if os.name == 'nt':
        return f'stockfish-windows-{arch}-universal.zip'
    if sys.platform == 'linux':
        return f'stockfish-linux-{arch}-universal.tar.gz'
    raise SystemExit('Set STOCKFISH_PATH to a local Stockfish 19 executable on this platform.')


def release_files(path):
    # Never extract archive paths directly into the project.
    if path.suffix == '.zip':
        with ZipFile(path) as archive:
            for member in archive.infolist():
                if not member.is_dir():
                    yield member.filename, archive.read(member)
    else:
        with tarfile.open(path, 'r|gz') as archive:
            for member in archive:
                if member.isfile():
                    yield member.name, archive.extractfile(member).read()


def build_intel(folder, engine):
    # PyInstaller thins Mach-O files. Stockfish's Intel slice reads the net
    # from its ARM slice, so build an independent Intel binary with that net.
    src = folder / 'stockfish' / 'src'
    subprocess.run([engine], cwd=src, input='export_net\nquit\n', text=True, check=True)
    if not (src / 'nn-1a298aa575a0.nnue').is_file():
        raise RuntimeError('Could not export the Stockfish 19 network')
    subprocess.run(['make', '-j3', 'build', 'ARCH=x86-64', 'COMP=clang',
                    'CXX=clang++ -arch x86_64'], cwd=src, check=True)
    shutil.copy2(src / 'stockfish', engine)


def stage():
    name = release_name()
    download(CACHE, {name: (RELEASE + name, DIGESTS[name])}, max_bytes=96 * 1024 * 1024)
    OUT.mkdir(parents=True, exist_ok=True)
    intel = sys.platform == 'darwin' and platform.machine() == 'x86_64'
    with TemporaryDirectory(dir=CACHE) as tmp:
        folder = Path(tmp).resolve()
        engine = folder / 'bin' / EXE
        engine.parent.mkdir()
        source = folder / 'stockfish-source.zip'
        with ZipFile(source, 'w', ZIP_DEFLATED) as archive:
            for filename, data in release_files(CACHE / name):
                path = folder / filename
                if not path.resolve().is_relative_to(folder / 'stockfish'):
                    raise ValueError(f'Unexpected Stockfish archive path: {filename}')
                if path.name.startswith('stockfish-') and path.parent == folder / 'stockfish':
                    engine.write_bytes(data)
                    engine.chmod(0o755)
                    continue
                archive.writestr(filename, data)
                if intel or path.name in ('Copying.txt', 'AUTHORS'):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
        if intel:
            build_intel(folder, engine)
        for file in (engine, source, folder / 'stockfish' / 'Copying.txt', folder / 'stockfish' / 'AUTHORS'):
            file.replace(OUT / file.name)
    print(f'Staged {name} in {OUT}')


if __name__ == '__main__':
    stage()
