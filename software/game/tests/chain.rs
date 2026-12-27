//! Reads the bytes for the lights as the lights do: by the length of the pulses.
use flipside::chain::{encode, BYTES, KHZ};
use flipside::game::LIGHTS;

#[test]
fn the_lights_understand_it() {
    let mut l = [[0u8; 3]; LIGHTS];
    for (k, v) in l.iter_mut().flatten().enumerate() {
        *v = (k * 37 + 11) as u8;
    }
    let mut wire = [0xFF; BYTES];
    encode(&l, &mut wire);
    let ns = 1_000_000.0 / KHZ as f64;
    let mut runs: Vec<(bool, f64)> = vec![];
    for b in wire.iter().flat_map(|b| (0..8).rev().map(move |k| b >> k & 1 != 0)) {
        match runs.last_mut() {
            Some((v, t)) if *v == b => *t += ns,
            _ => runs.push((b, ns)),
        }
    }
    assert!(!runs[0].0);
    let mut bits = vec![];
    for p in runs[1..].chunks_exact(2) {
        let ((up, high), (_, low)) = (p[0], p[1]);
        assert!(up && high + low >= 1250.0 && low >= 580.0);
        bits.push(match high {
            h if (220.0..=380.0).contains(&h) => 0u8,
            h if (580.0..=1000.0).contains(&h) => 1,
            h => panic!("{h} ns"),
        });
    }
    assert!(runs.last().unwrap().1 > 280_000.0, "the pause at the end");
    let got: Vec<u8> = bits.chunks_exact(8).map(|b| b.iter().fold(0, |a, b| a << 1 | b)).collect();
    let want: Vec<u8> = l.iter().flat_map(|&[r, g, b]| [g, r, b]).collect();
    assert_eq!(got, want);
}
