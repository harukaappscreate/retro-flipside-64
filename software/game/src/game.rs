//! One table: whose turn it is, what the 66 lights show, what the sounder plays.
//! Call `tick` every millisecond.
//!
//! All tones are between 2 and 5 kHz (only the "no" is lower): there the piezo
//! sounder of the board is loudest.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::rules::{choose, flips, legal};

pub type Rgb = [u8; 3];
/// 0 = YOU, 1 = CPU, 2 to 65 = the board from A1 to H8.
pub const LIGHTS: usize = 66;
pub const NEW: u8 = 1;
pub const LEVEL: u8 = 2;
pub const SOUND: u8 = 4;
/// The level after 3: two people.
pub const PEOPLE: u8 = 4;

/// A light cannot be black: the first player is orange, the second one a cool white.
/// A full board of them stays below the limit.
const STONE: [Rgb; 2] = [[60, 18, 0], [24, 26, 32]];
const RED: Rgb = [70, 0, 0];
const GLYPH: Rgb = [0, 34, 30];

/// All lights together, in milliamperes.
pub const LIMIT_MA: u32 = 300;
/// One colour of one light at 255 (WS2812B-2020-V6, data sheet: 12 mA).
pub const FULL_MA: u32 = 12;
/// Kept free: the data sheet says nothing about the chips in the lights while they are lit.
pub const ASIDE_MA: u32 = 40;
/// Sum of all 198 brightness values that is allowed.
pub const MOST: u32 = (LIMIT_MA - ASIDE_MA) * 255 / FULL_MA;

/// 8 x 8 pictures, the left column is the highest bit.
const PICTURES: [[u8; 8]; 5] = [
    [0x18, 0x38, 0x18, 0x18, 0x18, 0x18, 0x3C, 0x00], // 1
    [0x3C, 0x66, 0x06, 0x0C, 0x18, 0x30, 0x7E, 0x00], // 2
    [0x3C, 0x66, 0x06, 0x1C, 0x06, 0x66, 0x3C, 0x00], // 3
    [0x00, 0xEE, 0x2A, 0x2A, 0xEE, 0x88, 0xE8, 0x00], // 2P
    [0x08, 0x0C, 0x0A, 0x08, 0x38, 0x78, 0x30, 0x00], // a note
];

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stage {
    /// The first four stones come one by one.
    Deal,
    /// A person is to press a square.
    Turn,
    /// Stones change their colour, one after the other.
    Flip,
    /// The computer player.
    Think,
    /// The side to move has no square and its light blinks.
    Pass,
    /// The stones are put in order.
    Count,
    End,
}

pub struct Game {
    /// Stones: first player (YOU), second player (CPU).
    pub side: [u64; 2],
    /// Who is to move, or who just moved while stones flip.
    pub turn: usize,
    /// 1 to 3, or `PEOPLE`.
    pub level: u8,
    pub sound: bool,
    pub stage: Stage,
    /// Milliseconds in this stage, since the start, since the last press.
    t: u32,
    clock: u32,
    idle: u32,
    /// The square just played and what it turns over.
    put: u8,
    turned: u64,
    /// The last square of the computer, 64 = none.
    pub last: u8,
    answer: Option<u8>,
    /// A square that cannot be played, and how long ago.
    wrong: (u8, u32),
    /// Picture over the board, and for how long.
    show: (u8, u32),
    panel: Panel,
    tune: [(u16, u16); 8],
    note: usize,
    note_t: u16,
}

struct Panel {
    raw: u8,
    same: u8,
    down: u8,
    /// How long NEW is held; stays at the end until it is let go.
    held: u32,
}

const HOLD: u32 = 1000;
/// One stone after the other, and how long one takes.
const STEP: u32 = 60;
const FADE: u32 = 100;
const COUNT: u32 = 40;
const DIM: u32 = 180_000;

fn mix(a: Rgb, b: Rgb, k: u32) -> Rgb {
    core::array::from_fn(|i| ((a[i] as u32 * (256 - k) + b[i] as u32 * k) / 256) as u8)
}
fn scale(a: Rgb, k: u32) -> Rgb {
    mix([0; 3], a, k.min(256))
}
/// 0 to 256 and back once in `period`.
fn wave(t: u32, period: u32) -> u32 {
    let x = t % period * 512 / period;
    if x < 256 { x } else { 512 - x }
}
fn far(a: u32, b: u32) -> u32 {
    (a / 8).abs_diff(b / 8).max((a % 8).abs_diff(b % 8))
}

impl Game {
    pub const fn new() -> Self {
        Game {
            side: [0; 2],
            turn: 0,
            level: 2,
            sound: true,
            stage: Stage::Deal,
            t: 0,
            clock: 0,
            idle: 0,
            put: 64,
            turned: 0,
            last: 64,
            answer: None,
            wrong: (64, 0),
            show: (0, 0),
            panel: Panel { raw: 0, same: 0, down: 0, held: 0 },
            tune: [(0, 0); 8],
            note: 8,
            note_t: 0,
        }
    }

    fn play(&mut self, notes: &[(u16, u16)]) {
        self.tune = [(0, 0); 8];
        self.tune[..notes.len()].copy_from_slice(notes);
        (self.note, self.note_t) = (0, 0);
    }

    /// The tone of this moment in hertz, 0 = silence.
    pub fn tone(&self) -> u16 {
        if self.sound && self.note < 8 { self.tune[self.note].0 } else { 0 }
    }

    fn go(&mut self, s: Stage) {
        (self.stage, self.t) = (s, 0);
    }

    /// Back to the four stones.
    pub fn restart(&mut self) {
        self.side = [1 << 28 | 1 << 35, 1 << 27 | 1 << 36];
        (self.turn, self.last, self.answer, self.show) = (0, 64, None, (0, 0));
        self.go(Stage::Deal);
    }

    pub fn legal(&self) -> u64 {
        legal(self.side[self.turn], self.side[1 - self.turn])
    }

    /// The square of the stones, for each side.
    pub fn count(&self) -> [u32; 2] {
        self.side.map(u64::count_ones)
    }

    /// The next side is `turn`: it plays, passes, or the game is over.
    fn next(&mut self) {
        self.answer = None;
        if self.legal() != 0 {
            self.go(if self.turn == 1 && self.level != PEOPLE { Stage::Think } else { Stage::Turn });
        } else if legal(self.side[1 - self.turn], self.side[self.turn]) != 0 {
            self.go(Stage::Pass);
            self.play(&[(3136, 110), (0, 40), (2350, 110), (0, 40), (1760, 200)]);
        } else {
            self.go(Stage::Count);
        }
    }

    /// A stone for the side to move. False if it cannot be there.
    fn stone(&mut self, q: u8) -> bool {
        if q > 63 || self.legal() >> q & 1 == 0 {
            return false;
        }
        let (a, b) = (self.turn, 1 - self.turn);
        self.turned = flips(self.side[a], self.side[b], q as u32);
        self.side[a] |= self.turned | 1 << q;
        self.side[b] &= !self.turned;
        self.put = q;
        self.last = if a == 1 { q } else { 64 };
        self.go(Stage::Flip);
        self.play(&[(2638, 30)]);
        true
    }

    /// Work for the computer player: own stones, the others, level, shake.
    /// Do it with `rules::choose` and give it back with `think`.
    pub fn job(&self) -> Option<(u64, u64, u8, u32)> {
        (self.stage == Stage::Think && self.answer.is_none()).then_some((self.side[1], self.side[0], self.level, self.clock))
    }
    /// The answer to `job`. An answer that comes too late, for another position, is dropped.
    pub fn think(&mut self, for_: (u64, u64), q: u8) {
        if self.stage == Stage::Think && for_ == (self.side[1], self.side[0]) {
            self.answer = Some(q);
        }
    }
    /// Do the work right here.
    pub fn think_now(&mut self) {
        if let Some((p, o, level, shake)) = self.job() {
            self.think((p, o), choose(p, o, level, shake).0 as u8);
        }
    }

    /// One millisecond. `press` is a new press on the board, `down` the three buttons that are pressed now.
    pub fn tick(&mut self, press: Option<u8>, down: u8) {
        self.clock = self.clock.wrapping_add(1);
        if self.clock == 1 {
            self.restart();
        }
        self.t += 1;
        self.idle += 1;
        self.wrong.1 += 1;
        self.show.1 = self.show.1.saturating_sub(1);
        if self.note < 8 {
            self.note_t += 1;
            if self.note_t >= self.tune[self.note].1 {
                (self.note, self.note_t) = (self.note + 1, 0);
            }
        }
        self.buttons(down);
        if press.is_some() {
            self.idle = 0;
        }
        match self.stage {
            Stage::Deal if self.t >= 4 * 110 + FADE => self.next(),
            Stage::Deal if self.t % 110 == 1 && self.t < 440 => self.play(&[(2093 + (self.t / 110) as u16 * 524, 25)]),
            Stage::Turn => {
                if let Some(q) = press {
                    if !self.stone(q) {
                        self.wrong = (q, 0);
                        self.play(&[(440, 140)]);
                    }
                }
            }
            Stage::Think if self.t >= 600 => {
                if let Some(q) = self.answer.take() {
                    self.stone(q);
                }
            }
            Stage::Flip => {
                let n = self.turned.count_ones();
                if self.t % STEP == 0 && self.t / STEP <= n {
                    self.play(&[(2794 + 90 * (self.t / STEP) as u16, 22)]);
                }
                if self.t >= n * STEP + FADE + 60 {
                    self.turn = 1 - self.turn;
                    self.next();
                }
            }
            Stage::Pass if self.t >= 1200 => {
                self.turn = 1 - self.turn;
                self.next();
            }
            Stage::Count => {
                let [a, b] = self.count();
                if self.t > 400 && (self.t - 400) % COUNT == 0 && (self.t - 400) / COUNT <= a.max(b) {
                    self.play(&[(2349 + 36 * ((self.t - 400) / COUNT) as u16, 14)]);
                }
                if self.t >= 400 + a.max(b) * COUNT + 300 {
                    self.go(Stage::End);
                    if a > b || a < b && self.level == PEOPLE {
                        self.play(&[(2094, 120), (2638, 120), (3136, 120), (4186, 160), (0, 60), (3136, 100), (4186, 420)]);
                    } else if a < b {
                        self.play(&[(2094, 180), (1976, 180), (1864, 180), (1760, 500)]);
                    } else {
                        self.play(&[(2638, 150), (0, 40), (2638, 300)]);
                    }
                }
            }
            Stage::End if press.is_some() && self.t > 800 => self.restart(),
            _ => (),
        }
    }

    fn buttons(&mut self, down: u8) {
        let p = &mut self.panel;
        if down != p.raw {
            (p.raw, p.same) = (down, 0);
        }
        p.same = p.same.saturating_add(1);
        let new = if p.same == 15 { p.raw & !p.down } else { 0 };
        if p.same == 15 {
            p.down = p.raw;
        }
        let held = p.held;
        p.held = if p.down & NEW != 0 { p.held.saturating_add(1) } else { 0 };
        let now = p.held;
        if new != 0 {
            self.idle = 0;
        }
        if now == HOLD || self.stage == Stage::End && now == 0 && held != 0 && held < HOLD {
            self.restart();
        }
        if new & LEVEL != 0 {
            self.level = self.level % 4 + 1;
            self.show = (self.level - 1, 1000);
            self.play(&[(3520, 40), (4698, 40)]);
            // The other kind of player takes over at once.
            if self.stage == Stage::Think && self.level == PEOPLE || self.stage == Stage::Turn && self.turn == 1 && self.level != PEOPLE {
                self.next();
            }
        }
        if new & SOUND != 0 {
            self.sound = !self.sound;
            self.show = (4, 600);
            self.play(&[(3136, 50), (4186, 80)]);
        }
    }

    /// The colours of all lights, never above the limit.
    pub fn lights(&self) -> [Rgb; LIGHTS] {
        let mut out = [[0; 3]; LIGHTS];
        self.board(&mut out);
        self.players(&mut out);
        if self.idle > DIM {
            // Not off: a quarter of the light.
            for c in &mut out {
                *c = c.map(|v| v.div_ceil(4));
            }
        }
        limit(&mut out);
        out
    }

    fn players(&self, out: &mut [Rgb]) {
        let who = &mut out[self.turn];
        *who = match self.stage {
            Stage::Turn | Stage::Flip => STONE[self.turn],
            Stage::Think => scale(STONE[1], 90 + wave(self.t, 500) * 166 / 256),
            Stage::Pass if self.t % 400 < 220 => STONE[self.turn],
            _ => [0; 3],
        };
        if self.stage == Stage::End {
            let [a, b] = self.count();
            for (k, win) in [a >= b, b >= a].into_iter().enumerate() {
                out[k] = if win { STONE[k] } else { [0; 3] };
            }
        }
    }

    fn board(&self, out: &mut [Rgb]) {
        let cells = &mut out[2..];
        if self.show.1 > 0 {
            let color = if self.show.0 == 4 && !self.sound { RED } else { GLYPH };
            for (q, c) in cells.iter_mut().enumerate() {
                if PICTURES[self.show.0 as usize][q / 8] >> (7 - q % 8) & 1 != 0 {
                    *c = color;
                }
            }
            return;
        }
        if matches!(self.stage, Stage::Count | Stage::End) {
            let [a, b] = self.count();
            let n = self.t.saturating_sub(400) / COUNT;
            let blink = |win| if self.stage == Stage::End && win && self.t % 700 > 420 { 50 } else { 256 };
            for (q, c) in cells.iter_mut().enumerate() {
                let q = q as u32;
                let done = self.stage == Stage::End;
                if self.stage == Stage::Count && self.t < 400 {
                    *c = scale(self.still(q), 256u32.saturating_sub(self.t));
                } else if q < a && (done || q < n) {
                    *c = scale(STONE[0], blink(a >= b));
                } else if 63 - q < b && (done || 63 - q < n) {
                    *c = scale(STONE[1], blink(b >= a));
                }
            }
            return;
        }
        let can = if self.stage == Stage::Turn { self.legal() } else { 0 };
        for (q, c) in cells.iter_mut().enumerate() {
            let q = q as u32;
            *c = match self.stage {
                Stage::Deal => {
                    let k = [27, 28, 36, 35].iter().position(|&x| x == q);
                    k.map_or([0; 3], |k| scale(self.still(q), self.t.saturating_sub(k as u32 * 110) * 256 / FADE))
                }
                Stage::Flip => self.moving(q),
                _ if can >> q & 1 != 0 => scale(STONE[self.turn], 12 + wave(self.t, 1100) * 52 / 256),
                // The last stone of the computer glows a little up and down.
                Stage::Turn if q == self.last as u32 && self.turn == 0 => scale(STONE[1], 256 - wave(self.t, 900) * 130 / 256),
                _ => self.still(q),
            };
        }
        if (self.wrong.0 as usize) < 64 && self.wrong.1 < 480 && self.stage == Stage::Turn && self.wrong.1 % 240 < 140 {
            cells[self.wrong.0 as usize] = RED;
        }
        // NEW is held: the board goes dark, line by line. When all is dark, a new game starts.
        let held = self.panel.held;
        if (120..HOLD).contains(&held) {
            for c in cells.iter_mut().take(((held - 120) * 64 / (HOLD - 120)) as usize) {
                *c = [0; 3];
            }
        }
    }

    fn still(&self, q: u32) -> Rgb {
        (0..2).find(|&s| self.side[s] >> q & 1 != 0).map_or([0; 3], |s| STONE[s])
    }

    /// While stones flip: from the new stone outwards, through dark into the new colour.
    fn moving(&self, q: u32) -> Rgb {
        let new = STONE[self.turn];
        if q == self.put as u32 {
            return scale(new, self.t * 256 / FADE);
        }
        if self.turned >> q & 1 == 0 {
            return self.still(q);
        }
        let key = |x: u32| (far(x, self.put as u32), x);
        let place = (0..64).filter(|&x| self.turned >> x & 1 != 0 && key(x) < key(q)).count() as u32 + 1;
        let t = self.t.saturating_sub(place * STEP).min(FADE) * 256 / FADE;
        if t < 128 { scale(STONE[1 - self.turn], 256 - 2 * t) } else { scale(new, 2 * t - 256) }
    }
}

impl Default for Game {
    fn default() -> Self {
        Self::new()
    }
}

/// Milliamperes of the lights as this program counts them.
pub fn milliamperes(l: &[Rgb]) -> u32 {
    ASIDE_MA + (sum(l) * FULL_MA).div_ceil(255)
}
fn sum(l: &[Rgb]) -> u32 {
    l.iter().flatten().map(|&v| v as u32).sum()
}
/// If all lights together are too bright, all get darker by the same part.
pub fn limit(l: &mut [Rgb]) {
    let s = sum(l);
    if s > MOST {
        for v in l.iter_mut().flatten() {
            *v = (*v as u32 * MOST / s) as u8;
        }
    }
}
