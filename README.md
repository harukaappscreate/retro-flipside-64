# RETRO FLIPSIDE 64 (rev 0.1)

**Pull the plug, turn it over, and scan the back. The game is still there.**

![The board in the middle of a game](images/board_3d.jpg)

The front is a reversi board with 64 buttons and 64 lights. The back is one large QR code, and in it is the whole program of the same
game. No battery, no display.

In the 1980s, computer magazines printed whole games on their pages, and you typed them in at home. This board prints its own program
on its back. Your phone does the typing.

![The back of the board with the QR code](images/board_back.jpg)

*You can scan this picture. 3D drawings made from the KiCad files, not photos.*

### ▶ [Play it in your browser](https://harukaappscreate.github.io/retro-flipside-64/)

[![Playing, pulling the plug, and turning the board over](images/playing.gif)](https://harukaappscreate.github.io/retro-flipside-64/)

An entry for **Retro Board Jam 2026** (fabPlane) by haruka_apps.

**Printed on paper in black and white, the code already opens the game** with the normal camera of an iPhone and of Android phones, 3 times of 3 each.
[What has been checked](#what-has-been-checked-and-what-has-not)

> **This is an unofficial project by one person, not affiliated with fabPlane, Espressif, Playload or Pyxel.**
> **The board has not been manufactured or tested yet.** Use at your own risk. No warranty.

## What is in the code, and what is not

- **In it:** the rules, the computer player with its three levels, the pictures and the sounds. 3,087 characters, a QR code of version 35.
- **Not in it:** the player that runs the program, [Playload](https://kitao.dev/playload/) by kitao (MIT). Your phone gets it from kitao's site, so **the
  phone needs the internet**. If that site goes away or changes the form of its addresses, the code on the board no longer opens. Silkscreen cannot be updated.
- A game on the back starts from the beginning. It does not go on where the front stopped.

The program was squeezed into the code with [Base36.4](https://github.com/harukaappscreate/base36.4), an earlier project of mine.

## Playing on the board

Plug in USB-C. You are orange and begin, the board is white.

| | |
|---|---|
| Squares that blink weakly | You can play here. Press one |
| YOU, CPU | Whose turn it is |
| A square blinks red twice | You cannot play there |
| YOU or CPU blinks three times | That side has no square and passes |
| The lights line up from two corners | The end: the stones are counted. The winner's side blinks. Any square starts a new game |
| **NEW** | Hold it for a second: a new game. The board goes dark line by line meanwhile |
| **LEVEL** | 1, 2, 3, or 2P for two people |
| **SOUND** | On and off |

On levels 2 and 3 the front and the back choose the same squares: compared on 2,000 positions, with the program from the QR code itself.

## How it works

**Eight buttons on one wire.** A normal matrix needs wires in two directions, and they cross. Crossing wires need vias, and vias would be holes in the
QR code. So the eight buttons of a row sit on one ladder of resistors:

    3.3 V ─ 6.8k ─┬─ 1k ─┬─ 1k ─┬─ 1k ─┬─ 1k ─┬─ 4.7k ─┬─ 4.7k ─┬─ 4.7k ─┐
                  A      B      C      D      E        F        G        H      each button connects its point to GND
             0 mV    423    750   1010   1222     1852     2189     2399   at the ESP32-S3

The voltage tells which one is pressed. With 1 % resistors, a contact of up to 100 Ω and 60 mV of error in the ADC, the nearest limit is still 70 mV away (calculated).
Two buttons in one row: only the left one is seen. Two rows at once: nothing counts until all are let go.

**No holes under the board.** All 64 squares are wired on the top layer with one repeated pattern. The vias are in the 6 mm margins left and right. A script
counts what is on the back in the area of the code: 0 vias, 0 holes, 0 wires.

**White is printed, not black.** The white silkscreen is the light part of the code and its margin, the green solder mask is the dark part. A module is 0.58 mm. The
white shapes are 0.05 mm smaller on each side, because ink spreads.

**The lights** are 66 WS2812B-2020-V6 in one chain. All of them on full white would take about 2.4 A. The program adds up what it is about to show and stays below 300 mA.

## The board

![The front with a game](images/board_front.jpg)

108 x 138 mm, 1.6 mm, 4 layers, 310 parts, all on the front. Matte green solder mask, white silkscreen. No radio is used.

| Part | What it does |
|---|---|
| 67 x C&K PTS645SL43SMTR92 LFS | The squares, NEW, LEVEL and SOUND |
| 66 x Worldsemi WS2812B-2020-V6 | The lights |
| ESP32-S3-WROOM-1 N16R8 | The game on one core, the thinking on the other |
| Same Sky CPT-9019S-SMT-TR | The sounds |
| 74AHCT1G125 | Lifts the data for the lights from 3.3 V to 5 V |
| USB-C, fuse, two protection parts, AP2112K | 5 V and 3.3 V, the same circuit as in [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k) |

| GPIO | |
|---|---|
| 4, 5, 6, 7, 8, 9, 2, 1 | Rows 1 to 8 (ADC) |
| 10, 11, 12 | NEW, LEVEL, SOUND |
| 46 | The lights. Has to be low when the board starts |
| 17, 18 | Both ends of the sounder |
| 0, 19, 20, 43, 44 | BOOT, USB, serial port on the test points |

## Building one

Nobody has built it yet, so take this as the plan.

1. **Order the board with assembly.** `hardware/manufacturing/retro-flipside-64_gerbers.zip`: 4 layers, 108 x 138 mm, 1.6 mm, ENIG finish, smallest hole 0.2 mm,
   **matte green** solder mask, **white** silkscreen. Parts are in `..._bom.csv`, with a shop and a link for each, their places in `..._positions.csv`. One side only.
   PCBWay asks for an extra charge for matte green.
2. **Write this into the notes of the order:** *"The white pattern on the back is a QR code. Please do not correct, invert or edit it, and add no text to it."* And:
   *"The LEDs WS2812B-2020-V6 are moisture sensitive (MSL 5a). Please buy them from the link in the parts list, or ask me."* At PCBWay, also choose
   "Contains sensitive components" for the assembly.
   **The order number must not land in the code.** `WayWayWay` is printed below it, and PCBWay puts the number there if you choose "Specify a location".
   With another factory, choose "no number" or a place outside of the code.
3. **Check the power first.** Plug in USB-C and measure 5V and 3V3 against GND at the test points. Use the USB port of a computer or a charger, not a small hub: there
   are about 200 µF on 5 V, 20 times the 10 µF that USB 2.0 allows at plug-in. A weak supply may switch off or start again.
4. **Firmware:** write `firmware/dist/retro-flipside-64.bin` to address `0x0` ([how](firmware/README.md#put-it-on-the-board)).
5. Four rubber feet at the corners of the back, or M3 screws. There is nothing to solder by hand.

## What has been checked, and what has not

| | |
|---|---|
| Schematic and board in KiCad 10.0.9 ([reports](hardware/checks)) | 0 errors, 0 warnings, 0 unconnected |
| Silkscreen against pads, holes and openings of the solder mask, both sides | at least 0.17 mm apart (PCBWay asks for 0.15 mm). On the back, the nearest opening is 3.5 mm away from the code |
| The finished Gerber file of the back, turned into a picture | ZBar, ZXing and OpenCV read it: all 3,087 characters are right. Each of the 24,649 modules is right, and it is not mirrored |
| The code on paper, at 92 % of its size, in black and white | An iPhone and Android phones opened the game with their own camera, 3 times of 3 each |
| The 3D picture of the back on a monitor, white on green | An iPhone and an Android phone opened the game with their own camera |
| The computer player against the one in the QR code | The same square in 2,000 of 2,000 positions (levels 2 and 3) |
| 100 whole games through button, voltage and lights, on a computer | All reach the end. The lights take at most 291 mA, as the program counts it |
| The pins of the firmware against the schematic | 14 of 14 |
| The firmware in Espressif's QEMU, without buttons and lights | starts, plays, and answers |
| A real ESP32-S3 on another board, without these parts (2026-12-27) | The computer plays both sides, shown as text. A step of the game, with measuring eight voltages, takes 0.1 ms of every millisecond. The slowest answer in a log of 25 moves took 5 ms |
| Footprints of the buttons, the lights and the sounder | compared with the drawings in the makers' data sheets |
| **The board: power, buttons, lights, sound** | **not made, not tested** |
| **The code as real silkscreen** | **not tested.** How much the ink spreads is not known |
| Parts, looked up on 2026-12-27 | Every part was in stock somewhere, for at least 10 boards. The lights were seen at LCSC and TME, not at DigiKey or Mouser. If they cannot be bought: Adafruit 4684 (WS2812B-2020) has the same pads |
| Current from USB, and the first moment after plugging in (about 200 µF on 5 V, outside of the USB 2.0 rule) | **not measured** |

## Is it new?

Reversi boards with 64 lights exist, and so do games in QR codes, such as MattKC's Snake. What I wanted was both on the two sides of one board. When I searched on 2026-12-27, in English
and Japanese, I found no circuit board with a complete, playable game printed on it as a QR code. I may have missed one.

## Files

| Folder | |
|---|---|
| [hardware](hardware) | KiCad project (made with KiCad 7, checked with KiCad 10), [schematic as PDF](hardware/retro-flipside-64-schematic.pdf), `manufacturing/` with Gerbers, parts list and positions, [checks](hardware/checks), and the [scripts](hardware/tools) that made it |
| [qr](qr) | The program on the back, and how it became the code |
| [software](software) | The game of the front in Rust. The page and the firmware both use it |
| [firmware](firmware) | Source for the ESP32-S3, how to build, and `dist/` with files to flash |
| [docs](docs) | The page |

## How AI was used

An AI assistant, **Claude** (Anthropic), did the design work and wrote the code. The idea and the specification came out of my work with another AI chat. I decided on the idea, the name, the
version of the code, the colour of the buttons and the words on the back, scanned the code from paper and from the monitor, tried the page, and ran the checks in KiCad 10 on my computer.

- Claude read the data sheets, picked parts, and wrote scripts that make the parts' drawings, the schematic, the board with the code, and the Gerber files (`hardware/tools`).
- It wrote the game in Rust, the page, the firmware and the tests.

What we learned:

- The specification had seven equal resistors in each ladder. Then G and H are only 127 mV apart. With three larger ones at the end, no two columns are closer than 210 mV (both calculated).
- "Three equal samples in a row" was not enough for a button. While a contact bounces, the capacitor on the wire makes an average, and that looks like another column. A test with
  bouncing contacts found it. Now it is twelve samples, 12 ms.
- Rows 7 and 8 use GPIO 2 and 1. In that order the eight wires reach the chip without crossing each other.

## License

MIT (c) 2026 haruka_apps. Parts by others: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

QR Code is a registered trademark of DENSO WAVE INCORPORATED. Other names belong to their owners and are used here only to say what is meant.
