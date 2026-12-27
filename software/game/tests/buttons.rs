//! The ladder with parts that are not perfect, bouncing contacts, a slow wire.
use flipside::keys::{column, pressed, voltage, Keys, LADDER, LIMITS, SUPPLY};

struct Dice(u32);
impl Dice {
    /// -1.0 to 1.0
    fn roll(&mut self) -> f64 {
        self.0 = self.0.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (self.0 >> 8) as f64 / 8_388_608.0 - 1.0
    }
}

#[test]
fn the_columns_are_far_apart() {
    let mv: Vec<i32> = (0..8).map(pressed).collect();
    println!("pressed {mv:?} mV, limits {LIMITS:?} mV");
    assert_eq!(mv, [0, 423, 750, 1010, 1222, 1852, 2189, 2398]);
    assert!(mv.windows(2).all(|w| w[1] - w[0] > 200));
    assert_eq!(column(voltage(0)), 8);
}

/// 1 % resistors, a contact with up to 100 ohms (the limit in the data sheet), and 60 mV of error in the ADC.
#[test]
fn parts_with_errors() {
    let mut d = Dice(1);
    let mut worst = f64::MAX;
    for _ in 0..200_000 {
        for c in 0..8 {
            let r: Vec<f64> = LADDER.iter().map(|&r| r as f64 * (1.0 + 0.01 * d.roll())).collect();
            let below = r[1..=c].iter().sum::<f64>() + 50.0 + 50.0 * d.roll();
            let v = SUPPLY as f64 * below / (below + r[0]);
            let low = if c == 0 { f64::MIN } else { LIMITS[c - 1] as f64 };
            worst = worst.min(v - low).min(LIMITS[c] as f64 - v);
        }
    }
    println!("nearest to a limit: {worst:.0} mV");
    assert!(worst > 60.0);
}

/// 0.1 uF on the wire, contacts that bounce for 10 ms, a sample every millisecond at any moment.
#[test]
fn every_press_counts_once_and_right() {
    let mut d = Dice(7);
    for round in 0..4_000 {
        let q = round % 64;
        let (row, col) = (q / 8, q % 8);
        let mut k = Keys::new();
        let (mut v, mut got) = (SUPPLY as f64, vec![]);
        let shift = (d.roll() + 1.0) * 50.0;
        let below = LADDER[1..=col].iter().sum::<i32>() as f64 + 20.0;
        for t in 0..12_000 {
            // steps of 10 us: open, bounce, closed, bounce, open
            let ms = t as f64 / 100.0;
            let bounce = d.roll() > 0.0;
            let shut = match ms { m if m < 5.0 => false, m if m < 15.0 => bounce, m if m < 80.0 => true, m if m < 90.0 => bounce, _ => false };
            let top = LADDER[0] as f64;
            let (goal, r) = if shut { (SUPPLY as f64 * below / (below + top), below * top / (below + top)) } else { (SUPPLY as f64, top) };
            v += (goal - v) * (1.0 - (-1e-5 / (r.max(20.0) * 1e-7)).exp());
            if t % 100 == shift as i32 {
                let mut mv = [SUPPLY; 8];
                mv[row] = (v + 30.0 * d.roll()) as i32;
                got.extend(k.look(&mv));
            }
        }
        assert_eq!(got.first(), Some(&(q as u8)), "round {round}: {got:?}");
        assert!(got.iter().all(|&g| g == q as u8) && got.len() <= 2, "round {round}: {got:?}");
    }
}

#[test]
fn two_rows_at_once_do_nothing() {
    let mut k = Keys::new();
    let mut hold = |down: &[(usize, u8)], n: usize| {
        let mut mv = [voltage(0); 8];
        for &(r, bits) in down {
            mv[r] = voltage(bits);
        }
        (0..n).filter_map(|_| k.look(&mv)).collect::<Vec<_>>()
    };
    assert_eq!(hold(&[(2, 1 << 3)], 20), [19]);
    assert_eq!(hold(&[(2, 1 << 3), (5, 1)], 20), []);
    assert_eq!(hold(&[(5, 1)], 20), []);
    assert_eq!(hold(&[], 20), []);
    assert_eq!(hold(&[(5, 1)], 20), [40]);
    assert_eq!(hold(&[], 20), []);
    // two in one row: only the left one is seen
    assert_eq!(hold(&[(0, 0b0110_0000)], 20), [5]);
    assert_eq!(hold(&[], 20), []);
    assert_eq!(hold(&[(0, 0b10), (7, 0b10)], 20), []);
}
