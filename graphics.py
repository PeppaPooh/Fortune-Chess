"""The source page's JSON registry is also the desktop and LAN allowlist."""
from functools import lru_cache
import json
import os
import re
from shutil import copyfileobj

from game_version import GAME

MIME = {'.png': 'image/png', '.webp': 'image/webp'}
REGISTRY = re.compile(r'^const GRAPHICS = (\{.*?^\});', re.M | re.S)


def unique_ids(pairs):
    result = {}
    for key, name in pairs:
        if key in result or not re.fullmatch(r'[a-z]+\.[a-z][a-z0-9-]*', key):
            raise ValueError(f'Duplicate or invalid graphic ID: {key}')
        if not isinstance(name, str) or not re.fullmatch(r'assets/(?:[a-z0-9-]+/)+[a-z0-9-]+\.(?:png|webp)', name):
            raise ValueError(f'Invalid asset path for {key}: {name}')
        result[key] = name
    return result


def registry(html):
    matches = REGISTRY.findall(html)
    if len(matches) != 1:
        raise ValueError('Expected one GRAPHICS registry')
    return json.loads(matches[0], object_pairs_hook=unique_ids)


def registered_files(game):
    files = {}
    folders = {}
    for key, name in registry(game.read_text(encoding='utf-8')).items():
        path = game.parent
        for part in name.split('/'):
            # Check exact case even on macOS and Windows.
            if path not in folders:
                folders[path] = {entry.name for entry in path.iterdir()}
            if part not in folders[path] or (path / part).is_symlink():
                raise ValueError(f'Missing, mis-cased or linked asset: {name}')
            path /= part
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f'Invalid asset: {name}')
        files[key] = path
    return files


@lru_cache(maxsize=1)
def routes():
    return {'/' + path.relative_to(GAME.parent).as_posix(): path
            for path in registered_files(GAME).values()}


def serve_graphic(handler):
    try:
        path = routes().get(handler.path)
        if path is None or path.resolve(strict=True) != path:
            return handler.send_error(404)
        file = path.open('rb')
    except (OSError, ValueError, RuntimeError):
        return handler.send_error(404)
    with file:
        handler.send_response(200)
        handler.send_header('Content-Type', MIME[path.suffix])
        handler.send_header('Content-Length', str(os.fstat(file.fileno()).st_size))
        handler.send_header('X-Content-Type-Options', 'nosniff')
        handler.send_header('Cache-Control', 'private, no-cache')
        handler.end_headers()
        copyfileobj(file, handler.wfile)
