#!/bin/bash
# Makes everything in ../ again (KiCad 7). The router is a separate step: run_route.sh, see README.md
set -e; cd "$(dirname "$0")"
python3 make_3d.py > /dev/null; python3 make_lib.py; bash run_sch.sh; python3 place.py; python3 fixcheck.py
python3 make_pcb.py; python3 fill.py; python3 stackup.py; python3 orient.py; python3 pcbcheck.py; python3 silkgap.py; python3 planes.py; python3 fab.py | tail -3; python3 qrcheck.py; python3 make_lit.py; rm -f ../*.kicad_prl
