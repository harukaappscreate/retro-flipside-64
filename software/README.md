# The game of the front

| Folder | |
|---|---|
| `game` | Rules, computer player, lights, sounds, buttons (Rust, `no_std`). Millivolts go in, 66 colours and one tone come out. It knows nothing of the ESP32 or the browser |
| `web`, `page` | The page: the program, and the drawing of the board |

`build.sh` runs the tests, `build.sh web` also makes `../docs/index.html`. It needs Rust, and for the page a nightly Rust with its source and Python 3 with Pillow, Shapely and
qrcodegen. `page/make_images.py` cuts the board out of KiCad's 3D pictures.

| Test | |
|---|---|
| `same_as_qr.rs` | 2,000 positions with the answers of the program in the QR code (`make_positions.mjs` asks it). Also the known numbers of all games up to 9 moves |
| `buttons.rs` | The ladder with resistors that are not perfect, and contacts that bounce |
| `table.rs` | 100 whole games, the limit of 300 mA, the three buttons, the dimming after three minutes |
| `chain.rs` | Reads the data for the lights as the lights do |
