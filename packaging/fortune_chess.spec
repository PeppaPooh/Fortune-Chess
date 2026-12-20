# -*- mode: python ; coding: utf-8 -*-
"""Run from the project root with pyinstaller packaging/fortune_chess.spec."""
from pathlib import Path
import re
import sys

assets = Path(SPECPATH).resolve()
project = assets.parent
sys.path.insert(0, str(project))
from sound_files import available_files
from bot_models import MODEL_DIR, ASSETS
from opening_books import BOOK_DIR, BOOKS, verified
mac = sys.platform == "darwin"
windows = sys.platform == "win32"
name = "Fortune Chess"
game = project / "fortune-chess.html"
version = re.search(r"Fortune Chess v(\d+\.\d+\.\d+)", game.read_text(encoding="utf-8")).group(1)
staging = project / "build" / "lc0"
engine = staging / ("lc0.exe" if windows else "lc0")
for required in (engine, staging / "COPYING", staging / "COPYING.MPL2", staging / "NOTICE.txt"):
    if not required.is_file():
        raise SystemExit(f"Missing {required}. Run python packaging/build_lc0.py first.")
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
    *[(str(f), "licenses/lc0") for f in staging.iterdir() if f.is_file() and f != engine],
    (str(game), "."),
    *[(str(path), "sounds") for path in available_files(project / "sounds")],
    (str(project / "dialogue-defaults.json"), "."),
    (str(project / "LICENSE.txt"), "."),
    (str(project / "README.md"), "."),
    (str(project / "vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt"), "licenses/python-chess"),
    *[(str(project / f"maia-{rating}.pb.gz"), ".") for rating in (1200, 1500, 1800)],
]
a = Analysis(
    [str(project / "server.py")],
    pathex=[str(project / "vendor")],
    datas=resources,
    hiddenimports=["chess", "chess.engine", "tkinter", "tkinter.ttk"],
    binaries=[(str(engine), "engine")],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=name,
    icon=str(assets / "icon.ico") if windows else None,
    console=False,
    upx=False,
)
folder = COLLECT(exe, a.binaries, a.datas, name=name, upx=False)
if mac:
    app = BUNDLE(
        folder, name=name + ".app",
        icon=str(assets / "icon.icns"),
        bundle_identifier="org.fortunechess.game",
        version=version,
        info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": version},
    )
