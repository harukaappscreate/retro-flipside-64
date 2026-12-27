//! The reversi game of the board. It knows nothing about the ESP32-S3 or the
//! browser: millivolts of the buttons go in, colours of 66 lights and one tone
//! come out. The firmware and the page run this same code.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

pub mod chain;
pub mod game;
pub mod keys;
pub mod rules;

pub use game::Game;
pub use keys::Keys;
