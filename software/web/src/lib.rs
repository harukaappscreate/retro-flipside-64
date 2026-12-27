//! The board in a browser. Pressed squares become voltages, as the resistors
//! of the real board would make them; the game reads them like the firmware.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use flipside::game::{milliamperes, Rgb, LIGHTS};
use flipside::keys::{column, voltage};
use flipside::{Game, Keys};

/// Milliseconds in one call, at most.
const MOST: usize = 100;

static mut GAME: Game = Game::new();
static mut KEYS: Keys = Keys::new();
static mut OUT: [Rgb; LIGHTS] = [[0; 3]; LIGHTS];
static mut TONES: [u16; MOST] = [0; MOST];
static mut MV: [i32; 8] = [0; 8];

macro_rules! the {
    // SAFETY: a page has one thread, and no function here calls another one of them.
    ($x:ident) => { unsafe { &mut *core::ptr::addr_of_mut!($x) } };
}

/// USB-C is plugged in.
#[no_mangle]
pub extern "C" fn power(level: u8, sound: u8) {
    *the!(GAME) = Game::new();
    *the!(KEYS) = Keys::new();
    the!(GAME).level = level.clamp(1, 4);
    the!(GAME).sound = sound != 0;
}

/// `ms` milliseconds with these squares (A1 is bit 0 of `lo`) and buttons pressed.
#[no_mangle]
pub extern "C" fn run(ms: u32, lo: u32, hi: u32, panel: u8) {
    let down = lo as u64 | (hi as u64) << 32;
    let mv = the!(MV);
    for (r, v) in mv.iter_mut().enumerate() {
        *v = voltage((down >> (r * 8)) as u8);
    }
    let g = the!(GAME);
    *the!(TONES) = [0; MOST];
    for t in the!(TONES).iter_mut().take(ms as usize) {
        let press = the!(KEYS).look(mv);
        g.tick(press, panel);
        g.think_now();
        *t = g.tone();
    }
    *the!(OUT) = g.lights();
}

#[no_mangle]
pub extern "C" fn lights() -> *const u8 {
    the!(OUT).as_ptr() as *const u8
}
/// One tone in hertz for every millisecond of the last `run`.
#[no_mangle]
pub extern "C" fn tones() -> *const u16 {
    the!(TONES).as_ptr()
}
/// What the ADC of a row sees, and the column that belongs to it (8 = none).
#[no_mangle]
pub extern "C" fn millivolts(row: usize) -> i32 {
    the!(MV)[row & 7]
}
#[no_mangle]
pub extern "C" fn letter(row: usize) -> u8 {
    column(the!(MV)[row & 7])
}
#[no_mangle]
pub extern "C" fn current() -> u32 {
    milliamperes(the!(OUT))
}
/// Stones of YOU, stones of CPU, whose turn, stage, level, sound: one byte each.
#[no_mangle]
pub extern "C" fn state(what: u32) -> u32 {
    let g = the!(GAME);
    match what {
        0 => g.count()[0],
        1 => g.count()[1],
        2 => g.turn as u32,
        3 => g.stage as u32,
        4 => g.level as u32,
        _ => g.sound as u32,
    }
}
/// Squares that can be played now: low half, high half.
#[no_mangle]
pub extern "C" fn legal(high: u32) -> u32 {
    let g = the!(GAME);
    let m = if g.stage == flipside::game::Stage::Turn { g.legal() } else { 0 };
    (m >> (32 * high)) as u32
}
/// The colour of a stone square: 0 empty, 1 YOU, 2 CPU.
#[no_mangle]
pub extern "C" fn stone(q: u32) -> u32 {
    let g = the!(GAME);
    (g.side[0] >> q & 1 | (g.side[1] >> q & 1) << 1) as u32
}

#[cfg(target_arch = "wasm32")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
