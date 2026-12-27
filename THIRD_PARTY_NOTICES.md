# Third-party notices

## Hardware

- Most symbols and footprints come from the KiCad libraries (CC-BY-SA 4.0 with the KiCad library exception,
  https://www.kicad.org/libraries/license/). `hardware/lib` holds copies of them. Some are changed: the ESP32-S3 module (without the keep-out area at the
  antenna, because no radio is used), 3D shapes, silkscreen.
- The 3D shapes in `hardware/lib` were drawn from the makers' data sheets.

## The code on the back (`qr/`)

- The program is by haruka_apps (MIT). It runs in **Playload** by Takashi Kitao (MIT, https://github.com/kitao/playload), which is not in this repository: the
  phone loads it from kitao's site. This project is not connected with Playload or its author.
- QR Code is a registered trademark of DENSO WAVE INCORPORATED.

## The page in the browser (`docs/`)

- It loads nothing from other places. It contains the code of this repository and Rust's `core` library
  (MIT OR Apache-2.0, https://github.com/rust-lang/rust; texts in `firmware/licenses/rust-std/`).

## Firmware (`firmware/dist/`)

- The images contain ESP-IDF's boot program, Rust crates and others:
  [firmware/THIRD_PARTY_NOTICES.md](firmware/THIRD_PARTY_NOTICES.md), texts in `firmware/licenses/`.

## Tools

- `hardware/tools/qr.py` uses qrcodegen by Project Nayuki (MIT, https://www.nayuki.io/page/qr-code-generator-library), not included.

## By haruka_apps (MIT, as this repository)

- the circuits for USB-C, 3.3 V and the ESP32-S3 from https://github.com/harukaappscreate/retro-giant-68k
- the rules of the game started from `reversi.h` in https://github.com/harukaappscreate/retro-game-pad-16
- the letters from https://github.com/harukaappscreate/haruka-apps-font

The names ESP32-S3 and others belong to their owners. They are used here only to say what is meant.
