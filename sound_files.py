"""Optional audio assets shared by the launcher, LAN guest and desktop build."""
import json
import os
import re


CUES = (
    'move', 'capture', 'castle', 'promotion', 'victory', 'draw',
    'fear', 'scare', 'surrender', 'brutal', 'inspire', 'brave',
    'swift', 'eloquent', 'prophet',
)
FORMATS = {'mp3': 'audio/mpeg', 'wav': 'audio/wav', 'ogg': 'audio/ogg'}
FILENAMES = {f'{cue}.{ext}' for cue in CUES for ext in FORMATS}


def available_files(folder):
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir()
                  if p.name in FILENAMES and p.is_file() and not p.is_symlink())


def with_sound_files(html, folder):
    names = [path.name for path in available_files(folder)]
    manifest = json.dumps(names).encode('ascii')
    return html.replace(b'const SOUND_FILES=null;', b'const SOUND_FILES=' + manifest + b';', 1)


def serve_sound(handler, folder):
    # Never join an arbitrary request path to the host's filesystem.
    name = handler.path.removeprefix('/sounds/')
    if name not in FILENAMES:
        return handler.send_error(404)
    path = folder / name
    try:
        if path.is_symlink() or not path.is_file():
            return handler.send_error(404)
        file = path.open('rb')
    except OSError:
        return handler.send_error(404)

    with file:
        send_range(handler, file, path.suffix)


def send_range(handler, file, suffix):
    # Safari probes media with a small byte range before starting playback.
    size = os.fstat(file.fileno()).st_size
    start, end = 0, size - 1
    match = re.fullmatch(r'bytes=([0-9]{1,18})-([0-9]{0,18})', handler.headers.get('Range', ''))
    if match:
        start = int(match[1])
        if match[2]:
            end = min(end, int(match[2]))
        if start > end:
            handler.send_response(416)
            handler.send_header('Content-Range', f'bytes */{size}')
            handler.end_headers()
            return
    handler.send_response(206 if match else 200)
    if match:
        handler.send_header('Content-Range', f'bytes {start}-{end}/{size}')
    handler.send_header('Content-Type', FORMATS[suffix[1:]])
    handler.send_header('Accept-Ranges', 'bytes')
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.send_header('Content-Length', str(end - start + 1))
    handler.end_headers()
    file.seek(start)
    remaining = end - start + 1
    while remaining:
        chunk = file.read(min(remaining, 64 * 1024))
        if not chunk:
            break
        handler.wfile.write(chunk)
        remaining -= len(chunk)
