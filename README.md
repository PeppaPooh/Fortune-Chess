<img src="packaging/icon.png" width="128" alt="Fortune Chess knight and die">

# Fortune Chess · 时运棋局

English · [简体中文](README.zh-CN.md)

**Your queen has mate in one. She has other plans.**

Fortune Chess is a local chess variant where pieces can disobey orders, defect to the enemy or return from the dead. Play a friend on the same screen or face Maia at 1200, 1500 or 1800. Every die roll is public. The battle chronicle gives the pieces a voice.

> From b8 the Black queen eyes b2. One stroke there would end the White king’s reign.
>
> *Dread of Death · White king · a1 · Roll 1 · Success*
>
> **White king** — One step more. I would see who dares.
>
> The White king bares his throat. His hand is steady. On b8, the Black queen lowers a trembling blade.
>
> **Black queen** — …Keep your crown. I shall have it in the morning.

## Play

| What you want | How to start |
| --- | --- |
| Two players, no installation | Download [fortune-chess.html](fortune-chess.html) and open the saved file in a modern browser. Both sides play on the same device. |
| Desktop launcher | From [Releases](https://github.com/PeppaPooh/Fortune-Chess/releases), choose the macOS-arm64 (Apple silicon), macOS-x64 (Intel) or Windows-x64 ZIP and extract the entire archive. On macOS, open **Fortune Chess.app**. On Windows, run **Fortune Chess.exe** from inside its folder. |
| Run from source | Use Python 3.10 or newer. In the project folder, run `python3 server.py` on macOS or Linux, or `py -3 server.py` on Windows. Mac users can also double-click [Play.command](Play.command). |

The launcher opens a local game in your default browser. Keep the launcher or terminal open while you play. Use **Quit** in the desktop launcher or press **Ctrl+C** in the terminal to stop the server. Choose the desktop ZIP to play Maia. The standalone HTML supports two players on one device.

Use the globe menu to switch the battle chronicle, dialogue and game interface between 13 languages. Each language has its own narration and exchanges for all 21 scenes. Switching languages retells the same moves and dice rolls.

English, Simplified Chinese, Spanish, French, German, Russian, Japanese, Korean, Hindi, Tagalog, Arabic, Persian and Swahili are supported.

### Play against Maia

**Desktop builds from v1.1.9 include everything needed for offline play.** Choose Maia 1200, 1500 or 1800 and pick your colour. The app includes Python, [python-chess](https://github.com/niklasf/python-chess), all three [Maia](https://github.com/CSSLab/maia-chess) models and [Leela Chess Zero (Lc0)](https://github.com/LeelaChessZero/lc0). Eigen runs the models on your CPU. No separate engine, model download or GPU setup is required.

Maia uses a one-node search on the current board. It prioritises taking the enemy king. When standard chess has no matching legal move, a labelled fallback weighs material and safety. The numbers identify the models. Skills and dice affect their strength here.

## How to win

White assigns one skill to each of the six piece types. Black follows. You can repeat skills or randomise the entire army. White moves first.

**Take the enemy king.** You may ignore check. A king that defects or flees the board can also cost you the game. A defender gets to resolve its abilities before the result is final.

- **Dread of Death.** Each enemy guarding the destination gets one die. A single 1 can stop the move and spend the turn.
- **Call to Yield.** Before a capture, each attacker controlling the target square gets a chance to recruit the defender. On success, both pieces stay put and the defender changes sides.
- **Panic.** Attacking a Fearsome piece can stop a willing attacker. A piece already refusing the order may flee the board entirely.

Open **Rules** for all seven skills and their interactions. Select a piece to inspect its abilities. Gold marks the attempted move, including a failed order. Blue marks squares affected by skills.

### Draws and special moves

**Threefold repetition automatically ends the game in a draw.** The opening counts. The same position must occur three times with the same side to move, even if the moves between occurrences differ. Castling rights, available en passant captures, pawn double steps, skills, active Brutal effects and relevant return squares must match. A refusal spends a turn. A Swift response and the interrupted attack count together once settled. Saving and resuming preserves the count.

For example, play **Nf3 Nf6 Ng1 Ng8** twice from the starting position. The opening position has now appeared three times.

- A pawn can capture **en passant** immediately after an adjacent enemy pawn advances two squares. The opportunity expires when the turn is spent.
- **Castling** works on both sides. The king and rook must be unmoved, the path clear, and the king's starting, transit and destination squares safe.
- Promote a pawn to a **queen, rook, bishop or knight**. It takes the skill assigned to that type.
- Both kings being absent also scores a draw. Stalemate, dead positions, insufficient material, draw offers and the 50- and 75-move rules are not implemented. Even two lone kings can fight here. There is no separate fivefold threshold because the third occurrence ends the game.

## Save, replay and write dialogue

Use **Export game** to save a match. There is no autosave. **See past games** lets you review, import and resume matches. Use the arrow keys to step through the record, **Home** for the opening and **End** for the latest action.

| Launch method | Where your data lives |
| --- | --- |
| macOS app | `~/Library/Application Support/Fortune Chess/` |
| Windows app | `%LOCALAPPDATA%\Fortune Chess\` |
| Source launcher | Beside [server.py](server.py) |
| Standalone HTML | Game downloads and browser-local dialogue storage |

Server-backed games use `saved_games/` for matches and `dialogue.json` for edits. When moving between versions or launch methods, import your JSON files or copy these items into the new data directory.

Choose **Edit dialogue** beside **Battle chronicle**, or **编辑对白** beside **棋局记录**. The editor opens in the current game language. Its controls are in English or Simplified Chinese. Search the 21 scenes, preview different speakers and edit the opening line, narration and reply. The game fills in `{first}`, `{second}`, `{from}` and `{to}` from the position. Set a version’s weight to zero to mute it. Equal weights avoid consecutive repeats when alternatives exist.

**Save changes** applies your writing from the next action. Export all 13 languages to carry your collection between versions. [dialogue-defaults.json](dialogue-defaults.json) contains the original collection.

## Development

The source checkout does not contain compiled binaries. For Maia, either build the engine below or install Lc0 with Eigen support (on macOS, `brew install lc0`). The source launcher checks `LC0_PATH`, the local `build/lc0/` directory, the system PATH and common Homebrew locations, in that order. Packaged apps always use their bundled executable.

Run commands from the repository root. The workflows use Python 3.12 and Node.js 22. Game tests use Node’s built-in modules. The HTTP archive test also needs Node on PATH.

```bash
python3 server.py --smoke-test
python3 engine_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

With Lc0 installed, run `python3 models_test.py` and `python3 conversion.py` to check all model files and positions with converted pieces.

### Build a desktop launcher

Use Python with Tk, Git and a C++17 toolchain on the target platform. Install Xcode Command Line Tools on macOS or Visual Studio with Desktop development with C++ on Windows. The first build downloads the engine sources and build dependencies. In a clean virtual environment, run the following commands.

```bash
python -m pip install pyinstaller==6.22.3 meson==1.7.2 ninja==1.11.1.4
python packaging/build_lc0.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
```

On macOS, distribute `dist/Fortune Chess.app`. On Windows, keep the entire `dist/Fortune Chess/` folder together. The [build specification](packaging/fortune_chess.spec) bundles the game, models, dialogue defaults, licences and the platform icon. The [engine build](packaging/build_lc0.py) pins Lc0 v0.31.2 and Eigen 3.4.0 and statically links zlib on Windows. The bundle includes both READMEs. Run the packaged executable with `--smoke-test` to verify that each Maia level plays a legal move with the bundled Eigen backend.

### GitHub Actions

- [Test](.github/workflows/test.yml) checks Linux, Windows and macOS on branch pushes and pull requests. The macOS job also exercises Maia.
- [Build and release](.github/workflows/release.yml) runs the tests first. Changes to the game HTML or packaging on main trigger a build. You can also use **Run workflow** to build ZIP artifacts for macOS Apple silicon, macOS Intel and Windows x64.
- Pushing a version tag such as `v1.1.10` also creates a **draft** GitHub release with the three archives and SHA-256 checksums. Review the artifacts and release notes before publishing. These workflows do not use publisher certificates or Apple notarisation.
- To reuse a successful build, copy the numeric run ID from its Actions URL. Open **Actions → Publish existing build artifacts → Run workflow** and enter the build run ID and release tag. The workflow attaches the three ZIPs and `SHA256SUMS.txt` to a matching release or creates a draft at the build commit. Use a run whose artifacts are still available. [Workflow](.github/workflows/publish-artifacts.yml)

## Credits and licence

Fortune Chess ships with the [GNU GPL v3 licence](LICENSE.txt). The [vendored python-chess licence](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt) is included. The three networks come from the [Maia Chess project](https://github.com/CSSLab/maia-chess/tree/master/maia_weights). [Leela Chess Zero](https://github.com/LeelaChessZero/lc0) runs the networks locally. The desktop bundle includes engine notices and licensing information in `licenses/lc0/`. Automated builds include the Lc0 source, its submodule, [Eigen](https://gitlab.com/libeigen/eigen/-/tree/3.4.0) and any bundled zlib source there as well.
