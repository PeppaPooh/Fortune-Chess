# 时运棋局

[English](README.md)

**再走一步就能将死白王。黑后却有自己的打算。**

《时运棋局》是一款国际象棋变体。每枚棋子都有技能，也有自己的主意。一个骰点就能让进攻者临阵退缩，让敌军倒戈，甚至让阵亡的棋子死而复生。战场上发生了什么，棋子会在棋局记录里亲口告诉你。

**[下载 Mac、Windows 或 Linux 版](https://github.com/PeppaPooh/Fortune-Chess/releases/latest)** · **[下载网页版](https://github.com/PeppaPooh/Fortune-Chess/raw/refs/heads/main/fortune-chess.html)**

![《时运棋局》实机画面，展示棋盘、棋子技能，以及棋局记录中的骰点和对白](docs/images/fortune-chess-zh-CN.webp)

## 开始游戏

下载桌面版，即可与朋友同屏对弈、在局域网联机，或离线挑战电脑对手。

| 你的电脑 | 桌面版下载 |
| --- | --- |
| 搭载 Apple 芯片的 Mac（M 系列） | [FortuneChess-macOS-arm64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-macOS-arm64.zip) |
| 搭载 Intel 处理器的 Mac | [FortuneChess-macOS-x64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-macOS-x64.zip) |
| Windows x64 | [FortuneChess-Windows-x64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-Windows-x64.zip) |
| Linux x64 | [FortuneChess-Linux-x64.tar.gz](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-Linux-x64.tar.gz) |

请先完整解压。Mac 打开 **Fortune Chess.app**，Windows 运行 **Fortune Chess.exe**，Linux 运行解压目录中的 **Fortune Chess**。游戏会在浏览器中打开，对局期间请保持启动器开启。[查看所有版本](https://github.com/PeppaPooh/Fortune-Chess/releases)

如果只想**在同一台设备上双人对弈**，也可以保存网页版，直接用浏览器打开 HTML 文件。

选择**新对局**开始游戏，打开**对局档案**回顾存档，或进入**创意工坊**为棋子编写对白。

**局域网对战**中，房主执白，好友在同一网络下用浏览器打开邀请链接执黑。经典模式下，双方在各自的设备上选择技能。任一方均可提和。房主可开启沙漏，每次行动限时 15 至 600 秒，默认 60 秒，剩余 15 秒时提醒。超时就得挨一棒，失去本次行动机会。若在「迅捷」应对时超时，原来的吃子会继续结算。

## 选择玩法

同是你麾下的车，一辆在左翼鼓舞士气，另一辆却在右翼大开杀戒。

选择**标准**布局或**费舍尔随机棋（Chess960）**，再决定棋子如何获得技能。

- **经典模式**　为每个兵种选择一项技能。
- **时势造英雄**　双方 32 枚棋子各自随机获得一项技能。即便是肩并肩的两个兵，也可能有截然不同的本领。

选择**人机对战**后，可分别选择执子颜色与对手。八档难度依次为新兵、民兵、侍从、重装步兵、骑士、勇士、指挥官和霸主。击败对手即可在其名字旁获得一颗 ★。每位对手都有八颗星可收集，按开局布局（标准或费舍尔随机棋）、技能模式（经典模式或时势造英雄）和执子颜色（白或黑）分别记录。难度列表只显示当前组合下获得的星标。费舍尔随机棋的 960 种布局共用同一组星标。

## 棋盘上的变数

- **认输。** 人机对战和局域网对战中，点击**认输**并确认后，对手获胜。
- **白方先走。** 点击棋子即可查看它的技能。
- **吃掉对方的王。** 王可以走进敌棋控制的格子。棋子可能拒绝行动，也可能改换阵营。每次掷骰都会记入棋局记录。
- **熟悉的走法依然可用。** 王车易位、吃过路兵和升变均可使用。同一局面出现三次后自动判和。详细说明见游戏内的 **规则与判定**。

<details>
<summary>查看和棋与特殊走法的细则</summary>

**同一局面第三次出现时，游戏自动判和。** 开局计一次，三次不必连续，走子顺序也可以不同。除了棋子的位置、颜色和种类，还要看轮到哪方行动、王车易位权、能否吃过路兵、兵能否走两格、棋子技能、仍在生效的“残暴”以及影响“先知”回归的初始格。拒绝执行也会消耗一回合。“迅捷”应对与原先的进攻全部结算后才计一次。存档续弈会保留次数。

例如，从开局开始依次走 **白马 g1 到 f3、黑马 g8 到 f6、白马返回 g1、黑马返回 g8**。将这四步再走一遍，开局便第三次出现，双方和棋。

- **吃过路兵**　对方的兵从初始格走两格，落在己方兵的相邻列、同一横排时，己方兵可立即斜进到它经过的格子并吃掉它。错过这一回合便不能再吃。
- **王车易位**　长易位和短易位均可。王和车都不能移动过，中间不能有棋子。王的起点、经过的格子和终点均不能受敌方控制。
- **升变**　兵可以升为后、车、象或马。经典模式下，升变后获得本方为新兵种选择的技能。时势造英雄模式下，升变后保留原技能。
- 双方的王都离开棋盘时也判和。游戏没有引入逼和、死局、子力不足、提和、五十回合或七十五回合规则。即使只剩两王，仍可互相吃王。第三次重复时棋局已结束，因此没有单独的五次重复判定。

</details>

## 留下这局棋的故事

- **存档与复盘。** 离开前点击 **导出棋谱**。在 **历史棋局** 中可以导入、复盘或续弈。
- **给棋子写台词。** 从主菜单进入**创意工坊**，就能修改台词并预览棋子开口时的效果。
- **支持 13 种语言。** 点击地球图标切换界面和棋局记录语言。已经走过的棋和掷出的骰点照旧。

<details>
<summary>查看存档位置与对白编辑说明</summary>

复盘时可以用方向键逐步查看棋谱，按 Home 回到开局，按 End 跳到最新一步。

Mac 桌面版的存档和自定义对白保存在 `~/Library/Application Support/Fortune Chess/`，Windows 下保存在 `%LOCALAPPDATA%\Fortune Chess\`，Linux 下默认保存在 `~/.local/share/Fortune Chess/`。换设备时可以导出棋谱和对白，再导入 JSON。网页版将棋谱下载到本机，自定义对白保存在当前浏览器中。

编辑器共有 21 个场景，每个场景都可以预览，并修改开场台词、中间旁白和回应。用 `{first}`、`{second}` 代入双方棋子名，用 `{from}`、`{to}` 代入起止格。把某个版本的权重设为 0 即可停用，保存后的修改从下一次行动起生效。[原始对白](dialogue-defaults.json)

</details>

《时运棋局》采用 [GNU GPL v3 许可](LICENSE.txt)。桌面版包含 [Maia-3](https://github.com/CSSLab/maia3) 和 [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19)。

[开发者文档](DEVELOPMENT.md#简体中文)
