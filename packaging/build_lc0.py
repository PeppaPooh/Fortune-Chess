"""Build portable Lc0 with Eigen for the current machine. Run before PyInstaller."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from bot_models import MODEL_DIR, LEELA
BUILD = PROJECT / 'build'
SRC = BUILD / 'lc0-source'
OBJ = BUILD / 'lc0-objects'
OUT = BUILD / 'lc0'
LC0_REV = '8ba8aa426460bbeda452754ff7d6a9bb60bb0e54'
PROGRAM = 'lc0.exe' if os.name == 'nt' else 'lc0'


def run(*args, cwd=PROJECT):
    subprocess.run(args, cwd=cwd, check=True)


def configure_deps():
    # Supply Eigen headers directly. Windows also needs static zlib.
    # Meson verifies these tarballs before applying the local build definitions.
    sub = SRC / 'subprojects'
    for dep in ['eigen', 'zlib']:
        shutil.copyfile(PROJECT / 'packaging' / (dep + '.wrap'), sub / (dep + '.wrap'))
        dest = sub / 'packagefiles' / dep
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROJECT / 'packaging' / (dep + '.meson'), dest / 'meson.build')


def stage(binary, copying, eigen, *, source=None):
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise RuntimeError(f'Expected an executable at {binary}')
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(binary, OUT / PROGRAM)
    shutil.copyfile(copying, OUT / 'COPYING')
    shutil.copyfile(eigen / 'COPYING.MPL2', OUT / 'COPYING.MPL2')
    for license_file in eigen.glob('COPYING.*'):
        shutil.copyfile(license_file, OUT / license_file.name)
    # Check the exact runtime switches against a real network before freezing.
    result = subprocess.run(
        [str(OUT / PROGRAM), '--config=', '--backend=eigen', '--weights=' + str((MODEL_DIR / LEELA).relative_to(PROJECT))],
        cwd=PROJECT, input='uci\nquit\n', capture_output=True, text=True, check=True, timeout=30,
    )
    if 'option name Backend type combo default eigen' not in result.stdout:
        raise RuntimeError('Lc0 did not select the Eigen backend')
    archive = OUT / 'lc0-source.zip'
    archive.unlink(missing_ok=True)
    if source:
        with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
            for item in sorted(source.rglob('*')):
                rel = item.relative_to(source)
                if item.is_file() and not {'.git', 'packagecache'}.intersection(rel.parts):
                    z.write(item, 'lc0/' + rel.as_posix())
            for f in Path(__file__).parent.iterdir():
                if f.suffix in ('.meson', '.wrap', '.py'):
                    z.write(f, 'packaging/' + f.name)
    info = ('Leela Chess Zero v0.31.2, GPL-3.0-or-later\n'
            f'https://github.com/LeelaChessZero/lc0/tree/{LC0_REV}\n'
            'Eigen 3.4.0 https://gitlab.com/libeigen/eigen/-/tree/3.4.0\n'
            'Fortune Chess passes --backend=eigen to run Warlord on the CPU.\n'
            'SHA256  ' + hashlib.sha256(binary.read_bytes()).hexdigest() + '  (before signing)\n')
    if source:
        info += 'Source and build definitions in lc0-source.zip. See packaging/build_lc0.py.\n'
        if os.name == 'nt':
            info += 'Static zlib 1.3.1 https://github.com/madler/zlib/tree/v1.3.1\n'
            shutil.copyfile(source / 'subprojects/zlib-1.3.1/LICENSE', OUT / 'zlib-LICENSE')
    else:
        info += 'Homebrew build. Original build recipe in lc0.rb. Source includes the lczero-common submodule.\n'
    (OUT / 'NOTICE.txt').write_text(info, encoding='utf-8')


def build():
    BUILD.mkdir(exist_ok=True)
    if not SRC.exists():
        run('git', 'clone', '--depth=1', '--branch', 'v0.31.2',
            'https://github.com/LeelaChessZero/lc0.git', SRC)
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=SRC, text=True).strip() != LC0_REV:
        raise RuntimeError(f'Unexpected Lc0 checkout in {SRC}')
    run('git', 'submodule', 'update', '--init', '--recursive', cwd=SRC)
    configure_deps()
    # Lc0 release builds add -march=native. Optimise without targeting the CI CPU.
    flags = [
        '--buildtype=plain', '-Doptimization=2', '-Db_ndebug=true', '-Db_lto=false',
        '-Ddefault_library=static', '--force-fallback-for=eigen3',
        '-Dblas=true', '-Daccelerate=false', '-Dopenblas=false', '-Dmkl=false',
        '-Dmetal=disabled', '-Ddx=false', '-Dopencl=false', '-Dcudnn=false',
        '-Dplain_cuda=false', '-Dgtest=false', '-Dispc=false', '-Dpopcnt=false',
        '-Df16c=false', '-Dpext=false',
    ]
    if os.name == 'nt':
        # Lc0 0.31.2 uses system_clock in logging.h without including chrono.
        # Recent MSVC standard libraries no longer pull it in transitively.
        flags.extend(['--vsenv', '-Db_vscrt=mt', '-Dcpp_args=/FIchrono'])
    if (OBJ / 'meson-private/coredata.dat').exists():
        flags.append('--reconfigure')
    run('meson', 'setup', OBJ, SRC, *flags)
    run('meson', 'compile', '-C', OBJ, '-j', '3', 'lc0')
    stage(OBJ / PROGRAM, SRC / 'COPYING', SRC / 'subprojects/eigen-3.4.0', source=SRC)


if __name__ == '__main__':
    if sys.argv[1:] == ['--homebrew'] and sys.platform == 'darwin':
        prefix = Path(subprocess.check_output(['brew', '--prefix'], text=True).strip()) / 'opt'
        lc0 = prefix / 'lc0'
        # bin/lc0 is a shell script pointing to an absolute Cellar path.
        if lc0.resolve().name != '0.31.2' or not (prefix / 'eigen').resolve().name.startswith('3.4.0'):
            raise RuntimeError('Use the source build for other Homebrew versions.')
        stage(lc0 / 'libexec/lc0', lc0 / 'COPYING', prefix / 'eigen')
        shutil.copyfile(lc0 / '.brew/lc0.rb', OUT / 'lc0.rb')
    elif not sys.argv[1:]:
        build()
    else:
        raise SystemExit('Usage: python packaging/build_lc0.py [--homebrew (macOS only)]')

