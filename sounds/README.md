# Fortune Chess sound files

Put recordings directly in this folder beside this guide. Use lowercase filenames and choose MP3, WAV or OGG for each sound. For example, `move.wav` and `brutal.mp3` can coexist. If several versions of one cue exist, the browser tries MP3, WAV and OGG in that order.

Reload the game after adding or replacing files. Missing cues stay silent. To preview the move recording, adjust the volume slider.

| Filename example | When it plays |
| --- | --- |
| `move.mp3` | Ordinary move |
| `capture.mp3` | Ordinary capture, including en passant |
| `castle.mp3` | Castling |
| `promotion.mp3` | Pawn promotion, after the move or capture |
| `victory.mp3` | A side wins |
| `draw.mp3` | Draw |
| `fear.mp3` | 怕死 triggers |
| `scare.mp3` | 惊吓 triggers |
| `surrender.mp3` | 劝降 succeeds |
| `brutal.mp3` | 残暴 captures a piece, replacing the ordinary capture sound |
| `inspire.mp3` | 鼓舞 protects an ally |
| `brave.mp3` | 勇猛 resists fear or fright |
| `swift.mp3` | 迅捷 grants a response |
| `eloquent.mp3` | 善辩 helps persuade a piece |
| `prophet.mp3` | 先知 brings a piece back |

When several cues trigger together, they start 220 ms apart and can overlap. Put all layers for a single cue in one recording.

LAN guests load these clips from the host. Desktop builds include the recordings present at build time. Commit the files in this folder to include them in the next GitHub build.
