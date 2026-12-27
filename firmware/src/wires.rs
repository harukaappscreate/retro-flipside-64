//! What is soldered around the ESP32-S3: eight ladders of buttons, three single
//! buttons, 66 lights, the sounder. The names behind the pins are the nets of
//! the schematic (tools/check_pins.py compares them).
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::analog::adc::{Adc, AdcCalCurve, AdcConfig, AdcPin, Attenuation};
use esp_hal::dma::DmaTxBuf;
use esp_hal::gpio::{Input, InputConfig, Level, Pull};
use esp_hal::peripherals as p;
use esp_hal::rmt::{Channel, ContinuousTxTransaction, LoopMode, PulseCode, Rmt, Tx, TxChannelConfig, TxChannelCreator};
use esp_hal::spi::master::{Config, Spi, SpiDma, SpiDmaTransfer};
use esp_hal::time::Rate;
use esp_hal::Blocking;
use flipside::chain;
use flipside::game::{Rgb, LEVEL, LIGHTS, NEW, SOUND};

type Cal = AdcCalCurve<p::ADC1<'static>>;
type Tap<P> = AdcPin<P, p::ADC1<'static>, Cal>;

pub struct KeyPins {
    pub adc: p::ADC1<'static>,
    pub r1: p::GPIO4<'static>, // K1A
    pub r2: p::GPIO5<'static>, // K2A
    pub r3: p::GPIO6<'static>, // K3A
    pub r4: p::GPIO7<'static>, // K4A
    pub r5: p::GPIO8<'static>, // K5A
    pub r6: p::GPIO9<'static>, // K6A
    pub r7: p::GPIO2<'static>, // K7A
    pub r8: p::GPIO1<'static>, // K8A
    pub new: p::GPIO10<'static>,   // BTN_NEW
    pub level: p::GPIO11<'static>, // BTN_LEVEL
    pub sound: p::GPIO12<'static>, // BTN_SOUND
}

/// All buttons.
pub struct Buttons {
    adc: Adc<'static, p::ADC1<'static>, Blocking>,
    #[allow(clippy::type_complexity)]
    taps: (
        Tap<p::GPIO4<'static>>,
        Tap<p::GPIO5<'static>>,
        Tap<p::GPIO6<'static>>,
        Tap<p::GPIO7<'static>>,
        Tap<p::GPIO8<'static>>,
        Tap<p::GPIO9<'static>>,
        Tap<p::GPIO2<'static>>,
        Tap<p::GPIO1<'static>>,
    ),
    panel: [Input<'static>; 3],
}

impl Buttons {
    pub fn new(w: KeyPins) -> Self {
        let (mut c, far) = (AdcConfig::new(), Attenuation::_11dB);
        let taps = (
            c.enable_pin_with_cal(w.r1, far),
            c.enable_pin_with_cal(w.r2, far),
            c.enable_pin_with_cal(w.r3, far),
            c.enable_pin_with_cal(w.r4, far),
            c.enable_pin_with_cal(w.r5, far),
            c.enable_pin_with_cal(w.r6, far),
            c.enable_pin_with_cal(w.r7, far),
            c.enable_pin_with_cal(w.r8, far),
        );
        let up = InputConfig::default().with_pull(Pull::Up);
        Buttons { adc: Adc::new(w.adc, c), taps, panel: [Input::new(w.new, up), Input::new(w.level, up), Input::new(w.sound, up)] }
    }

    /// Millivolts on the wires of the eight rows.
    pub fn rows(&mut self) -> [i32; 8] {
        let mut mv = [flipside::keys::SUPPLY; 8];
        macro_rules! read {
            ($($k:tt)*) => { $(mv[$k] = loop {
                if let Ok(v) = self.adc.read_oneshot(&mut self.taps.$k) {
                    break v as i32;
                }
            };)* };
        }
        read!(0 1 2 3 4 5 6 7);
        mv
    }

    /// NEW, LEVEL and SOUND, as `Game::tick` wants them.
    pub fn panel(&self) -> u8 {
        self.panel.iter().zip([NEW, LEVEL, SOUND]).filter(|(i, _)| i.is_low()).map(|(_, b)| b).sum()
    }
}

/// The chain of 66 WS2812B-2020-V6. The DMA sends, the program goes on.
pub struct Lights {
    idle: Option<(SpiDma<'static, Blocking>, DmaTxBuf)>,
    busy: Option<SpiDmaTransfer<'static, Blocking, DmaTxBuf>>,
}

/// A bare board often has one such light on GPIO 48.
#[cfg(feature = "tour")]
pub type LightPin = p::GPIO48<'static>;
#[cfg(not(feature = "tour"))]
pub type LightPin = p::GPIO46<'static>; // LED_DATA

impl Lights {
    pub fn new(spi: p::SPI2<'static>, dma: p::DMA_CH0<'static>, pin: LightPin, buf: DmaTxBuf) -> Self {
        let spi = Spi::new(spi, Config::default().with_frequency(Rate::from_khz(chain::KHZ))).unwrap().with_mosi(pin).with_dma(dma);
        Lights { idle: Some((spi, buf)), busy: None }
    }

    /// Does nothing if the last picture is still on its way.
    pub fn show(&mut self, l: &[Rgb; LIGHTS]) {
        if self.busy.as_ref().is_some_and(|t| t.is_done()) {
            self.idle = self.busy.take().map(|t| t.wait());
        }
        let Some((spi, mut buf)) = self.idle.take() else { return };
        chain::encode(l, buf.as_mut_slice());
        match spi.write_buffer(chain::BYTES, buf) {
            Ok(t) => self.busy = Some(t),
            Err((_, spi, buf)) => self.idle = Some((spi, buf)),
        }
    }
}

enum Voice {
    Quiet(Channel<'static, Blocking, Tx>),
    Loud(ContinuousTxTransaction<'static>),
    Gone,
}

/// The piezo sounder between two pins that always move against each other.
/// In silence both are low, so that no voltage stays on it.
pub struct Sounder {
    voices: [Voice; 2],
    tone: u16,
}

/// 80 MHz / 80
const TICKS: u32 = 1_000_000;

impl Sounder {
    pub fn new(rmt: p::RMT<'static>, a: p::GPIO17<'static>, /* BUZ_A */ b: p::GPIO18<'static> /* BUZ_B */) -> Self {
        let rmt = Rmt::new(rmt, Rate::from_mhz(80)).unwrap();
        let c = TxChannelConfig::default().with_clk_divider(80).with_idle_output_level(Level::Low).with_idle_output(true);
        let a = rmt.channel0.configure_tx(&c).unwrap().with_pin(a);
        let b = rmt.channel1.configure_tx(&c).unwrap().with_pin(b);
        Sounder { voices: [Voice::Quiet(a), Voice::Quiet(b)], tone: 0 }
    }

    /// In hertz, 0 = silence.
    pub fn play(&mut self, tone: u16) {
        if tone == self.tone {
            return;
        }
        self.tone = tone;
        for v in &mut self.voices {
            *v = match core::mem::replace(v, Voice::Gone) {
                Voice::Loud(t) => match t.stop() {
                    Ok(c) | Err((_, c)) => Voice::Quiet(c),
                },
                same => same,
            };
        }
        if tone == 0 {
            return;
        }
        let half = (TICKS / 2 / tone as u32) as u16;
        for (v, first) in self.voices.iter_mut().zip([Level::High, Level::Low]) {
            if let Voice::Quiet(c) = core::mem::replace(v, Voice::Gone) {
                let wave = [PulseCode::new(first, half, !first, half), PulseCode::end_marker()];
                *v = match c.transmit_continuously(&wave, LoopMode::Infinite) {
                    Ok(t) => Voice::Loud(t),
                    Err((_, c)) => Voice::Quiet(c),
                };
            }
        }
    }
}
