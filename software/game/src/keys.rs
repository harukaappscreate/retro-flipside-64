//! Eight buttons on one wire: each row of the board is a ladder of resistors,
//! and the voltage tells which of its buttons is pressed.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

/// The resistors of a row, in ohms: from 3.3 V to column A, A to B, ... G to H.
pub const LADDER: [i32; 8] = [6_800, 1_000, 1_000, 1_000, 1_000, 4_700, 4_700, 4_700];
pub const SUPPLY: i32 = 3300;

/// Millivolts while the button of column `c` is pressed.
pub const fn pressed(c: usize) -> i32 {
    let (mut below, mut k) = (0, 1);
    while k <= c {
        below += LADDER[k];
        k += 1;
    }
    SUPPLY * below / (below + LADDER[0])
}

/// Upper end of each column: half way to the next one. For H it is lower than
/// half way to 3.3 V, because the ADC measures well only up to 3.1 V.
pub const LIMITS: [i32; 8] = {
    let mut l = [2_850; 8];
    let mut c = 0;
    while c < 7 {
        l[c] = (pressed(c) + pressed(c + 1)) / 2;
        c += 1;
    }
    l
};

/// The column that belongs to a voltage, 8 = no button.
pub fn column(mv: i32) -> u8 {
    LIMITS.iter().position(|&l| mv < l).unwrap_or(8) as u8
}

const NONE: u8 = 8;
/// So many times the same, one millisecond apart, and it counts. While the
/// contact bounces (up to 10 ms), the capacitor of the wire makes an average,
/// and that looks like another column.
const SURE: u8 = 12;

/// Turns eight voltages, measured every millisecond, into presses.
pub struct Keys {
    last: [u8; 8],
    same: [u8; 8],
    state: [u8; 8],
    /// Two rows at the same time: nothing counts until all are let go.
    mixed: bool,
}

impl Keys {
    pub const fn new() -> Self {
        Keys { last: [NONE; 8], same: [0; 8], state: [NONE; 8], mixed: false }
    }

    /// A new press as a square (row * 8 + column).
    pub fn look(&mut self, mv: &[i32; 8]) -> Option<u8> {
        let mut new = None;
        for r in 0..8 {
            let c = column(mv[r]);
            if c != self.last[r] {
                (self.last[r], self.same[r]) = (c, 1);
            } else if self.same[r] < SURE {
                self.same[r] += 1;
            }
            if self.same[r] == SURE && self.state[r] != c {
                // From one button straight to another in the same row: not a new press.
                if self.state[r] == NONE {
                    new = Some((r as u8) * 8 + c);
                }
                self.state[r] = c;
            }
        }
        match self.state.iter().filter(|&&c| c != NONE).count() {
            0 => self.mixed = false,
            1 => (),
            _ => self.mixed = true,
        }
        if self.mixed { None } else { new }
    }
}

impl Default for Keys {
    fn default() -> Self {
        Self::new()
    }
}

/// What the ADC of a row sees for the buttons `down` (bit 0 = A). Used by the
/// page and by the tests.
pub fn voltage(down: u8) -> i32 {
    if down == 0 { SUPPLY } else { pressed(down.trailing_zeros() as usize) }
}
