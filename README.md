# Fortune Chess

[简体中文](README.zh-CN.md)

**You have mate in one. Your queen has other plans.**

You love gambits, but what if your pieces want to live? Fortune Chess gives pieces individual personalities and skills. Think twice about sacrificing that rook to attack your opponent's king, because your rook might refuse your orders or even turn traitor. The battle chronicle tells the story through the pieces’ own words.

**[Download for Mac, Windows, or Linux](https://github.com/PeppaPooh/Fortune-Chess/releases/latest)** · **[Download the browser edition](https://github.com/PeppaPooh/Fortune-Chess/raw/refs/heads/main/fortune-chess.html)**

![A Fortune Chess match showing the board, piece skills, dice rolls, and two pieces speaking in the battle chronicle](docs/images/fortune-chess-en.webp)

## Play

Play on one screen, invite a friend over LAN, or challenge an offline opponent. The desktop download includes all eight opponents.

| Your computer | Desktop download |
| --- | --- |
| Mac with Apple silicon (M-series) | [FortuneChess-macOS-arm64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-macOS-arm64.zip) |
| Mac with an Intel processor | [FortuneChess-macOS-x64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-macOS-x64.zip) |
| Windows x64 | [FortuneChess-Windows-x64.zip](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-Windows-x64.zip) |
| Linux x64 | [FortuneChess-Linux-x64.tar.gz](https://github.com/PeppaPooh/Fortune-Chess/releases/latest/download/FortuneChess-Linux-x64.tar.gz) |

Extract the entire archive. Open **Fortune Chess.app** on Mac, **Fortune Chess.exe** on Windows, or **Fortune Chess** inside the extracted folder on Linux. Starting with v1.7.0, the game opens in its own window. Closing it stops the local server, any LAN room you host and all offline opponents. [All versions](https://github.com/PeppaPooh/Fortune-Chess/releases)

**Ubuntu 24.04 and newer** may restrict Chromium’s sandbox. If startup reports a sandbox error, ask your administrator to install the complete app in a root-owned `/opt/fortune-chess` directory and load the [Fortune Chess AppArmor profile](packaging/fortune-chess.apparmor) for that path. See [Ubuntu’s user namespace guidance](https://documentation.ubuntu.com/release-notes/24.04/). Keep sandboxing enabled.

For **two players on one device**, you can also save the browser edition and open the HTML file directly.

Open **Settings** to change the language or choose what the arrow keys do on the board. These preferences are saved on this device.

Select **New Game** to play, **Game Archive** to revisit a saved match, or **Workshop** to edit the Chronicle. Choose **Quit** on the main menu or game mode screen to close the desktop app. If your browser blocks closing the tab, close it manually.

In a **LAN game**, share the invite link with a friend on the same network. White hosts and Black joins in a browser. Each player picks their own skills in Classic. Either player can offer a draw. The host can enable a 15–600 second hourglass per action. It starts at 60 seconds by default and warns you with 15 seconds left. Run out and you get bonked, losing that action. If you were responding with Swift, the original capture goes ahead.

**Play only with a trusted host on a trusted private IPv4 network.** LAN traffic, including seat credentials, travels over unencrypted HTTP. The host runs the rules and rolls the dice. Keep the host game open.

Black keeps the seat throughout setup and play, even after leaving. Return in the same tab or refresh it to reconnect. Closing the tab or clearing its session data can lose access. The clock keeps running during disconnects. If the host goes offline, accepted moves and timeouts wait for it to return. Only the host can close the room.

## Choose your battle

Your two rooks stand on opposite wings. One inspires the soldiers at its side. The other leaves no survivors.

Choose **Standard** or **Chess960**, then decide how your army gets its skills.

- **Classic** lets you choose one skill for each piece type.
- **Fortune's Hand** deals each of the 32 pieces its own random skill. Even two pawns side by side can have different talents.

In **Play vs bot**, choose your color and your opponent separately. The ranks run from Recruit, Militia, Squire and Man-at-Arms through Knight, Champion and Commander to Warlord. Each win earns a ★, up to three per bot for each combination of color, starting layout and skill mode. Each bot has eight combinations and 24 stars to collect. All Chess960 positions count together.

## Achievements and statistics

- Select **Achievements** on the home screen to browse 122 achievements in nine categories. Filter by category or show only unlocked items. Hidden achievements reveal their names and conditions when you earn them. Each unlocked card records the first unlock time, opponent, color, mode and move.
- Earn achievements in every mode. On one device, either color can unlock achievements for the shared profile. LAN players earn them for their own seat. A guest’s progress stays in their browser for that host address and port. Challenges naming a bot still require that opponent. Reviewing a saved game gives no credit.
- Achievements appear in the battle chronicle and as ten-second notifications, including on the results screen. Select **×** to dismiss it early. Up to three appear together, and the rest wait their turn. Results list achievements earned during play first, then the ones earned at game end.
- In **Play vs bot**, choose **Statistics** to see wins, losses and draws by opponent. Filter by layout, skill mode and color, or select a bot to compare its eight combinations. Results keep counting after the third star. Resigning counts as a loss. Leaving an unfinished game gives no result.
- Existing stars carry over as one star per earned combination. Statistics start with games completed in v1.6.0. Earlier versions did not keep complete win, loss and draw counts.
- **Clear progress** in the bot menu clears all bot stars. **Reset achievement** in the achievement menu clears unlocks and achievement counters. Both keep statistics and saved games. Each asks you to type `yes i'm sure` to confirm. Case and punctuation do not matter.

## On the board

- **Keyboard play** — Tab to the board and use the arrow keys to inspect squares. Press Enter or Space to select a piece and again to move. Escape clears the selection. You can still inspect squares during replay or the other player's turn.
- **Resign** during a bot or LAN game to concede the game to your opponent. The game asks for confirmation first.
- **White moves first.** Select a piece to see what its skill does.
- **Take the enemy king.** You can move through danger, but pieces may refuse orders or defect. All rolls are visible in the chronicle.
- **Use familiar chess moves.** Castling, en passant and promotion are available. Three occurrences of the same position automatically end in a draw. Open **Rules** in-game for the full details.

<details>
<summary>Rules for draws and special moves</summary>

**Threefold repetition automatically ends the game in a draw.** The opening counts. The same position must occur three times with the same side to move, even if the moves between occurrences differ. Castling rights, available en passant captures, pawn double steps, skills, active Brutal effects and return squares must match. The game tracks the original square of every pawn and every Prophet in both skill modes. Other pieces of the same type, side and skill can trade places without changing the repetition count if all other rights and effects match. A refusal spends a turn. A Swift response and the interrupted attack count together once settled. Saving and resuming preserves the count.

For example, play **Nf3 Nf6 Ng1 Ng8** twice from the starting position. The opening position has now appeared three times.

- A pawn can capture **en passant** immediately after an adjacent enemy pawn advances two squares. The opportunity expires when the turn is spent. Fear checks the landing square. Persuasion, Swift and Prophet use the pawn on its actual square.
- **Castling** works on both sides. The king and rook must be unmoved, the path clear, and the king's starting, transit and destination squares safe. This safety check applies only to castling. A converted, promoted or resurrected rook cannot restore castling rights.
- Promote a pawn to a **queen, rook, bishop or knight**. In Classic, it takes the skill assigned to that type by its **current** side, even after a defection. In Fortune's Hand, it keeps its original skill.
- **Prophet** returns the same piece to its original square if the roll succeeds and that square is empty. It keeps its current side, type and skill, including any promotion. A returning king survives the capture.
- **Swift** allows one response. After a skip or refusal, the capture proceeds without repeating the original rolls. It is cancelled if the game has ended, either original piece has left its square, or they are now on the same side.
- **Brutal** uses the attacker's skill before promotion. A successful capture forces fear on controlled squares for the opponent's next turn. Fear immunity still applies.
- If a side has no available moves on an ordinary turn, the game displays an internal error. **Report by email** opens a draft with the version, mode, turn, position and skills. You decide whether to send it. No automatic result is awarded. A Swift response can still be skipped.
- **LAN draws** require both players to agree. Declining an offer lets play continue. Both kings being absent also scores a draw in every mode. Stalemate, dead positions, insufficient material and the 50- and 75-move rules are not implemented. Even two lone kings can fight here. There is no separate fivefold threshold because the third occurrence ends the game.

</details>

## Keep the story

- **Resume a match.** Open **Game Archive → Recent 30**, select an unfinished local or bot game, and choose **Resume save**. The game saves after each action, including the chronicle and pending Swift responses. LAN archives are for review. To rejoin an active room, use the original guest tab.
- **Keep a game.** Choose **Export game** once. The permanent copy under **Manual saves** keeps updating through the end of play. **Recent 30** points to that copy while the game is among the last 30 across all modes. Older automatic saves roll off. Manual saves stay.
- **Write your own Chronicle.** Open **Workshop** from the main menu to revise lines and preview how pieces will deliver them.
- **Play in 13 languages.** Use the globe menu to switch the interface and the chronicle. The board and the dice rolls stay as you played them.

<details>
<summary>Save files and dialogue settings</summary>

By default, the arrow keys navigate squares while the board has focus. To step through moves even when a square has focus, choose **Settings → Arrow keys on the board → Review moves with ← and →**. Press **Home** for the opening and **End** for the latest action.

Desktop matches and dialogue edits live in `~/Library/Application Support/Fortune Chess/` on Mac, `%LOCALAPPDATA%\Fortune Chess\` on Windows, or `~/.local/share/Fortune Chess/` on Linux by default. Export your matches and dialogue as JSON to take them with you. The browser edition stores matches and edited lines in that browser. Export also downloads a snapshot of the current position. Download again after finishing to take the final position with you. Clearing browser data removes browser saves.

In **Workshop**, choose a language and scene to preview or edit both conversations and standalone narration. Click a placeholder to insert a piece name or square. Set a version’s weight to zero to mute it. Saved changes take effect with the next action. You can import older dialogue collections and export a complete [narrative pack](dialogue-defaults.json).

</details>

Fortune Chess is licensed under the [GNU GPL v3](LICENSE.txt). The desktop game includes [Electron](https://www.electronjs.org/), [Maia-3](https://github.com/CSSLab/maia3) and [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19).

[Developer documentation](DEVELOPMENT.md)
