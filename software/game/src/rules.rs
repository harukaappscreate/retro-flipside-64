//! Rules and computer player. The computer player chooses the same squares as
//! the game in the QR code on the back of the board (qr/reversi_board.js) on
//! levels 2 and 3.
//!
//! A side is a 64-bit number, square = row * 8 + column.

const NO_A: u64 = 0xFEFE_FEFE_FEFE_FEFE;
const NO_H: u64 = 0x7F7F_7F7F_7F7F_7F7F;
const DIRS: [(u32, u64, u64); 4] = [(1, NO_A, NO_H), (8, !0, !0), (9, NO_A, NO_H), (7, NO_H, NO_A)];

/// Where `p` can play against `o`.
pub fn legal(p: u64, o: u64) -> u64 {
    let free = !(p | o);
    let mut out = 0;
    for (s, up, down) in DIRS {
        let (mut x, mut y) = (p << s & up & o, p >> s & down & o);
        for _ in 0..5 {
            x |= x << s & up & o;
            y |= y >> s & down & o;
        }
        out |= (x << s & up | y >> s & down) & free;
    }
    out
}

/// What `p` turns over with a stone on square `q`.
pub fn flips(p: u64, o: u64, q: u32) -> u64 {
    let mut out = 0;
    for (s, up, down) in DIRS {
        let (mut run, mut x) = (0, 1u64 << q << s & up);
        while x & o != 0 {
            run |= x;
            x = x << s & up;
        }
        if x & p != 0 {
            out |= run;
        }
        (run, x) = (0, 1u64 << q >> s & down);
        while x & o != 0 {
            run |= x;
            x = x >> s & down;
        }
        if x & p != 0 {
            out |= run;
        }
    }
    out
}

/// What a square is worth: the upper left quarter, the others are its mirrors.
const WORTH: [[i32; 4]; 4] = [[99, -25, 10, 5], [-25, -45, -2, -2], [10, -2, 2, 1], [5, -2, 1, 0]];

const fn mirrored(value: i32) -> u64 {
    let mut m = 0;
    let mut q = 0;
    while q < 64 {
        let (y, x) = (q / 8, q % 8);
        if WORTH[if y < 4 { y } else { 7 - y }][if x < 4 { x } else { 7 - x }] == value {
            m |= 1 << q;
        }
        q += 1;
    }
    m
}
/// The squares of each value.
const PLACES: [(i32, u64); 8] = [
    (99, mirrored(99)),
    (-25, mirrored(-25)),
    (10, mirrored(10)),
    (5, mirrored(5)),
    (-45, mirrored(-45)),
    (-2, mirrored(-2)),
    (2, mirrored(2)),
    (1, mirrored(1)),
];
/// Corners first: the search is done sooner, the result is the same.
const ORDER: [u64; 3] = [PLACES[0].1, !(PLACES[0].1 | PLACES[1].1 | PLACES[4].1), PLACES[1].1 | PLACES[4].1];

/// What the position is worth for `p`, who is to move, `depth` moves deep.
/// `a` and `b` are the usual window. `nodes` counts the work.
fn search(p: u64, o: u64, depth: i32, mut a: i32, b: i32, nodes: &mut u32) -> i32 {
    *nodes += 1;
    let moves = legal(p, o);
    if moves == 0 {
        return if legal(o, p) != 0 {
            -search(o, p, depth - 1, -b, -a, nodes)
        } else {
            9000 * (p.count_ones() as i32 - o.count_ones() as i32)
        };
    }
    if depth <= 0 {
        let mut v = 12 * (moves.count_ones() as i32 - legal(o, p).count_ones() as i32);
        for (value, m) in PLACES {
            v += value * ((p & m).count_ones() as i32 - (o & m).count_ones() as i32);
        }
        return v;
    }
    for part in ORDER {
        let mut m = moves & part;
        while m != 0 {
            let q = m.trailing_zeros();
            m &= m - 1;
            let f = flips(p, o, q);
            a = a.max(-search(o & !f, p | f | 1 << q, depth - 1, -b, -a, nodes));
            if a >= b {
                return a;
            }
        }
    }
    a
}

/// The computer's choice for `p`. Levels 1 to 3 look 1 to 3 moves ahead. With
/// few empty squares level 2 and 3 look to the end of the game. `shake` makes
/// level 1 play different games. Among equal squares the first one wins.
pub fn choose(p: u64, o: u64, level: u8, mut shake: u32) -> (u32, u32) {
    const INF: i32 = 1_000_000_000;
    let empty = (!(p | o)).count_ones();
    let depth = if empty <= [0, 6, 10][level as usize - 1] { 99 } else { level as i32 - 1 };
    let (mut best, mut at, mut nodes) = (-INF, legal(p, o).trailing_zeros(), 0);
    let mut m = legal(p, o);
    while m != 0 {
        let q = m.trailing_zeros();
        m &= m - 1;
        let f = flips(p, o, q);
        let mut v = -search(o & !f, p | f | 1 << q, depth, -INF, -best, &mut nodes);
        if level == 1 {
            shake = shake.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            v = (v + (shake >> 16) as i32 % 51 - 25).max(-INF);
        }
        if v > best {
            (best, at) = (v, q);
        }
    }
    (at, nodes)
}
