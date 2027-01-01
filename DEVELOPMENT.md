# Development

[简体中文](#简体中文) · [Player guide](README.md)

## Run from source

For the desktop app, use Python 3.10+ and Node.js 22.12+ with npm. From the repository root run `npm ci --prefix desktop` and `npm --prefix desktop start`. Set `PYTHON` to select an interpreter. The app starts the loopback service and opens one sandboxed Electron window. Closing the window also quits on macOS.

For browser development, use Python 3.10 or newer. Run `python3 server.py` on macOS or Linux, or `py -3 server.py` on Windows. Mac users can also double-click [Play.command](Play.command). Keep the terminal open during play and press Ctrl+C to stop the server.

For all eight opponents, use Python 3.12 in a virtual environment. Install the CPU runtime with `python -m pip install -r requirements-bots.txt` and stage the verified Maia-3 network with `python bot_models.py`. The model lives in `build/models/`. The seven human opponents share one cached Maia-3 5M session. Warlord runs Stockfish 19.

Run `python packaging/stage_stockfish.py` to place the verified Stockfish 19 release in `build/stockfish/`. For a source checkout you can also set `STOCKFISH_PATH` to a Stockfish 19 executable. The launcher checks that override, the staged engine, PATH and common Homebrew locations in order. Packaged apps always use the bundled engine.

For varied Standard openings, run `python3 opening_books.py` once (`py -3 opening_books.py` on Windows). It verifies and caches five [May 2026 Lichess Rapid books](https://github.com/Dash1971/chess-opening-book-builder/releases/tag/books-2026-05-v1) from Dash1971 (CC0) in `build/books/`. Desktop builds include these files. Gameplay never downloads books.

The seven Maia-3 levels pass their rating to both Elo inputs. These are human move prediction settings, with no measured Fortune Chess Elo. Both skill modes support the same opening pools. Outside the book, Maia samples eligible moves using softmax over the policy logits. Set `MAIA_TEMPERATURE` in `bot_models.py` to tune all seven levels. The default of 1.0 preserves the model distribution, lower values favor top moves, higher values increase variety, and 0 selects the highest score.

| Opponent | Maia-3 input | Rapid pool |
| --- | ---: | ---: |
| Recruit | 600 | 900 |
| Militia | 1000 | 900 |
| Squire | 1200 | 1100 |
| Man-at-Arms | 1500 | 1400 |
| Knight | 1800 | 1900 |
| Champion | 2000 | 1900 |
| Commander | 2400 | 2100 |

Warlord skips the opening book. Stockfish 19 uses one thread, a 64 MiB hash table and a single one-second MultiPV search per decision. From the top three legal moves, Warlord chooses uniformly among those scoring within 30 centipawns of the best move for the side to move. A best score of +50 permits +20 but excludes +19. Forced mates are compared by distance, with random selection only among equally fast wins or equally long defenses. When a conversion produces material that Stockfish cannot represent, the game uses its normal safety and material fallback.

Each Standard game against Maia saves a random last book move from 3 through 7, inclusive for both colours. Missing entries, unavailable books, Swift follow-ups and Chess960 go straight to Maia. All bot games add a random 0.65–2.35 second pause before move selection.

### Artwork and the browser download

Edit [game.html](game.html). The server and LAN guest both use this source. The public download [fortune-chess.html](fortune-chess.html) is generated. Keep its name and commit it with every source or asset change. Install Pillow for validation and builds with `python -m pip install "Pillow>=11"`. Playing requires no image library.

- Store cover and BONK in `assets/artwork/`, the PNG favicon in `assets/icons/`, and individual illustrations under `assets/icons/{events,skills,ui}/`. Add `icons/achievements`, `pieces/board`, `pieces/portraits` or `animations` when used. Prefer lossless WebP for paintings and PNG for pixel-sensitive art. Keep simple SVG symbols in the page’s shared `<defs>`. Platform icons, screenshots and sounds stay in their existing folders.
- Add a lower-case, hyphenated filename. Map a stable ID to its exact relative path in the `GRAPHICS` JSON object in `game.html`. For example, `skill.brutal` maps to `assets/icons/skills/brutal.webp`. Use `icon(k)` for a mechanic, `var(--ui-crown)` for a CSS background or `GRAPHICS['artwork.cover']` for an image. Keep labels in the locales. No sprite offsets are needed.
- Replace a file in place to keep its ID. Check proportions, alpha and framing on small and large screens. To remove one, remove its references and registry entry before deleting the file. The unused sword, torch and dice from the old sheet are intentionally unregistered. Review unused-file warnings before deleting any artwork.
- Run `python build_assets.py`, then `python build_assets.py --check`, `python assets_test.py`, `python lan_test.py` and `python menu_test.py`. The Chronicle builder also refreshes the download. Check a copy of the HTML by itself offline. For hosted changes restart the server after changing registry paths.
- PyInstaller includes the source and registered files at their relative paths. Electron copies the server tree. The package smoke test verifies the files and the renderer decodes the cover. Both HTTP listeners restrict image requests to the registered paths.

### Bot turns and results

Only the live board may request or apply a move. Review and the Rules, Library, Workshop and Settings dialogs pause play. A reply belongs to one game and its latest history frame. Returning to live play consumes a held reply once. Restart and resignation invalidate it. A finished game records its victory once and can wait for effects or a dialog to clear before showing the result. Viewing a saved game never earns a star.

`/choose` checks the request format separately from chess compatibility. A valid variant position may still require local fallback. At most one model or engine runs with two waiting requests. Waiting is limited to 5 seconds and execution to 35 seconds within the client's 45-second budget. A timed-out native call retains its slot until it exits. Invalid input returns 400, overload 429, unavailable bots or failed inference 503, timeouts 504 and unexpected failures 500. Detailed exceptions stay on the server.

Warlord starts Stockfish on demand and closes it after 60 idle seconds or on exit. Each search sends `ucinewgame` to clear prior analysis. After an engine failure the next request starts a new process.

Run commands from the repository root. The workflows use Python 3.12 and Node.js 22. Game tests use Node’s built-in modules. The HTTP archive test also needs Node on PATH.

```bash
python3 build_assets.py --check
python3 assets_test.py
python3 server.py --smoke-test
python3 engine_test.py
python3 lan_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

Run `python3 menu_test.py` with Google Chrome on PATH to exercise setup, focus, flipping, promotion, replay and Swift resumption at three viewport widths. The Node suites share `game-test.cjs`, which loads the inline offline game in a fresh VM for each suite.

Run `node --expose-gc profile.cjs` for a repeatable 32-piece game through 1,000 plies. It checks restored repetition counts, review and LAN snapshots at 100, 500 and 1,000 plies. Timings and heap changes are diagnostics, not pass criteria. The selection benchmark counts allocations in a mock DOM and excludes browser layout and paint.

With assets staged, run `python bot_profile.py` to compare startup and warmed searches, book readers and opening samples across temperatures. Run `python tournament.py --levels 600 1000 1200 --pairs 2 --limit 100` for adjacent levels with colors swapped. Add more levels up to `warlord`, change `--seed` or set `--temperature` to vary the experiment. These tools never download assets or change game settings.

Each JSON line describes one game. Trials reuse a seed for the layout, skills, dice and sampling in each color pair. Both skill modes run with and without books in Standard and without books in Chess960. Time-based Stockfish searches may vary. Counts cover backend requests by side, excluding direct king captures and skips. Exclusions count candidate moves on compatible boards. Fallback counts include incompatible boards. A ply limit or a blocked turn is unfinished. Report these separately from draws, and use multiple independent seeds before comparing strength.

After staging Maia-3, run `python3 bot_test.py` to check all seven Maia-3 levels. With Stockfish 19 staged, run `python3 models_test.py` and `python3 conversion.py` to check all opponents and positions with converted pieces.

### Build the Electron app

Use Python 3.12 and Node.js 22.12 or newer. Intel Mac builds also require Xcode Command Line Tools. On the target platform, run the following commands in a clean virtual environment.

```bash
python -m pip install -r requirements-bots.txt pyinstaller==6.22.3
python bot_models.py
python opening_books.py
python packaging/stage_stockfish.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
npm ci --prefix desktop
npm --prefix desktop run package
```

On macOS, distribute `dist/Fortune Chess.app`. On Windows and Linux, keep the entire `dist/Fortune Chess/` folder together. The [build specification](packaging/fortune_chess.spec) bundles the game, models, dialogue defaults, licences and the platform icon. [Stockfish staging](packaging/stage_stockfish.py) verifies the official SF 19 archive against its SHA-256 digest. Intel Mac builds recompile the included source with the release's embedded network so the Intel executable remains self-contained when packaged. The bundle includes both READMEs. Run the bundled `fortune-server` with `--smoke-test` to verify all eight opponents. The app’s own `--smoke-test` checks the renderer, Settings, version and a Stockfish move. After staging Stockfish and installing `psutil==7.2.2`, run `python desktop_test.py` to check graceful close and sudden parent exit. Pass the packaged executable path as the first argument to test a distribution.

The server announces an ephemeral loopback port over stdout and watches stdin for EOF. It stops accepting requests, closes the engine and LAN service, and exits. A dedicated POSIX process group or Windows job contains the engine if cleanup stalls. The game still stores saves and progress in the existing player directory. Electron has its own preferences, separate from external browsers.

### GitHub Actions

Change only `GAME_VERSION` at the beginning of the script in [game.html](game.html) to set the release version. Use three numbers separated by dots. Run `python build_assets.py` to refresh the offline edition. Run `python3 game_version.py` to print the value used by desktop packaging and CI. The save format and LAN protocol have independent version numbers.

- [Test](.github/workflows/test.yml) runs on Linux for development pushes and pull requests. The suite includes Chrome, LAN, archive and bot tests.
- [Build and release](.github/workflows/release.yml) runs manually. Branch pushes, merges and version tags do not start desktop builds. Open **Actions → Build and release → Run workflow** and select a branch, usually `main`. Each platform runs the [game checks](.github/actions/game-checks/action.yml) and packages the app on the same runner. If Apple silicon is queued or fails, Intel Mac, Windows x64 and Linux x64 can still upload their archives. Both Mac builds and Windows use ZIP. Linux uses tar.gz to preserve executable permissions and symlinks.
- To build and prepare a **draft release** in one run, commit the version change, create and push the matching version tag, then run `gh workflow run release.yml --ref "v$(python3 game_version.py)"` from that checkout. The tag must match the game version. The workflow creates the draft only after all four jobs succeed and all four archives pass verification. It attaches the archives and SHA-256 checksums. Review the draft before publishing. Builds are neither notarised nor publisher-signed.
- To [reuse existing builds](.github/workflows/publish-artifacts.yml), open **Actions → Publish existing build artifacts → Run workflow** and enter the successful build run ID. The workflow reads the version from that build’s commit and checks for the archives it produced. Older three-ZIP builds remain supported.

## Chronicle and Workshop

The [Chronicle development guide](chronicle/README.md) covers the event journal, scene precedence, grammar, packs, editions and replay fixtures. Edit the source files under `chronicle/` and run `node chronicle/build.cjs`. Commit the updated `game.html`, standalone page and hosted defaults with the source. The dialogue suite checks all three outputs.

The two Quit buttons follow the same close path as the desktop window. Use `python desktop_test.py` on Linux with Electron installed to exercise both buttons, closing the window and renderer failure, including engine cleanup.

## Match archives

Each live match has a stable 32-character ID. The launcher serializes saves to the loopback server. A recent entry in `saved_games/recent/` holds either a version 5 record or a reference to a permanent `saved_games/match-<id>.json` file. Only the 30 most recently updated entries remain. Manual files are never evicted. The browser edition uses IndexedDB with recent and manual indexes over a single record per match. The original JSON import path remains available.

Only live transitions and terminal results trigger automatic writes. The desktop window allows pending writes to drain before closing the server. A LAN archive contains the confirmed game without room credentials and can be reviewed offline. Only the live room can accept LAN actions.

## Bot progress and achievements

The launcher saves `fortune-career.json` in the player directory. `/career` is loopback-only. Updates require the launcher origin, a valid profile and the next revision. The client queues writes and reapplies pending changes after conflicts. The server replaces the file atomically and keeps completed match IDs to suppress repeated finishes. This is local player data, with no online leaderboard or competitive verification.

On first use, each key in `fortune-mode-wins.json` supplies one star and a mastery combination. The older `fortune-wins.json` and `fortune-stars.json` migration still needs an archived win to infer its layout and rules. No historical match totals or unlock dates are inferred. The earlier files remain untouched by resets. Each result key combines rank, human color, layout and rules, e.g. `2000:w:chess960:fortune`. W/L/D counters, up to three stars and achievement mastery use separate fields.

The script in `game.html` keeps the catalogue in `medals` and the 13 translations in `medalText`, indexed by stable FC-A IDs. Live bot and LAN matches track the seated player. Shared local matches attach one `MatchAwards` tracker per color. The two trackers share the event journal and submit one result. Local and LAN keys count for achievement mastery only. Bot statistics, stars and rank challenges still use bot keys. Structured facts capture identity, allegiance and skill at the time of the event. Saves from version 4 onwards may include a match ID and frame facts. Resuming rebuilds the tracker silently. Older saves cannot establish conditions such as zero prior captures. A first unlock stores the match ID, combination, time, ply and event type. Resets leave completed-match IDs and statistics intact.

- One player-turn window includes the intervening enemy action. FC-A060 requires a Fleet capture followed by a second capture on the player's immediately following regular turn. A pending Fleet response delays material and terminal checks.
- FC-A049 requires a completed attack where Gallant bypassed a fear check. FC-A058 requires an actual refused capture targeting the king. FC-A057 requires a Panic refusal against an unguarded Fearsome target.
- FC-A098 counts distinct original pieces captured or driven off the board, including pieces that later return. FC-A099 counts capture, defection and flight of knights, bishops, rooks or queens in one match. Only a win or draw against Recruit resets FC-A122.
- FC-A115 and FC-A120 use the original five ranks from Militia through Champion. FC-A120 needs 20 combinations and accepts either layout.

Run `node achievements.cjs`, `node results.cjs`, `python archive_test.py` and `python menu_test.py` for unlocks, replay, persistence and translated menus.

## LAN multiplayer

Launch the current source checkout or a desktop build containing LAN support. In the game, choose **LAN game** and share one of the displayed invite links with a second device on the same trusted Wi-Fi or Ethernet network. The host plays White. In Classic each seat locks in its own six skills privately. The host receives both choices once both seats have confirmed. In Fortune's Hand the host deals all 32 skills once and shares the board in the first snapshot. The guest opens the link in their browser and plays Black. Keep the launcher and host tab open while you play. If your operating system prompts for local network access, allow it on the trusted network. Some guest Wi-Fi networks isolate devices and block LAN games.

Black keeps the seat from the first successful join until the room closes. The guest can leave, return in the same tab or refresh, including during setup. Each tab keeps its credentials in `sessionStorage`. Closing the tab or clearing that storage may lose access. If a duplicate-tab warning appears, keep one controller open for that seat. Use **Leave LAN game** on the host to close the room. Export the game first to keep its replay.

Use a trusted host and a trusted private IPv4 network. Anyone able to intercept HTTP traffic could read or change it, including seat credentials. The host controls the rules and dice. If an adapter is missing, check the default route and hostname resolution. IPv6-only networks are unsupported.

### Multiplayer protocol

`lan.py` defines protocol version 2. It uses same-origin HTTP polling, a private invitation, separate seat credentials, and monotonically increasing revisions. The host runs the shared JavaScript rules engine and publishes snapshots after applying move, promotion, or Swift-pass intents. Both seats submit commands against the last confirmed revision. The room timestamps receipt with a monotonic clock and queues at most one intent, including timeout passes. A draw by agreement ends the current revision immediately. The optional per-action clock starts with the first committed position and resets only after an action advances play. The guest listener serves the game and its room endpoints, while the launcher keeps the engines, saved games, and dialogue files on loopback.

The clock continues through disconnects. The display estimates time between server samples. A pending move or timeout waits for the host browser to resolve it once, including during a Swift response. A seat can stay reserved while its browser is offline. The six-second activity indicator is an estimate. Polls normally run every 350 ms during active play and every 1.2 seconds during setup, in hidden tabs or after the result.

Protocol 2 carries version 5 game records with structured events. Both seats need the updated client. Cosmetic changes to `gameVersion` are compatible. Bump the protocol for incompatible changes to intents, rule interpretation or required fields. Increment the record version for incompatible save formats. A room advertises `canAppend` to let a host send only new frames, commands and events. A client requesting `append` from exactly one revision behind can receive the same delta. Other clients, missed revisions, reconnects and server-side results receive a full record when behind. The room keeps the full history within 32 MiB. On a size error, export the game before closing. Retrying cannot remove history.

Run `node --expose-gc profile.cjs` to compare cumulative JSON bytes for full and incremental host updates over the same 1,000 plies. The totals exclude HTTP headers, polling and reconnects.

For internet play, the same command and snapshot contract can be served by a dedicated rules authority running the shared game engine. That deployment will need HTTPS, authenticated room access, and its own reconnect policy. The LAN listener uses plain HTTP on private IPv4 networks.

## Credits and licence

Fortune Chess ships with the [GNU GPL v3 licence](LICENSE.txt). The [vendored python-chess licence](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt) is included. [Maia-3](https://github.com/CSSLab/maia3) uses the [5M checkpoint](https://huggingface.co/UofTCSSLab/Maia3-5M) via the [bqrio FP32 ONNX export](https://huggingface.co/bqrio/maia3-onnx), distributed under [AGPL v3](packaging/MAIA3-LICENSE.txt). This export repeats the current board for its history inputs. See Monroe et al., [Chessformer](https://arxiv.org/abs/2605.19091). Warlord uses [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19). The bundle includes its authors, GPL licence, source and build scripts in `licenses/stockfish/`. To reproduce the embedded network in the source tree, run the bundled engine from the extracted `stockfish/src` directory and enter `export_net` followed by `quit`.

## 简体中文

[玩家指南](README.zh-CN.md)

### 从源码运行

请在项目根目录运行命令，使用 Python 3.10 或更高版本。桌面版还需 Node.js 22.12 或更高版本及 npm。运行 `npm ci --prefix desktop` 和 `npm --prefix desktop start` 启动 Electron。可通过环境变量 `PYTHON` 指定解释器。所有平台关闭游戏窗口后都会退出应用。

如需在浏览器中调试，请按以下步骤操作。

- macOS 或 Linux 下运行 `python3 server.py`。Mac 也可双击 [Play.command](Play.command)。
- Windows 下运行 `py -3 server.py`。
- 使用 Python 3.12 虚拟环境，运行 `python -m pip install -r requirements-bots.txt` 安装推理环境，再运行 `python bot_models.py` 下载并校验七位拟人对手共用的 Maia-3 5M 模型。
- 运行 `python packaging/stage_stockfish.py` 下载并校验 Stockfish 19。源码版也可以通过 `STOCKFISH_PATH` 指定 Stockfish 19 的可执行文件。桌面版始终使用内置引擎。
- 保持终端开启。按 Ctrl+C 停止服务器。

- 标准布局下，如需让 Maia 变换开局，请先运行一次 `python3 opening_books.py`（Windows 用 `py -3 opening_books.py`）。脚本会下载并校验 Dash1971 发布的 [2026 年 5 月 Lichess 快棋开局库](https://github.com/Dash1971/chess-opening-book-builder/releases/tag/books-2026-05-v1)（CC0），保存到 `build/books/`。桌面版已内置开局库，对局时无需联网。

新兵、民兵、侍从、重装步兵、骑士、勇士和指挥官的 Maia-3 输入分数依次为 600、1000、1200、1500、1800、2000 和 2400，具体开局库分段见上表。这些分数用于预测人类走法，未在时运棋局中实测定级。每局随机选择第 3 至 7 回合之一作为使用开局库的最后一回合，存档保留该设置。查不到可用走法、技能触发追加行动或使用 Chess960 布局时，由 Maia-3 根据候选走法的预测概率随机选招。可在 `bot_models.py` 中调整七档共用的 `MAIA_TEMPERATURE`。默认值 1.0 保留模型的概率分布，调低后更偏向高分走法，调高后走法更多样，设为 0 则始终选择得分最高的走法。

霸主从第一步就使用 Stockfish 19，跳过开局库。引擎使用单线程、64 MiB 置换表，每次用 1 秒同时分析最多三条主线。从前三个候选着法中，等概率抽取与最佳着法相差不超过 30 厘兵的走法。若有强制将杀，优先最快取胜或尽量延缓落败，仅在步数相同时随机选择。若倒戈造成的子力分布超出引擎支持范围，游戏会按子力和安全性选招。所有电脑对手选招前会随机停顿 0.65 至 2.35 秒。

### 图像资源与单文件网页版

编辑 [game.html](game.html)。桌面端和局域网共用这份源码。[fortune-chess.html](fortune-chess.html) 由脚本生成，每次修改源码或资源后都要重新生成并一起提交。构建和校验前执行 `python -m pip install "Pillow>=11"`，运行游戏无需安装 Pillow。

- 封面和 BONK 放在 `assets/artwork/`，网站图标放在 `assets/icons/`，事件、技能和界面插图分别放在其下的 `events/`、`skills/`、`ui/`。插画优先采用无损 WebP，像素敏感的图像采用 PNG。简单 SVG 图标复用页面的 `<defs>`。
- 每张插图单独命名，使用小写英文和连字符。在 `game.html` 的 `GRAPHICS` 中登记固定标识与相对路径，例如 `skill.brutal` 对应 `assets/icons/skills/brutal.webp`。机制图标调用 `icon(k)`，界面背景使用 `var(--ui-crown)` 等变量，文字仍由本地化系统提供。
- 替换时保留标识，检查尺寸、透明度和不同屏幕上的效果。删除时先移除引用和登记项。旧图集中的剑、火把和骰子暂未使用，保留源文件，校验时会提示。
- 运行 `python build_assets.py` 生成网页版，再运行 `python build_assets.py --check`、`python assets_test.py`、`python lan_test.py` 和 `python menu_test.py`。修改登记路径后重启服务器。PyInstaller 按相对路径打包已登记的图像，主机和访客都只能访问登记过的图像。

### 电脑回合与结算

复盘或打开规则、棋谱库、工坊、设置窗口时，暂停请求和执行电脑走法。返回实时对局后，只执行一次仍属于当前对局和最新棋局快照的回复。重新开始或认输后，旧回复失效。胜利星只记一次，结算窗口会等特效结束、弹窗关闭并返回实时对局后再显示。查看存档不会获得星星。

`/choose` 分别检查请求格式和引擎兼容性。合法的变体局面仍可能需要备用走法。最多同时执行一个推理或搜索任务，另有两个等待名额。排队上限 5 秒，执行上限 35 秒，浏览器超时为 45 秒。超时后仍在运行的原生调用会占用名额直到退出。请求错误、过载、引擎不可用或推理失败、超时、内部错误分别返回 400、429、503、504、500。详细异常只在服务端记录。

霸主按需启动 Stockfish，空闲 60 秒或退出程序时关闭。每次搜索前发送 `ucinewgame` 清除之前的分析。引擎出错后，下次请求会重新启动进程。

### 测试

自动测试使用 Python 3.12 和 Node.js 22。下列命令适用于 Bash。棋谱测试也需要 Node.js。

```bash
python3 build_assets.py --check
python3 assets_test.py
python3 server.py --smoke-test
python3 engine_test.py
python3 lan_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

将 Google Chrome 加入 PATH 后，运行 `python3 menu_test.py`，在三种窗口宽度下测试开局、焦点、翻转、升变、复盘及“迅捷”存档续弈。Node 测试共用 `game-test.cjs`，每套测试均在独立的虚拟机上下文中加载离线版内嵌脚本。

运行 `node --expose-gc profile.cjs`，以固定序列保留 32 枚棋子，走到第 1,000 个半回合。脚本在第 100、500、1,000 个半回合检查重复局面计数恢复、复盘和局域网快照。耗时与堆内存变化仅供参考。选子测试统计模拟 DOM 中创建的按钮数，不包含浏览器布局与绘制。

准备好资源后，可运行 `python bot_profile.py` 比较引擎启动和复用、开局库读取，以及不同温度下的首着分布。运行 `python tournament.py --levels 600 1000 1200 --pairs 2 --limit 100` 可让相邻档位交换先后手对局。可添加至 `warlord` 的更多档位，或用 `--seed` 和 `--temperature` 调整实验。工具不会下载资源或修改游戏设置。

每行 JSON 记录一局。每对对局共用布局、技能、骰子及采样种子。两种技能模式都测试标准布局开关开局库及 Chess960 无开局库。Stockfish 限时搜索的结果可能有差异。按方统计的后端请求不含直接吃王和跳过。被排除的候选着法仅统计兼容局面，备用走法统计包含不兼容局面。达到步数上限或无棋可走均记为未完成，需与和棋分开报告。比较棋力前应使用多个独立种子。

下载模型后，运行 `python3 bot_test.py` 检查全部七档 Maia-3。准备好 Stockfish 19 后，再运行 `python3 models_test.py` 和 `python3 conversion.py`，检查八位对手及棋子倒戈后的特殊局面。

### 打包桌面版

请使用 Python 3.12 和 Node.js 22.12 或更高版本。Intel Mac 还需安装 Xcode 命令行工具。请在目标平台上新建虚拟环境并运行以下命令。

```bash
python -m pip install -r requirements-bots.txt pyinstaller==6.22.3
python bot_models.py
python opening_books.py
python packaging/stage_stockfish.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
npm ci --prefix desktop
npm --prefix desktop run package
```

[引擎准备脚本](packaging/stage_stockfish.py) 会校验 Stockfish 19 官方发布包的 SHA-256 摘要。Intel Mac 版会用随附源码及网络重新编译，以确保打包后仍可独立运行。[打包配置](packaging/fortune_chess.spec) 会将引擎、模型、游戏资源、中英文说明和许可文件一起打包。

macOS 分发 `dist/Fortune Chess.app`，Windows 和 Linux 分发完整的 `dist/Fortune Chess/` 目录。对内置的 `fortune-server` 运行 `--smoke-test` 可验证八位电脑对手。对桌面应用运行同一参数可以检查界面、设置、版本号和 Stockfish 走法。准备好 Stockfish 并安装 `psutil==7.2.2` 后，运行 `python desktop_test.py` 检查正常关窗及主进程崩溃后的清理情况。可将打包后的可执行文件路径作为第一个参数。

本地服务器通过标准输出告知 Electron 端口号，标准输入关闭时停止服务，清理引擎及局域网房间。若清理超时，系统会终止对应的 POSIX 进程组或 Windows 作业。存档和进度沿用原有目录。Electron 和外部浏览器分别保存偏好设置。

### GitHub Actions

升级版本时，只需修改 [game.html](game.html) 脚本开头的 `GAME_VERSION`，使用三段以点分隔的数字。运行 `python build_assets.py` 重新生成可离线运行的单文件网页版。执行 `python3 game_version.py` 可查看桌面打包和自动化工作流读取的版本号。存档格式和局域网协议单独编号。

- [测试工作流](.github/workflows/test.yml) 在开发分支推送和拉取请求时仅使用 Linux，涵盖浏览器、局域网、存档和电脑对手测试。
- [构建与发布](.github/workflows/release.yml) 仅手动运行。推送分支、合并代码或推送版本标签都不会自动打包。打开 **Actions → Build and release → Run workflow**，选择要构建的分支（通常是 `main`）。各平台独立运行，在同一台机器上完成[游戏测试](.github/actions/game-checks/action.yml)和打包。即使 Apple 芯片 Mac 的任务仍在排队或已失败，Intel Mac、Windows x64 和 Linux x64 仍可上传各自的安装包。两种 Mac 和 Windows 使用 ZIP 格式，Linux 使用 tar.gz 格式以保留执行权限和符号链接。
- 如需在一次构建中同时创建**发布草稿**，请提交版本变更，创建并推送对应的版本标签，再从该版本的工作目录运行 `gh workflow run release.yml --ref "v$(python3 game_version.py)"`。标签必须与游戏版本匹配。只有四个平台的任务全部成功且四个压缩包均通过验证后，工作流才会创建草稿并附上压缩包和 SHA-256 校验值。发布前请核对草稿。当前构建未使用发行者证书或 Apple 公证服务。
- [复用已有构建产物](.github/workflows/publish-artifacts.yml)时，在 **Actions → Publish existing build artifacts → Run workflow** 中输入成功构建的运行 ID。工作流从构建对应的提交读取版本号，检查并上传产物，也兼容旧版的三个 ZIP 包。

### 人机对战进度与成就

启动器将进度保存在玩家目录的 `fortune-career.json`。每个对手按执子颜色、开局布局和技能模式分别统计胜负和棋，每种组合最多三颗星。已有的星标按每种已完成组合一颗星迁移。旧版没有完整胜负记录，因此不补算统计数据。清除星标和重置成就相互独立，两者均保留统计数据和棋谱。

只有正式人机对战会记录成就。复盘不会重复解锁，继续存档时根据棋谱中的事件恢复追踪。成就以 FC-A 编号为准，独立于显示语言。FC-A057 要求目标格无人保护时因惊吓拒绝吃子。FC-A060 要求在迅捷额外行动中吃子，紧接着在己方正常回合再次吃子。

### 局域网联机

启动支持联机的桌面版或当前源码版，选择 **局域网对战**。将邀请链接发给连接到同一可信 Wi-Fi 或有线网络的对手。房主执白。经典模式下双方独立选定各自的技能，均确认后房主才会收到双方的选择。时势造英雄模式下，房主端为 32 枚棋子独立随机分配技能，并将棋盘同步给对手。对手在浏览器打开链接并执黑。对局时请保持启动器和房主标签页开启。若系统询问是否允许访问局域网，请在可信网络上放行。部分访客网络会隔离设备，导致无法互相连接。

从首次加入到房间关闭，黑方席位始终保留。选技能或对局期间离开后，可在原标签页返回或刷新重连。关闭标签页或清除会话存储可能导致凭据丢失。若提示多个标签页在操作同一席位，请只保留一个。房主可点击 **离开局域网对局** 来结束房间。需要保留复盘时，请先导出棋谱。

请仅在可信的 IPv4 私有网络上与可信的房主对战。HTTP 明文传输的内容（包括席位凭据）可能被截获或篡改。房主浏览器负责规则判定和掷骰。断线期间计时继续，以服务器为准。已接收的行动和超时（包括迅捷响应超时）会等房主浏览器重新上线后处理。在线提示根据最近六秒的活动估算。

协议版本 1 使用版本 4 的棋谱。仅界面变化导致的游戏版本差异不影响兼容性。指令、规则解释或必填字段不兼容时应升级协议，存档格式不兼容时应升级棋谱版本。双方支持增量同步且只相差一个版本时，可只传输新增历史。重连、跨版本追赶、认输或协议和棋后会传输完整棋谱。完整历史上限为 32 MiB，超限时请在关闭房间前先导出。

### 鸣谢与许可

项目随附 [GNU GPL v3](LICENSE.txt) 和 [python-chess 许可文件](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt)。七位拟人对手使用 [Maia-3](https://github.com/CSSLab/maia3) 的 [5M ONNX 模型](https://huggingface.co/bqrio/maia3-onnx)，随附 [AGPL v3 许可](packaging/MAIA3-LICENSE.txt)。霸主使用 [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19)。桌面包内的 `licenses/stockfish/` 包含作者名单、GPL 许可、源码和构建脚本。
