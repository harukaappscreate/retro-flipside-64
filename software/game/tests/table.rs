//! Whole games through the same way as on the board: button, voltage, ADC, square, lights.
use flipside::game::{limit, milliamperes, Stage, LEVEL, LIGHTS, LIMIT_MA, NEW, PEOPLE, SOUND};
use flipside::keys::voltage;
use flipside::{Game, Keys};

struct Table {
    g: Game,
    k: Keys,
    ms: u32,
    most: u32,
}
impl Table {
    fn new() -> Self {
        let mut t = Table { g: Game::new(), k: Keys::new(), ms: 0, most: 0 };
        t.run(700, None, 0);
        t
    }
    fn run(&mut self, ms: u32, square: Option<u32>, panel: u8) {
        for _ in 0..ms {
            let mut mv = [voltage(0); 8];
            if let Some(q) = square {
                mv[q as usize / 8] = voltage(1 << (q % 8));
            }
            let p = self.k.look(&mv);
            self.g.tick(p, panel);
            self.g.think_now();
            self.ms += 1;
            if self.ms % 16 == 0 {
                self.most = self.most.max(milliamperes(&self.g.lights()));
            }
        }
    }
    fn press(&mut self, q: u32) {
        self.run(80, Some(q), 0);
        self.run(40, None, 0);
    }
    fn button(&mut self, b: u8, ms: u32) {
        self.run(ms, None, b);
        self.run(40, None, 0);
    }
}

#[test]
fn whole_games_on_every_level() {
    let mut seed = 5u32;
    let (mut ends, mut passes) = ([0; 3], 0);
    let mut most = 0;
    for level in [1, 2, 3, PEOPLE] {
        for _ in 0..25 {
            let mut t = Table::new();
            while t.g.level != level {
                t.button(LEVEL, 60);
            }
            let mut before = Stage::Deal;
            while t.g.stage != Stage::End {
                if t.g.stage == Stage::Turn {
                    let m = t.g.legal();
                    seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                    let k = (seed >> 16) % m.count_ones();
                    let q = (0..64).filter(|q| m >> q & 1 != 0).nth(k as usize).unwrap();
                    let n = t.g.count();
                    t.press(q);
                    assert_ne!(n, t.g.count(), "the stone is there");
                } else {
                    t.run(1, None, 0);
                }
                passes += (t.g.stage == Stage::Pass && before != Stage::Pass) as u32;
                before = t.g.stage;
                assert!(t.ms < 400_000, "a game that does not end");
            }
            let [a, b] = t.g.count();
            ends[(a > b) as usize + 2 * (a == b) as usize] += 1;
            t.run(2000, None, 0);
            most = most.max(t.most);
            t.press(30);
            t.run(700, None, 0);
            assert_eq!(t.g.count(), [2, 2], "a press after the end starts again");
        }
    }
    println!("100 games: CPU won {}, YOU won {}, drawn {}. {passes} passes. Lights at most {most} mA", ends[0], ends[1], ends[2]);
    assert!(passes > 0 && most <= LIMIT_MA);
}

#[test]
fn never_above_the_limit() {
    // everything white and full
    let mut l = [[255; 3]; LIGHTS];
    assert!(milliamperes(&l) > 2_300);
    limit(&mut l);
    println!("66 lights on full white: {} mA after the limit, value {:?}", milliamperes(&l), l[0]);
    assert!(milliamperes(&l) <= LIMIT_MA);
    // full boards of stones, as the game shows them
    for you in [!0, 0, 0xAAAA_AAAA_AAAA_AAAA, 1] {
        let mut t = Table::new();
        t.g.side = [you, !you];
        t.g.stage = Stage::Turn;
        let l = t.g.lights();
        assert!(l[2..].iter().all(|c| *c != [0; 3]));
        println!("full board: {} mA", milliamperes(&l));
        assert!(milliamperes(&l) <= LIMIT_MA);
    }
}

#[test]
fn buttons() {
    let mut t = Table::new();
    t.press(19); // D3
    t.run(1500, None, 0);
    assert!(t.g.count().iter().sum::<u32>() == 6, "you and the computer have played");
    let n = t.g.count();
    t.press(0);
    assert_eq!(t.g.count(), n, "A1 cannot be played");
    assert!(t.g.lights()[2] == [70, 0, 0], "and blinks red");
    t.button(NEW, 500);
    assert_eq!(t.g.count(), n, "NEW is too short");
    t.button(NEW, 1100);
    assert_eq!(t.g.count(), [2, 2]);
    assert!(t.g.sound);
    t.button(SOUND, 60);
    t.run(20, Some(0), 0);
    assert!(!t.g.sound && t.g.tone() == 0);
    // two people: the second one also gets blinking squares
    while t.g.level != PEOPLE {
        t.button(LEVEL, 60);
    }
    t.run(1500, None, 0);
    t.press(19);
    t.run(800, None, 0);
    assert_eq!((t.g.stage, t.g.turn), (Stage::Turn, 1));
    // back to the computer: it moves by itself
    t.button(LEVEL, 60);
    t.run(1500, None, 0);
    assert_eq!((t.g.stage, t.g.turn, t.g.level), (Stage::Turn, 0, 1));
}

#[test]
fn darker_after_three_minutes() {
    let mut t = Table::new();
    let bright = milliamperes(&t.g.lights());
    t.run(181_000, None, 0);
    let dark = milliamperes(&t.g.lights());
    println!("four stones: {bright} mA, after three minutes {dark} mA");
    assert!(dark < bright);
    t.run(30, Some(0), 0);
    assert!(t.g.lights()[2 + 27][0] > 20);
}
