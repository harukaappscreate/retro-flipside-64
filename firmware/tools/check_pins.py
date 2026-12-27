#!/usr/bin/env python3
"""Compares the pins in src/wires.rs with the netlist that KiCad made from the schematic.
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
text = open(f'{root}/../hardware/retro-flipside-64.net', encoding='utf-8').read(); net = {}
for n in re.split(r'\(net \(code', text)[1:]:
    name = re.search(r'\(name "([^"]*)"', n)[1].split('/')[-1]
    for m in re.finditer(r'\(node \(ref "U3"\) \(pin "\d+"\) \(pinfunction "IO(\d+)', n): net[m[1]] = name
src = {m[1]: m[2] for m in re.finditer(r"GPIO(\d+)<'static>[,;]?\s*(?:// |/\* )(\w+)", open(f'{root}/src/wires.rs', encoding='utf-8').read())}
bad = [(g, n, net.get(g)) for g, n in src.items() if net.get(g) != n]
missing = {g: n for g, n in net.items() if g not in src and not n.startswith('unconnected') and n not in ('BOOT', 'USB_DP', 'USB_DM')}
print(len(src), 'pins compared, wrong:', bad, 'not used:', missing); assert len(src) >= 14 and not bad and not missing
