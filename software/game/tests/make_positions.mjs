// Asks the game in the QR code itself: plays games with some random moves, and
// writes down which square it chooses. node make_positions.mjs > qr_game.txt
// Each line: level, the 64 squares (. empty, 1 the player, 2 the computer), the square.
// Copyright (c) 2026 haruka_apps. MIT License.
import { readFileSync } from 'fs';
const src = readFileSync(new URL('../../../qr/reversi_board.js', import.meta.url), 'utf8');
const pcg = new Proxy({}, { get: () => ({}) }), scr = [...Array(20)].map(() => [...Array(20)].map(() => ({})));
const ask = new Function('pcg', 'scr', 'play', 'btnp', 'spr', 'performance', src + `
;return {
  legal: (t, side) => a(t, side), put: (t, q, side) => r(t, q, side),
  think: (t, level) => { T = t.slice(); O = level; l(2); let n = 0; while (G && !G.next().done) n++; G = 0; return [B, n]; } };`)(pcg, scr, () => 0, () => false, () => 0, { now: () => 0 });
let seed = 20261227; const rnd = n => (seed = (seed * 1103515245 + 12345) & 0x7fffffff, (seed >> 8) % n);
const out = new Map();
for (const level of [2, 3]) {
    let got = 0;
    while (got < 1000) {
        let t = Array(64).fill(0), side = 1; t[27] = t[36] = 2; t[28] = t[35] = 1;
        for (;;) {
            const w = ask.legal(t, side);
            if (!w.length) { if (!ask.legal(t, 3 - side).length) break; side = 3 - side; continue; }
            let q = w[rnd(w.length)];
            if (side === 2) {
                const line = `${level} ${t.map(v => '.12'[v]).join('')}`;
                if (!out.has(line)) { const [b] = ask.think(t, level); out.set(line, b); if (++got > 1000) break; }
                if (rnd(4)) q = out.get(line);        // mostly its own choice, sometimes another one
            }
            ask.put(t, q, side); side = 3 - side;
        }
    }
}
const n = { 2: 0, 3: 0 };
for (const [k, v] of out) if (n[k[0]]++ < 1000) console.log(k, v);
