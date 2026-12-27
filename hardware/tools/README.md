# tools

The scripts that made this board. They were written for KiCad 7.0.11 on Linux (`pcbnew`, `kicad-cli`), with NumPy, Shapely, qrcodegen, OpenCV and gerbv, and run in
this folder. `make_all.sh` makes everything in `../` again. Comments are in Japanese.

1. `design.py`: every part, what it is wired to, and where it is. The rest is made from this file.
2. `make_3d.py`, `make_lib.py`: 3D shapes, and the library `../lib` with a copy of every symbol and footprint of the board, so that it looks the same in each version of KiCad.
3. `check.py`: does every pin exist, is every net used twice?
4. `make_sch.py`: the schematic, one page for each block (`run_sch.sh`). `netcmp.py` compares its netlist with `design.py`.
5. `place.py`: whether anything overlaps.
6. `fixed.py`: all wires that follow a rule: the 64 squares, the margins, the way back of the lights' data, the eight ADC lines. `fixcheck.py` looks at the gaps between them.
7. `route_prep.py`, `route.cpp`: the router for the strip above the board (`run_route.sh`). `route_best.txt` and `route_best.json` are its result.
8. `qr.py`: the QR code and its white shapes. `make_pcb.py` puts it all into the board, with the silkscreen (`silk.py`). `fill.py` fills the planes and runs KiCad's design rule
   check. `stackup.py`: layers and colors.
9. `orient.py`, `pcbcheck.py`: read the finished board again: polarity, every pad against `design.py`, and that there is nothing on the back under the code. `silkgap.py`: is the
   silkscreen at least 0.15 mm away from every opening of the solder mask? `planes.py` measures
   whether GND, 5 V and 3.3 V still hang together if the copper has to be 0.8 mm wide.
10. `fab.py`: Gerber and drill files, parts list with shops (`sources.csv`), positions. `qrcheck.py`: turns the Gerber file of the back into a picture and reads the code. `make_lit.py`: a copy of the board
    for the 3D pictures, with lights that are on. `view.py`: flat pictures.

`from_my_earlier_boards/` holds the footprint of the ESP32-S3 module from [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k). It starts from KiCad's library.
`haruka_apps_8.bdf` is [my font](https://github.com/harukaappscreate/haruka-apps-font).
