<img src="packaging/icon.png" width="128" alt="时运棋局的马与骰子">

# 时运棋局 · Fortune Chess

[English](README.md) · 简体中文

**再走一步就能将死白王。黑后却有自己的打算。**

《时运棋局》是一款可以同屏对弈，也可以挑战 Maia 的国际象棋变体。你下达军令，棋子却可能临阵退缩、倒戈，甚至死而复生。每次掷骰的结果都会公开，棋局记录还会写下交战双方的对白。

> 黑后准备从 b8 进军 b2，给予白王最后一击。
>
> *「怕死」· 白王 · a1 · 掷出 1 · 生效*
>
> **白王**　你敢再向前一步试试？
>
> 白王怒目而视，浑身散发着令人胆寒的杀气。黑后竟被这位命悬一线的君王吓得不敢动弹。
>
> **黑后**　……今日暂且饶你一命。

## 开始游戏

**想和电脑下棋，请下载桌面版。** 从 [Releases](https://github.com/PeppaPooh/Fortune-Chess/releases) 选择与你的电脑匹配的压缩包，完整解压后再运行。请选带平台名称的 ZIP，GitHub 自动生成的 Source code 是给开发者用的。

| 电脑 | 选择的版本 | 启动方式 |
| --- | --- | --- |
| 搭载 Apple 芯片的 Mac（M 系列） | macOS-arm64 | 打开 **Fortune Chess.app** |
| 搭载 Intel 处理器的 Mac | macOS-x64 | 打开 **Fortune Chess.app** |
| 64 位 Windows（x64） | Windows-x64 | 在解压后的文件夹内运行 **Fortune Chess.exe**，保留同目录下的其他文件 |

不确定自己的 Mac 属于哪一类时，可以打开苹果菜单中的“关于本机”，查看芯片或处理器名称。

启动后，默认浏览器会打开本机棋局。对局期间请保持启动器窗口开启。如果关掉了网页，点击 **Open game** 即可重新打开游戏页面。结束前请先导出想保留的棋谱，再点击 **Quit**。

只想和朋友同屏对弈时，也可以单独下载 [fortune-chess.html](fortune-chess.html)，用现代浏览器打开。单独打开网页文件时无法使用 Maia 或本机存档目录。

点击地球图标可随时切换界面、旁白和对白。游戏支持简体中文、英语、西班牙语、法语、德语、俄语、日语、韩语、印地语、他加禄语、阿拉伯语、波斯语和斯瓦希里语。切换语言会重新讲述同一局棋，走法和骰点保持不变。

## 挑战 Maia

从 v1.1.9 起，桌面版内置 Python、[Lc0](https://github.com/LeelaChessZero/lc0) 引擎和三个 [Maia](https://github.com/CSSLab/maia-chess) 模型。引擎通过 Eigen 在 CPU 上运算。解压后即可离线对弈，无需另装引擎、下载模型或配置显卡。

选择 Maia 1200、1500 或 1800，再选择执棋颜色。数字代表模型的训练水平，技能和骰点也会影响实战表现。电脑会随机分配技能，能直接吃王时优先吃王。其余情况下，Maia 会按普通国际象棋规则进行单节点搜索。如果当前局面没有可用的标准走法，游戏会根据子力和安全性选择备用走法，并在棋局记录中注明。

## 怎样获胜

白方先给六种棋子各选一项技能，再由黑方选择。不同种类的棋子可以用同一项技能，也可以随机分配。白方先走。

**目标是吃掉对方的王。** 遭到将军时可以不应将。王也可能因为倒戈或逃离棋盘而使己方落败。防守方的技能结算完毕后，胜负才会确定。

- **怕死**　每枚控制目的格的敌方棋子都能掷一次骰子。哪怕只有一枚掷出 1，进军也可能被叫停，并消耗本次行动。
- **劝降**　吃子前，控制目标格的进攻方棋子有机会招降对手。若劝降成功，双方都留在原位，被劝降的棋子改换阵营。
- **惊吓**　攻击拥有“骇人”技能的棋子时，进攻者可能临阵退缩。如果它已经因为怕死而拒绝行动，再受惊吓就可能逃出棋盘。

打开 **规则与判定** 可查看全部七项技能及其相互作用。点选棋子可查看技能。金色标记表示最近一次尝试的走法，包括未执行的军令。蓝色标记表示受技能影响的格子。

## 和棋与特殊走法

**同一局面第三次出现时，游戏自动判和。** 开局计一次，三次不必连续，走子顺序也可以不同。除了棋子的位置、颜色和种类，还要看轮到哪方行动、王车易位权、能否吃过路兵、兵能否走两格、棋子技能、仍在生效的“残暴”以及影响“先知”回归的初始格。拒绝执行也会消耗一回合。“迅捷”应对与原先的进攻全部结算后才计一次。存档续弈会保留次数。

例如，从开局开始依次走 **白马 g1 到 f3、黑马 g8 到 f6、白马返回 g1、黑马返回 g8**。将这四步再走一遍，开局便第三次出现，双方和棋。

- **吃过路兵**　对方的兵从初始格走两格，落在己方兵的相邻列、同一横排时，己方兵可立即斜进到它经过的格子并吃掉它。错过这一回合便不能再吃。
- **王车易位**　长易位和短易位均可。王和车都不能移动过，中间不能有棋子。王的起点、经过的格子和终点均不能受敌方控制。
- **升变**　兵可以升为后、车、象或马，并获得本方为该兵种选择的技能。
- 双方的王都离开棋盘时也判和。游戏没有引入逼和、死局、子力不足、提和、五十回合或七十五回合规则。即使只剩两王，仍可互相吃王。第三次重复时棋局已结束，因此没有单独的五次重复判定。

## 存档、复盘与对白编辑

**游戏不会自动存档。** 点击 **导出棋谱** 保存本局。在 **历史棋局** 中可以导入 JSON、复盘或续弈。用方向键逐步查看棋谱，按 Home 回到开局，按 End 跳到最新一步。

| 启动方式 | 数据位置 |
| --- | --- |
| macOS 桌面版 | `~/Library/Application Support/Fortune Chess/` |
| Windows 桌面版 | `%LOCALAPPDATA%\Fortune Chess\` |
| 源码启动 | [server.py](server.py) 所在目录 |
| 单独打开 HTML | 棋谱下载到本机，自定义对白保存在当前浏览器中 |

桌面版和源码版将棋谱存入 `saved_games/`，将自定义对白写入 `dialogue.json`。换电脑或更换启动方式时，可导出并重新导入 JSON，或将上述文件夹和文件复制到新的数据目录。

点击 **棋局记录** 旁的 **编辑对白**。编辑器默认打开当前游戏语言的对白，操作界面有中文和英文两种。可搜索 21 个场景，选择不同棋子预览，并分别编辑开场台词、中间旁白和回应。实战中，`{first}` 和 `{second}` 会替换为双方棋子名，`{from}` 和 `{to}` 会替换为起止格。

把某个版本的权重设为 0 可停用该版本。有多个等权重版本时，同一场景会避免连续使用相同台词。点击 **保存修改** 后，从下一次行动起生效。导出时会一并保存所有语言的对白。原始内容见 [dialogue-defaults.json](dialogue-defaults.json)。

## 从源码运行

以下步骤供开发者使用。请在项目根目录运行命令，并使用 Python 3.10 或更高版本。

- macOS 或 Linux 下运行 `python3 server.py`。Mac 也可双击 [Play.command](Play.command)。
- Windows 下运行 `py -3 server.py`。
- 源码版如需对战 Maia，请按下方说明构建引擎，或安装支持 Eigen 的 Lc0。可通过环境变量 `LC0_PATH` 指定可执行文件的完整路径。Mac 上也可使用 `brew install lc0`。
- 保持终端开启。按 Ctrl+C 停止服务器。

### 测试

自动测试使用 Python 3.12 和 Node.js 22。下列命令适用于 Bash。棋谱测试也需要 Node.js。

```bash
python3 server.py --smoke-test
python3 engine_test.py
for suite in engine.test.cjs repetition.test.cjs dialogue.test.cjs chronicle.test.cjs defense.cjs effects.cjs flow.cjs results.cjs review.cjs v111.cjs; do
  node "$suite" || exit 1
done
python3 archive_test.py
```

构建或安装 Lc0 后，再运行 `python3 models_test.py` 和 `python3 conversion.py`，检查三个模型及棋子倒戈后的特殊局面。

### 打包桌面版

请在目标平台上使用带 Tk 的 Python、Git 和 C++17 编译器。macOS 需要 Xcode 命令行工具。Windows 需要 Visual Studio 的“使用 C++ 的桌面开发”工具。首次构建时需联网获取引擎和依赖。在干净的虚拟环境中运行以下命令。

```bash
python -m pip install pyinstaller==6.22.3 meson==1.7.2 ninja==1.11.1.4
python packaging/build_lc0.py
python -m PyInstaller --clean --noconfirm packaging/fortune_chess.spec
```

[引擎构建脚本](packaging/build_lc0.py) 固定使用 Lc0 v0.31.2 和 Eigen 3.4.0，在 Windows 上静态链接 zlib。打包前会检查 Eigen 是否可用。[打包配置](packaging/fortune_chess.spec) 会将引擎、模型、游戏资源、中英文说明和许可文件一起打包。

macOS 分发 `dist/Fortune Chess.app`，Windows 分发完整的 `dist/Fortune Chess/` 目录。对打包后的程序运行 `--smoke-test` 会让三个 Maia 模型各走一步，任何一个失败都会使检查失败。

### GitHub Actions

- [测试工作流](.github/workflows/test.yml) 在 Linux、Windows 和 macOS 上检查游戏、存档和复盘。
- [构建工作流](.github/workflows/release.yml) 在 main 分支的游戏网页或打包文件更新后运行，也可通过 **Run workflow** 手动触发。三个平台的构建产物分别为 Apple 芯片 Mac、Intel Mac 和 Windows x64 的 ZIP 压缩包。
- 推送形如 `v1.1.10` 的版本标签还会生成包含压缩包及 SHA-256 校验值的发布草稿。发布前请核对内容。当前工作流未使用发行者证书或 Apple 公证服务。
- 如需复用已有的构建产物，请从成功构建的 Actions 链接中复制数字运行 ID，再打开 **Actions → Publish existing build artifacts → Run workflow**，填入运行 ID 和发布标签。工作流会把三个 ZIP 包和 `SHA256SUMS.txt` 添加到对应的发布，或在该构建的提交上新建发布草稿。请选用产物尚未过期的构建。 [工作流](.github/workflows/publish-artifacts.yml)

## 鸣谢与许可

项目随附 [GNU GPL v3](LICENSE.txt) 和 [python-chess 许可文件](vendor/chess-1.11.2.dist-info/licenses/LICENSE.txt)。三个模型来自 [Maia Chess](https://github.com/CSSLab/maia-chess/tree/master/maia_weights)。[Leela Chess Zero](https://github.com/LeelaChessZero/lc0/tree/v0.31.2) 通过 [Eigen](https://gitlab.com/libeigen/eigen/-/tree/3.4.0) 在本机运行模型。桌面包内的 `licenses/lc0/` 包含引擎出处及相关许可，自动构建的版本还附带引擎和依赖的源码。

