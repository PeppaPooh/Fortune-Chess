# -*- mode: python ; coding: utf-8 -*-
"""Run from the project root with pyinstaller packaging/fortune_chess.spec."""
from pathlib import Path
import sys

assets = Path(SPECPATH).resolve()
project = assets.parent
sys.path.insert(0, str(project))
from sound_files import available_files
from game_version import GAME, game_version
from graphics import registered_files
from bot_models import MODEL_DIR, ASSETS
from opening_books import BOOK_DIR, BOOKS, verified
windows = sys.platform == "win32"
name = "fortune-server"
version = game_version()
windows_version = None
if windows:
    from PyInstaller.utils.win32 import versioninfo as vi

    parts = tuple(map(int, version.split("."))) + (0,)
    windows_version = vi.VSVersionInfo(
        ffi=vi.FixedFileInfo(filevers=parts, prodvers=parts),
        kids=[
            vi.StringFileInfo([vi.StringTable("040904B0", [
                vi.StringStruct("ProductName", name),
                vi.StringStruct("FileDescription", name),
                vi.StringStruct("FileVersion", version),
                vi.StringStruct("ProductVersion", version),
            ])]),
            vi.VarFileInfo([vi.VarStruct("Translation", [1033, 1200])]),
        ],
    )
staging = project / "build" / "stockfish"
engine = staging / ("stockfish.exe" if windows else "stockfish")
for required in (engine, staging / "Copying.txt", staging / "AUTHORS", staging / "stockfish-source.zip"):
    if not required.is_file():
        raise SystemExit(f"Missing {required}. Run python packaging/stage_stockfish.py first.")
for filename, (_, digest) in ASSETS.items():
    if not verified(MODEL_DIR / filename, digest):
        raise SystemExit(f"Missing or invalid {filename}. Run python bot_models.py first.")
for filename, digest in set(BOOKS.values()):
    if not verified(BOOK_DIR / filename, digest):
        raise SystemExit(f"Missing or invalid {filename}. Run python opening_books.py first.")
resources = [
    *[(str(BOOK_DIR / filename), "books") for filename, _ in set(BOOKS.values())],
    *[(str(MODEL_DIR / filename), "models") for filename in ASSETS],
    (str(assets / "MAIA3-LICENSE.txt"), "licenses/maia3"),
    (str(project / "DEVELOPMENT.md"), "."),
    (str(project / "README.zh-CN.md"), "."),
    *[(str(f), "licenses/stockfish") for f in staging.iterdir() if f.is_file() and f != engine],
    (str(GAME), "."),
    *[(str(path), str(path.parent.relative_to(project))) for path in registered_files(GAME).values()],
    *[(str(path), "sounds") for path in available_files(project / "sounds")],
    (str(project / "dialogue-defaults.json"), "."),
    (str(project / "LICENSE.txt"), "."),
    (str(project / "README.md"), "."),
    (str(project / "vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt"), "licenses/python-chess"),
]
a = Analysis(
    [str(project / "server.py")],
    pathex=[str(project / "vendor")],
    datas=resources,
    hiddenimports=["chess", "chess.engine"],
    binaries=[(str(engine), "engine")],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=name,
    icon=str(assets / "icon.ico") if windows else None,
    version=windows_version,
    console=True,
    upx=False,
)
folder = COLLECT(exe, a.binaries, a.datas, name=name, upx=False)
