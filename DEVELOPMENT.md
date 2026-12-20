# Development

[简体中文](#简体中文) · [Player guide](README.md)

## Run from source

From the repository root, use Python 3.10 or newer. Run `python3 server.py` on macOS or Linux, or `py -3 server.py` on Windows. Mac users can also double-click [Play.command](Play.command). Keep the terminal open during play and press Ctrl+C to stop the server.

For all eight opponents, use Python 3.12 in a virtual environment. Install the CPU runtime with `python -m pip install -r requirements-bots.txt` and stage the two verified networks with `python bot_models.py`. The models live in `build/models/`. The seven human opponents share one cached Maia-3 5M session. Warlord runs a separate Lc0 search.

For Warlord, either build the engine below or install Lc0 with Eigen support (on macOS, `brew install lc0`). The source launcher checks `LC0_PATH`, the local `build/lc0/` directory, the system PATH and common Homebrew locations, in that order. Packaged apps always use their bundled executable.

For varied Standard openings, run `python3 opening_books.py` once (`py -3 opening_books.py` on Windows). It verifies and caches five [May 2026 Lichess Rapid books](https://github.com/Dash1971/chess-opening-book-builder/releases/tag/books-2026-05-v1) from Dash1971 (CC0) in `build/books/`. Desktop builds include these files. Gameplay never downloads books.

The seven Maia-3 levels pass their rating to both Elo inputs. These are human move prediction settings, with no measured Fortune Chess Elo. Both skill modes support the same opening pools.

| Opponent | Maia-3 input | Rapid pool |
| --- | ---: | ---: |
| Recruit | 600 | 900 |
| Militia | 1000 | 900 |
| Squire | 1200 | 1100 |
| Man-at-Arms | 1500 | 1400 |
| Knight | 1800 | 1900 |
| Champion | 2000 | 1900 |
| Commander | 2400 | 2100 |

Warlord uses Lc0 network 791556 on Eigen with one worker, a minibatch of one, 8,192 cache entries and a search limit of 512 nodes or 1.5 seconds, whichever comes first. Warlord skips the opening book.

Each Standard game against Maia saves a random last book move from 3 through 7, inclusive for both colours. Missing entries, unavailable books, Swift follow-ups and Chess960 go straight to Maia. All bot games add a random 0.65–2.35 second pause before move selection.

Run commands from the repository root. The workflows use Python 3.12 and Node.js 22. Game tests use Node’s built-in modules. The HTTP archive test also needs Node on PATH.

```bash
python3 server.py --smoke-test
python3 engine_test.py
python3 lan_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

After staging the networks, run `python3 bot_test.py` to check all seven Maia-3 levels. With Lc0 installed, run `python3 models_test.py` and `python3 conversion.py` to check all model files and positions with converted pieces.

### Build a desktop launcher

Use Python with Tk, Git and a C++17 toolchain on the target platform. Install Xcode Command Line Tools on macOS or Visual Studio with Desktop development with C++ on Windows. The first build downloads the engine sources and build dependencies. In a clean virtual environment, run the following commands.

```bash
python -m pip install -r requirements-bots.txt pyinstaller==6.22.3 meson==1.7.2 ninja==1.11.1.4
python bot_models.py
python opening_books.py
python packaging/build_lc0.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
```

On macOS, distribute `dist/Fortune Chess.app`. On Windows, keep the entire `dist/Fortune Chess/` folder together. The [build specification](packaging/fortune_chess.spec) bundles the game, models, dialogue defaults, licences and the platform icon. The [engine build](packaging/build_lc0.py) pins Lc0 v0.31.2 and Eigen 3.4.0 and statically links zlib on Windows. The bundle includes both READMEs. Run the packaged executable with `--smoke-test` to verify that all eight opponents play a legal move offline.

### GitHub Actions

- [Test](.github/workflows/test.yml) checks Linux, Windows and macOS on branch pushes and pull requests. Each runner exercises Maia-3. The macOS job also exercises Warlord.
- [Build and release](.github/workflows/release.yml) runs the tests first. Changes to the game HTML or packaging on main trigger a build. You can also use **Run workflow** to build ZIP artifacts for macOS Apple silicon, macOS Intel and Windows x64.
- Pushing a version tag such as `v1.4.0` also creates a **draft** GitHub release with the three archives and SHA-256 checksums. Review the artifacts and release notes before publishing. These workflows do not use publisher certificates or Apple notarisation.
- To reuse a successful build, copy the numeric run ID from its Actions URL. Open **Actions → Publish existing build artifacts → Run workflow** and enter the build run ID and release tag. The workflow attaches the three ZIPs and `SHA256SUMS.txt` to a matching release or creates a draft at the build commit. Use a run whose artifacts are still available. [Workflow](.github/workflows/publish-artifacts.yml)

## LAN multiplayer

Launch the current source checkout or a desktop build containing LAN support. In the game, choose **LAN game** and share one of the displayed invite links with a second device on the same trusted Wi-Fi or Ethernet network. The host plays White. In Classic the host chooses both armies' skills. In Fortune's Hand the host deals all 32 skills once and shares the board in the first snapshot. The guest opens the link in their browser and plays Black. Keep the launcher and host tab open while you play. If your operating system prompts for local network access, allow it on the trusted network. Some guest Wi-Fi networks isolate devices and block LAN games.

A match reserves the Black seat for the joining browser tab. Refreshing that tab keeps the seat. Use **Leave LAN game** on the host to end the room and start a fresh match. Export the game to retain its replay.

### Multiplayer protocol

`lan.py` defines protocol version 1. It uses same-origin HTTP polling, a private invitation, separate seat credentials, and monotonically increasing revisions. The host runs the shared JavaScript rules engine and publishes snapshots after applying move, promotion, or Swift-pass intents. Guests submit commands against the last confirmed revision and wait for the host's snapshot before changing their boards. The guest listener serves the game and its room endpoints, while the launcher keeps the engines, saved games, and dialogue files on loopback.

For internet play, the same command and snapshot contract can be served by a dedicated rules authority running the shared game engine. That deployment will need HTTPS, authenticated room access, and its own reconnect policy. The LAN listener uses plain HTTP on private IPv4 networks.

## Credits and licence

Fortune Chess ships with the [GNU GPL v3 licence](LICENSE.txt). The [vendored python-chess licence](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt) is included. [Maia-3](https://github.com/CSSLab/maia3) uses the [5M checkpoint](https://huggingface.co/UofTCSSLab/Maia3-5M) via the [bqrio FP32 ONNX export](https://huggingface.co/bqrio/maia3-onnx), distributed under [AGPL v3](packaging/MAIA3-LICENSE.txt). This export repeats the current board for its history inputs. See Monroe et al., [Chessformer](https://arxiv.org/abs/2605.19091). Warlord's network comes from the [Lc0 v0.31.2 CPU archive](https://github.com/LeelaChessZero/lc0/releases/tag/v0.31.2). Only the verified weights are read from the ZIP. The desktop bundle includes engine notices and licensing information in `licenses/lc0/`. Automated builds include the Lc0 source, its submodule, [Eigen](https://gitlab.com/libeigen/eigen/-/tree/3.4.0) and any bundled zlib source there as well.

## 简体中文

[玩家指南](README.zh-CN.md)

### 从源码运行

以下步骤供开发者使用。请在项目根目录运行命令，并使用 Python 3.10 或更高版本。

- macOS 或 Linux 下运行 `python3 server.py`。Mac 也可双击 [Play.command](Play.command)。
- Windows 下运行 `py -3 server.py`。
- 使用 Python 3.12 虚拟环境，运行 `python -m pip install -r requirements-bots.txt` 安装推理环境，再运行 `python bot_models.py` 下载并校验两个模型。七位拟人对手共用 Maia-3 5M，霸主单独使用 Lc0。
- 如需挑战霸主，请按下方说明构建引擎，或安装支持 Eigen 的 Lc0。可通过环境变量 `LC0_PATH` 指定可执行文件的完整路径。Mac 上也可使用 `brew install lc0`。
- 保持终端开启。按 Ctrl+C 停止服务器。

- 标准布局下，如需让 Maia 变换开局，请先运行一次 `python3 opening_books.py`（Windows 用 `py -3 opening_books.py`）。脚本会下载并校验 Dash1971 发布的 [2026 年 5 月 Lichess 快棋开局库](https://github.com/Dash1971/chess-opening-book-builder/releases/tag/books-2026-05-v1)（CC0），保存到 `build/books/`。桌面版已内置开局库，对局时无需联网。

新兵、民兵、侍从、重装步兵、骑士、勇士和指挥官的 Maia-3 输入分数依次为 600、1000、1200、1500、1800、2000 和 2400，具体开局库分段见上表。这些分数用于预测人类走法，未在时运棋局中实测定级。每局随机选择第 3 至 7 回合之一作为使用开局库的最后一回合，存档保留该设置。查不到可用走法、技能触发追加行动或使用 Chess960 布局时，由 Maia-3 直接选招。

霸主从第一步就使用 Lc0 和 791556 网络。Eigen 后端使用一个工作线程，每批处理一个局面，缓存 8192 项。搜索上限为 512 个节点或 1.5 秒，任一条件达到即停止。所有电脑对手选招前会随机停顿 0.65 至 2.35 秒。

### 测试

自动测试使用 Python 3.12 和 Node.js 22。下列命令适用于 Bash。棋谱测试也需要 Node.js。

```bash
python3 server.py --smoke-test
python3 engine_test.py
python3 lan_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

下载模型后，运行 `python3 bot_test.py` 检查全部七档 Maia-3。构建或安装 Lc0 后，再运行 `python3 models_test.py` 和 `python3 conversion.py`，检查八位对手及棋子倒戈后的特殊局面。

### 打包桌面版

请在目标平台上使用带 Tk 的 Python、Git 和 C++17 编译器。macOS 需要 Xcode 命令行工具。Windows 需要 Visual Studio 的“使用 C++ 的桌面开发”工具。首次构建时需联网获取引擎和依赖。在干净的虚拟环境中运行以下命令。

```bash
python -m pip install -r requirements-bots.txt pyinstaller==6.22.3 meson==1.7.2 ninja==1.11.1.4
python bot_models.py
python opening_books.py
python packaging/build_lc0.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
```

[引擎构建脚本](packaging/build_lc0.py) 固定使用 Lc0 v0.31.2 和 Eigen 3.4.0，在 Windows 上静态链接 zlib。打包前会检查 Eigen 是否可用。[打包配置](packaging/fortune_chess.spec) 会将引擎、模型、游戏资源、中英文说明和许可文件一起打包。

macOS 分发 `dist/Fortune Chess.app`，Windows 分发完整的 `dist/Fortune Chess/` 目录。对打包后的程序运行 `--smoke-test` 会让八位对手各走一步，任何一个失败都会使检查失败。

### GitHub Actions

- [测试工作流](.github/workflows/test.yml) 在 Linux、Windows 和 macOS 上检查游戏、存档和复盘。
- [构建工作流](.github/workflows/release.yml) 在 main 分支的游戏网页或打包文件更新后运行，也可通过 **Run workflow** 手动触发。三个平台的构建产物分别为 Apple 芯片 Mac、Intel Mac 和 Windows x64 的 ZIP 压缩包。
- 推送形如 `v1.4.0` 的版本标签还会生成包含压缩包及 SHA-256 校验值的发布草稿。发布前请核对内容。当前工作流未使用发行者证书或 Apple 公证服务。
- 如需复用已有的构建产物，请从成功构建的 Actions 链接中复制数字运行 ID，再打开 **Actions → Publish existing build artifacts → Run workflow**，填入运行 ID 和发布标签。工作流会把三个 ZIP 包和 `SHA256SUMS.txt` 添加到对应的发布，或在该构建的提交上新建发布草稿。请选用产物尚未过期的构建。 [工作流](.github/workflows/publish-artifacts.yml)

### 局域网联机

启动支持联机的桌面版或当前源码版，选择 **局域网对战**。将邀请链接发给连接到同一可信 Wi-Fi 或有线网络的对手。房主执白。经典模式下由房主为双方选技能。时势造英雄模式下，房主端为 32 枚棋子独立随机分配技能，并将棋盘同步给对手。对手在浏览器打开链接并执黑。对局时请保持启动器和房主标签页开启。若系统询问是否允许访问局域网，请在可信网络上放行。部分访客网络会隔离设备，导致无法互相连接。

刷新对手的标签页可保留席位。房主可点击 **离开局域网对局** 来结束房间。需要保留复盘时，请先导出棋谱。

### 鸣谢与许可

项目随附 [GNU GPL v3](LICENSE.txt) 和 [python-chess 许可文件](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt)。七位拟人对手使用 [Maia-3](https://github.com/CSSLab/maia3) 的 [5M ONNX 模型](https://huggingface.co/bqrio/maia3-onnx)，随附 [AGPL v3 许可](packaging/MAIA3-LICENSE.txt)。霸主使用 [Leela Chess Zero](https://github.com/LeelaChessZero/lc0/tree/v0.31.2) 通过 [Eigen](https://gitlab.com/libeigen/eigen/-/tree/3.4.0) 在本机运行模型。桌面包内的 `licenses/lc0/` 包含引擎出处及相关许可，自动构建的版本还附带引擎和依赖的源码。
