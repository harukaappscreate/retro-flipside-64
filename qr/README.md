# The code on the back

| File | |
|---|---|
| `reversi_board.js` | The game, a program for [Playload](https://kitao.dev/playload/) by kitao |
| `reversi_board.segments.json` | What is in the QR code: the address as three parts, as [Base36.4](https://github.com/harukaappscreate/base36.4) cut it |

The game is `examples/reversi.js` of Base36.4 without its music, its page of rules and its Japanese: with less in the code, the modules are larger (0.58 mm
instead of 0.518 mm). In 16 games it chose the same squares as the longer one.

Playload packs a program into an address. Base36.4 writes most of that packed text in capital letters and digits, because a QR code needs only 5.5 bits for each of those.

| | |
|---|---|
| QR code | version 35, 157 x 157 modules, error correction L |
| Characters | 3,087 |
| Bits | 18,365 of 18,448 |
| Module on the board | 0.58 mm, 95.7 mm with its margin |

`../hardware/tools/qr.py` makes the modules and the white shapes from the `segments.json`. `../hardware/tools/qrcheck.py` reads the finished Gerber file.

Error correction L can repair little. Do not put a sticker or a logo on the code.
