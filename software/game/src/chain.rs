//! The chain of 66 WS2812B-2020-V6 as bytes for an SPI port at 3.2 MHz.
//!
//! Each bit for a light is four bits on the wire, 312.5 ns each: 1000 = 0,
//! 1100 = 1. (Data sheet: high for 220 to 380 ns or 580 to 1000 ns, low for 580
//! to 1000 ns or longer, the whole bit at least 1250 ns.)
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use crate::game::{Rgb, LIGHTS};

pub const KHZ: u32 = 3200;
/// Low before the data.
const BEFORE: usize = 2;
/// Low for more than 280 us after the data: then the lights take it.
const AFTER: usize = 125;
pub const BYTES: usize = BEFORE + LIGHTS * 24 / 2 + AFTER;

pub fn encode(l: &[Rgb; LIGHTS], out: &mut [u8]) {
    out[..BYTES].fill(0);
    let bits = l.iter().flat_map(|&[r, g, b]| [g, r, b]).flat_map(|v| (0..8).map(move |k| v << k & 0x80 != 0));
    for (k, bit) in bits.enumerate() {
        let code = if bit { 0b1100 } else { 0b1000 };
        out[BEFORE + k / 2] |= if k % 2 == 0 { code << 4 } else { code };
    }
}
