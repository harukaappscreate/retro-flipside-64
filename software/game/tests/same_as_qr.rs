//! The board and the QR code on its back play the same game.
use flipside::rules::{choose, flips, legal};

fn read(s: &str) -> (u64, u64) {
    let side = |c| s.bytes().enumerate().filter(|&(_, b)| b == c).fold(0u64, |m, (q, _)| m | 1 << q);
    (side(b'1'), side(b'2'))
}

#[test]
fn same_square_on_levels_2_and_3() {
    let (mut n, mut ends, mut most) = ([0; 4], 0, 0);
    for l in include_str!("qr_game.txt").lines() {
        let w: Vec<&str> = l.split(' ').collect();
        let (you, cpu) = read(w[1]);
        let level = w[0].parse().unwrap();
        let (q, nodes) = choose(cpu, you, level, 0);
        assert_eq!(q, w[2].parse().unwrap(), "level {level} {}", w[1]);
        ends += ((!(you | cpu)).count_ones() <= [0, 0, 6, 10][level as usize]) as u32;
        most = most.max(nodes);
        n[level as usize] += 1;
    }
    println!("level 2: {}, level 3: {}, of these to the end of the game: {ends}. Most positions looked at: {most}", n[2], n[3]);
    assert_eq!(n, [0, 0, 1000, 1000]);
}

/// Counts of all games of the first plies, known from many other programs.
#[test]
fn known_numbers_of_games() {
    fn count(p: u64, o: u64, depth: u32) -> u64 {
        let mut m = legal(p, o);
        if depth == 0 {
            return 1;
        }
        if m == 0 {
            return if legal(o, p) == 0 { 1 } else { count(o, p, depth - 1) };
        }
        let mut n = 0;
        while m != 0 {
            let q = m.trailing_zeros();
            m &= m - 1;
            let f = flips(p, o, q);
            n += count(o & !f, p | f | 1 << q, depth - 1);
        }
        n
    }
    let (p, o) = (1 << 28 | 1 << 35, 1 << 27 | 1 << 36);
    let want = [4, 12, 56, 244, 1396, 8200, 55092, 390216, 3005288];
    for (k, w) in want.into_iter().enumerate() {
        assert_eq!(count(p, o, k as u32 + 1), w);
    }
}
