# Firmware of RETRO FLIPSIDE 64

For the ESP32-S3-WROOM-1 N16R8. Rust with esp-hal, no operating system.

**The board has not been manufactured, so this firmware has never run on it.**

| | |
|---|---|
| The game, the reading of the buttons, and the data for the lights (`../software/game`) | 11 tests pass |
| The pins in `src/wires.rs` against KiCad's netlist (`tools/check_pins.py`) | 14 of 14 |
| Espressif's QEMU, without buttons, lights and sound | starts, plays, and answers to the keys |
| A real ESP32-S3 N16R8 on another board, without these parts (`dist/test_on_bare_esp32s3_app.bin`, 2026-12-27) | plays both sides as text. A step takes 99 us with measuring eight voltages, and none was late after the first five seconds. The slowest answer in a log of 25 moves: 5 ms for 496 positions |
| Buttons, lights, sounder | **not tested**. Written from the data sheets |

This is an unofficial project, not affiliated with Espressif. No warranty.

## Put it on the board

`dist/retro-flipside-64.bin` goes to address `0x0`:

    esptool --chip esp32s3 write-flash 0x0 retro-flipside-64.bin

If the computer does not see the board, hold BOOT, press EN, let go of BOOT, and try again.

## Without the board

The same program notices that the ladders of buttons are missing and shows the game as text, on the USB port and on GPIO 43 and 44 (115200 baud). Keys there, also on the real board: `d3` presses D3,
`n` NEW, `l` LEVEL, `s` SOUND, `v` picture on and off.

`dist/test_on_bare_esp32s3_app.bin` is for an ESP32-S3 with 16 MB of flash that already has a boot program and starts what is at `0x10000`. It takes the place of the
program that is there. The computer plays both sides on level 3, game after game, and every 5 seconds the program tells how long its steps and its thoughts took. Many ESP32-S3 boards have two USB sockets; the text comes out of both. If the board
has one WS2812B on GPIO 48, it shows YOU.

## How it works

- Core 0, every millisecond: measure the eight rows, read the three buttons, one step of the game. Every 16 ms the colours go out through SPI and DMA, four bits for each bit of a light.
- Core 1 only thinks for the computer player, so the lights go on meanwhile.
- The sounder sits between two pins that always move against each other. In silence both are low, so that no voltage stays on it.
- The limit of 300 mA is in the game itself (`limit` in `../software/game/src/game.rs`), so the page and the tests use it as well.

## Build

Needs Rust with the `esp` toolchain ([espup](https://github.com/esp-rs/espup)) and `espflash`.

    ./build.sh          # tests, then dist/retro-flipside-64.bin
    ./build.sh test     # also the one for a bare ESP32-S3
    QEMU=out.bin ./build.sh   # also one for qemu-system-xtensa -M esp32s3

## License

MIT (c) 2026 haruka_apps. The images in `dist/` contain software by others:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and `licenses/`.
