#!/usr/bin/env python3
"""Puts the program and the QR code into the page: make_page.py flipside_web.wasm ../docs
Copyright (c) 2026 haruka_apps. MIT License."""
import base64, io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../../hardware/tools')
import qr
from PIL import Image
m = qr.matrix(); n = len(m); im = Image.new('P', (n + 8, n + 8), 0); im.putpalette([255, 255, 255, 12, 47, 34])
for y in range(n):
    for x in range(n): im.putpixel((x + 4, y + 4), m[y][x])
b = io.BytesIO(); im.save(b, 'PNG', bits=1, optimize=True)
s = open(HERE + '/page.src.html', encoding='utf-8').read()
s = s.replace('@WASM@', base64.b64encode(open(sys.argv[1], 'rb').read()).decode()).replace('@QR@', base64.b64encode(b.getvalue()).decode()).replace('@URL@', qr.url().replace('&', '&amp;'))
open(sys.argv[2] + '/index.html', 'w', encoding='utf-8').write(s); open(sys.argv[2] + '/.nojekyll', 'w'); print('index.html', len(s) // 1024, 'KB')
