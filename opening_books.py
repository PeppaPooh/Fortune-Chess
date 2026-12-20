"""Stage the CC0 Lichess Rapid books for source play and desktop packaging."""
from hashlib import sha256
from pathlib import Path
import sys

RELEASE = 'https://github.com/Dash1971/chess-opening-book-builder/releases/download/books-2026-05-v1/'
BOOK_DIR = Path(__file__).resolve().parent / ('books' if getattr(sys, 'frozen', False) else 'build/books')
# Maia rating -> nearest available Rapid pool and pinned release digest.
BOOKS = {
    600: ('lichess_900_rapid_2026-05.bin',
          '06e0100fc2429e3e50a49ab46c2c4d108f9d0c67c85988ee7ebb768d5c6a4b31'),
    1200: ('lichess_1100_rapid_2026-05.bin',
           '98d19d80c7bfe974c4166887d56bc26cca87e23424899d49fb4fdf0ca1b5f5b9'),
    1500: ('lichess_1400_rapid_2026-05.bin',
           '0840ca76d0643eb9a82cdb120e5eae38ee586426ee3b2461ec8f929c9a533ef0'),
    1800: ('lichess_1900_rapid_2026-05.bin',
           '56abc70e5291b4338356009d380e565fd85eab8067f6bf34927b5807ff231370'),
    2400: ('lichess_2100_rapid_2026-05.bin',
           'cfe80094e1f5ddea85548d0bc9e05123cb96db39b8203d5335d52f77932e3bda'),
}
BOOKS[1000] = BOOKS[600]
BOOKS[2000] = BOOKS[1800]


def verified(path, digest):
    return path.is_file() and sha256(path.read_bytes()).hexdigest() == digest


def download(directory, assets, unpack=None):
    from tempfile import NamedTemporaryFile
    from time import sleep
    from urllib.request import urlopen

    directory.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in assets.items():
        path = directory / name
        if verified(path, digest):
            continue
        print(f'Downloading {name}')
        for attempt in range(3):
            try:
                with urlopen(url, timeout=90) as response:
                    data = response.read(32 * 1024 * 1024)
                if unpack:
                    data = unpack(url, data)
                if sha256(data).hexdigest() != digest:
                    raise ValueError(f'Unexpected SHA-256 for {name}: {sha256(data).hexdigest()}')
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(2 ** attempt)
        tmp = NamedTemporaryFile(dir=directory, delete=False)
        try:
            with tmp:
                tmp.write(data)
            Path(tmp.name).replace(path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


if __name__ == '__main__':
    download(BOOK_DIR, {name: (RELEASE + name, digest) for name, digest in BOOKS.values()})
