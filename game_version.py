"""Read the version embedded in the standalone game without executing JavaScript."""
import argparse
from pathlib import Path
import re

GAME = Path(__file__).resolve().with_name('fortune-chess.html')
NUMBER = r'(?:0|[1-9][0-9]{0,4})'
VERSION = rf'{NUMBER}\.{NUMBER}\.{NUMBER}'


def game_version(path=GAME, *, legacy=False):
    html = path.read_text(encoding='utf-8')
    versions = re.findall(rf"""^const GAME_VERSION\s*=\s*['"]({VERSION})['"];""", html, re.M)
    if legacy and not versions and 'const GAME_VERSION' not in html:
        # Existing build artifacts predate the shared constant.
        versions = re.findall(rf'Fortune Chess v({VERSION})</title>', html)
    if len(versions) != 1 or any(int(n) > 65535 for n in versions[0].split('.')):
        raise ValueError(f'{path} must declare one GAME_VERSION in major.minor.patch format')
    return versions[0]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive-source', type=Path, help='Game HTML from a previous build')
    parser.add_argument('--check-tag', help='Require a release tag matching the game')
    args = parser.parse_args()
    version = game_version(args.archive_source or GAME, legacy=bool(args.archive_source))
    if args.check_tag is not None and args.check_tag != 'v' + version:
        parser.error(f'Tag {args.check_tag} does not match v{version}')
    print(version)
