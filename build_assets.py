"""Validate game.html and build the self-contained browser download."""
import argparse
import base64
import json
import re
import sys

from PIL import Image
from game_version import GAME
from graphics import MIME, REGISTRY, registered_files


def check_references(html, keys):
    # External images must go through GRAPHICS. Inline SVG references stay local.
    markup = html.partition('<script>')[0]
    if (re.search(r'\b(?:src|srcset|poster)\s*=|<link\b[^>]*\bhref\s*=', markup, re.I)
            or re.search(r"""<(?:use|image)\b[^>]*\bhref\s*=\s*(?!["']#)""", markup, re.I)
            or re.search(r'\burl\((?!#)|@import\b', markup, re.I)
            or re.search(r"""data:image/|\.src\s*=\s*["'](?!sounds/)""", html, re.I)):
        raise ValueError('Unregistered or embedded image reference in game.html')
    required = set(re.findall(r"GRAPHICS\['([^']+)'\]", html))
    required.update(f'{group}.{name}' for group, name in
                    re.findall(r'var\(--(ui|event|skill)-([a-z0-9-]+)\)', html))
    if 'const RULES={' not in html:
        raise ValueError('Cannot find the mechanic definitions')
    rules = html.split('const RULES={', 1)[1].split('};', 1)[0]
    for key in re.findall(r'^([a-z]+):\[', rules, re.M):
        group = 'event' if key in ('fear', 'surrender', 'scare') else 'skill'
        required.add(f'{group}.{key}')
    if missing := required - keys:
        raise ValueError(f'Missing graphic IDs: {sorted(missing)}')
    for key in sorted(keys - required):
        print(f'Warning: potentially unused graphic ID: {key}', file=sys.stderr)


def standalone(game=GAME):
    html = game.read_text(encoding='utf-8')
    files = registered_files(game)
    check_references(html, files.keys())
    urls = {}
    for key, path in files.items():
        with Image.open(path) as image:
            if image.format.lower() != path.suffix[1:]:
                raise ValueError(f'Incorrect format: {path}')
            image.load()
        encoded = base64.b64encode(path.read_bytes()).decode('ascii')
        urls[key] = f'data:{MIME[path.suffix]};base64,{encoded}'
    for path in sorted((game.parent / 'assets').rglob('*')):
        if path.suffix in MIME and path not in files.values():
            print(f'Warning: unregistered artwork: {path.name}', file=sys.stderr)
    start, end = REGISTRY.search(html).span(1)
    return ('<!-- Generated from game.html by build_assets.py. Do not edit. -->\n'
            + html[:start] + json.dumps(urls, indent=1) + html[end:])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Reject a stale browser download')
    args = parser.parse_args()
    output = GAME.with_name('fortune-chess.html')
    content = standalone()
    if args.check:
        if not output.exists() or output.read_text(encoding='utf-8') != content:
            raise SystemExit('Stale fortune-chess.html. Run python build_assets.py')
    else:
        output.write_text(content, encoding='utf-8', newline='\n')
