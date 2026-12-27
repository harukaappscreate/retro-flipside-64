//! RETRO FLIPSIDE 64: the firmware.
//!
//! Core 0 reads the buttons every millisecond, plays the game, and sends the
//! lights 62 times a second. Core 1 is the computer player and thinks.
//! The game itself is in ../software/game, the same as on the page.
//!
//! Without the board, for example on a bare ESP32-S3, the same program runs and
//! shows itself as text, on the USB port and on GPIO 43 and 44 (115200 baud). Keys there, always: a1 to h8 = that
//! square, n = NEW (held), l = LEVEL, s = SOUND, v = picture.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]
#![no_main]

mod serial;
mod wires;

use core::cell::RefCell;
use core::fmt::Write as _;
use core::mem::MaybeUninit;
use critical_section::Mutex;
use esp_hal::clock::CpuClock;
use esp_hal::dma_tx_buffer;
use esp_hal::main;
use esp_hal::system::{CpuControl, Stack};
use esp_hal::time::Instant;
use flipside::game::{milliamperes, Stage, LEVEL, NEW, PEOPLE, SOUND};
use flipside::keys::{LIMITS, SUPPLY};
use flipside::rules::choose;
use flipside::{chain, Game, Keys};
use serial::Serial;

esp_bootloader_esp_idf::esp_app_desc!();

type Job = (u64, u64, u8, u32);
/// From core 0 to core 1, and back with the square, the positions looked at and the microseconds.
static ASK: Mutex<RefCell<Option<Job>>> = Mutex::new(RefCell::new(None));
static ANSWER: Mutex<RefCell<Option<(Job, u8, u32, u32)>>> = Mutex::new(RefCell::new(None));

static mut GAME: Game = Game::new();
static mut CORE1_STACK: MaybeUninit<Stack<16384>> = MaybeUninit::uninit();

fn now() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

/// Core 1.
fn player() -> ! {
    loop {
        let Some(job) = critical_section::with(|cs| ASK.borrow(cs).borrow_mut().take()) else {
            let t = now();
            while now() - t < 200 {}
            continue;
        };
        let t = now();
        let (q, nodes) = choose(job.0, job.1, job.2, job.3);
        let us = (now() - t) as u32;
        critical_section::with(|cs| *ANSWER.borrow(cs).borrow_mut() = Some((job, q as u8, nodes, us)));
    }
}

#[main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    let _ = write!(out, "\nRETRO FLIPSIDE 64 {}\n", env!("CARGO_PKG_VERSION"));

    let mut cpu = CpuControl::new(p.CPU_CTRL);
    // SAFETY: used once, and a stack needs no first value.
    let stack = unsafe { (*core::ptr::addr_of_mut!(CORE1_STACK)).assume_init_mut() };
    let _core1 = cpu.start_app_core(stack, move || player()).unwrap();

    // QEMU has none of these parts.
    let real = !cfg!(feature = "qemu");
    #[cfg(feature = "tour")]
    let pin = p.GPIO48;
    #[cfg(not(feature = "tour"))]
    let pin = p.GPIO46;
    let mut lights = real.then(|| wires::Lights::new(p.SPI2, p.DMA_CH0, pin, dma_tx_buffer!(chain::BYTES).unwrap()));
    // On a bare board other parts may be on these pins.
    let mut sounder = (real && !cfg!(feature = "tour")).then(|| wires::Sounder::new(p.RMT, p.GPIO17, p.GPIO18));
    let mut buttons = real.then(|| wires::Buttons::new(wires::KeyPins {
        adc: p.ADC1,
        r1: p.GPIO4,
        r2: p.GPIO5,
        r3: p.GPIO6,
        r4: p.GPIO7,
        r5: p.GPIO8,
        r6: p.GPIO9,
        r7: p.GPIO2,
        r8: p.GPIO1,
        new: p.GPIO10,
        level: p.GPIO11,
        sound: p.GPIO12,
    }));
    // On the board the ladders pull all rows up. Pins with nothing on them would be only noise.
    let t = now();
    while now() - t < 20_000 {}
    let first = buttons.as_mut().map_or([0; 8], |b| b.rows());
    let here = !cfg!(feature = "tour") && first.iter().filter(|&&v| v > LIMITS[7]).count() >= 6;
    let _ = writeln!(out, "rows {first:?} mV{}", if here { "" } else { " - not on the board: only text, keys a1 to h8, n l s v" });

    // SAFETY: only core 0 uses it, and only here.
    let g = unsafe { &mut *core::ptr::addr_of_mut!(GAME) };
    let mut keys = Keys::new();
    if cfg!(feature = "tour") {
        g.level = 3;
    }
    let mut hand = Hand { column: None, panel: 0, left: 0 };
    let (mut next, mut ms) = (now(), 0u32);
    let (mut view, mut shown) = (!here, (g.side, Stage::Deal));
    let mut r = Report::new();
    loop {
        let begin = now();
        let (mv, mut down) = match &mut buttons {
            Some(b) if here => (b.rows(), b.panel()),
            // Without the board only for the time it takes.
            Some(b) => (b.rows().map(|_| SUPPLY), 0),
            None => ([SUPPLY; 8], 0),
        };
        let mut press = keys.look(&mv);
        if let Some(k) = out.key() {
            view ^= k == b'v';
            press = press.or(hand.key(k));
        }
        down |= hand.panel();
        #[cfg(feature = "tour")]
        if ms % 64 == 0 && press.is_none() {
            press = tour(g);
        }
        g.tick(press, down);
        if let Some(job) = g.job() {
            let done = critical_section::with(|cs| ANSWER.borrow(cs).borrow_mut().take());
            match done {
                Some((j, q, nodes, us)) if j.0 == job.0 && j.1 == job.1 => {
                    g.think((j.0, j.1), q);
                    r.thought(nodes, us);
                }
                _ if r.asked != Some((job.0, job.1)) => {
                    r.asked = Some((job.0, job.1));
                    critical_section::with(|cs| *ASK.borrow(cs).borrow_mut() = Some(job));
                }
                _ => (),
            }
        } else {
            r.asked = None;
        }
        if let Some(s) = &mut sounder {
            s.play(g.tone());
        }
        if ms % 16 == 0 {
            if let Some(l) = &mut lights {
                l.show(&g.lights());
            }
        }
        if view && (g.side, g.stage) != shown && matches!(g.stage, Stage::Turn | Stage::Pass | Stage::End) {
            shown = (g.side, g.stage);
            picture(&mut out, g);
        }
        out.send();
        r.step((now() - begin) as u32);
        ms = ms.wrapping_add(1);
        if ms % 5000 == 0 {
            r.tell(&mut out, g);
        }
        next += 1000;
        if now() > next + 20_000 {
            next = now(); // text on the port can take longer
        }
        while now() < next {}
    }
}

/// Keys from the computer.
struct Hand {
    column: Option<u8>,
    panel: u8,
    left: u16,
}
impl Hand {
    fn key(&mut self, k: u8) -> Option<u8> {
        let c = self.column.take();
        match k {
            b'a'..=b'h' => self.column = Some(k - b'a'),
            b'1'..=b'8' => return c.map(|c| (k - b'1') * 8 + c),
            b'n' => (self.panel, self.left) = (NEW, 1100),
            b'l' => (self.panel, self.left) = (LEVEL, 60),
            b's' => (self.panel, self.left) = (SOUND, 60),
            _ => (),
        }
        None
    }
    fn panel(&mut self) -> u8 {
        self.left = self.left.saturating_sub(1);
        if self.left > 0 { self.panel } else { 0 }
    }
}

/// The computer plays for YOU as well.
#[cfg(feature = "tour")]
fn tour(g: &Game) -> Option<u8> {
    match g.stage {
        Stage::Turn => Some(choose(g.side[0], g.side[1], 1, now() as u32).0 as u8),
        Stage::End => Some(0),
        _ => None,
    }
}

struct Report {
    asked: Option<(u64, u64)>,
    steps: u32,
    busy: u32,
    longest: u32,
    late: u32,
    thoughts: u32,
    most: (u32, u32),
}
impl Report {
    fn new() -> Self {
        Report { asked: None, steps: 0, busy: 0, longest: 0, late: 0, thoughts: 0, most: (0, 0) }
    }
    fn step(&mut self, us: u32) {
        self.steps += 1;
        self.busy += us;
        self.longest = self.longest.max(us);
        self.late += (us > 1000) as u32;
    }
    fn thought(&mut self, nodes: u32, us: u32) {
        self.thoughts += 1;
        if us > self.most.0 {
            self.most = (us, nodes);
        }
    }
    fn tell(&mut self, out: &mut Serial, g: &Game) {
        let _ = writeln!(
            out,
            "a step takes {} us, at most {}, {} of {} were late. Lights {} mA. {} answers of the computer, the slowest after {} ms ({} positions)",
            self.busy / self.steps.max(1),
            self.longest,
            self.late,
            self.steps,
            milliamperes(&g.lights()),
            self.thoughts,
            self.most.0 / 1000,
            self.most.1
        );
        (self.steps, self.busy, self.longest, self.late) = (0, 0, 0, 0);
    }
}

/// The board as text: O = YOU, # = CPU, . = can be played.
fn picture(out: &mut Serial, g: &Game) {
    let can = if g.stage == Stage::Turn { g.legal() } else { 0 };
    let mut s = [b' '; 9 * 19];
    for (r, line) in s.chunks_exact_mut(19).enumerate() {
        line[18] = b'\n';
        line[0] = if r == 0 { b' ' } else { b'0' + r as u8 };
        for c in 0..8 {
            line[2 + 2 * c] = if r == 0 {
                b'a' + c as u8
            } else {
                let q = (r - 1) * 8 + c;
                [b'O', b'#', b'.', b'-'][[g.side[0], g.side[1], can, !0].iter().position(|m| m >> q & 1 != 0).unwrap_or(3)]
            };
        }
    }
    let [a, b] = g.count();
    let level = ["1", "2", "3", "two people"][g.level as usize - 1];
    let what = match g.stage {
        Stage::Pass => "no square, pass",
        Stage::End if a > b => "the end, YOU win",
        Stage::End if a < b => "the end, CPU wins",
        Stage::End => "the end, a draw",
        _ if g.turn == 1 && g.level == PEOPLE => "the second player's turn",
        _ => "your turn",
    };
    let _ = write!(out, "\n{}YOU {a}, CPU {b}, level {level}: {what}\n", core::str::from_utf8(&s).unwrap_or(""));
}

#[panic_handler]
fn panic(info: &core::panic::PanicInfo) -> ! {
    // SAFETY: nothing else runs any more on this core.
    let p = unsafe { esp_hal::peripherals::Peripherals::steal() };
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    loop {
        let _ = writeln!(out, "\n*** PANIC: {info}");
        let t = now();
        while now() - t < 2_000_000 {
            out.send();
        }
    }
}
