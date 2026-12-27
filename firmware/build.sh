#!/bin/bash
# Builds the firmware: ./build.sh  ->  dist/retro-flipside-64.bin
#
# Needs Rust with the `esp` toolchain (espup install, then
# `source ~/export-esp.sh`) and espflash. More in README.md.
#
# Copyright (c) 2026 haruka_apps. MIT License.
set -e
cd "$(dirname "$0")"
ROOT=$(cd .. && pwd)
SYSROOT=$(rustc +esp --print sysroot)
command -v xtensa-esp32s3-elf-gcc > /dev/null || export PATH="$SYSROOT/xtensa-esp-elf/bin:$PATH"
echo "== tests"
(cd ../software && cargo test --release -p flipside)
echo "== firmware"
# Folder names of this computer do not go into the program.
REMAP="--remap-path-prefix=$ROOT=retro-flipside-64 --remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=cargo --remap-path-prefix=$SYSROOT=rust"
image() { # OUT FEATURES...
    out=$1; shift
    RUSTFLAGS="-C link-arg=-nostartfiles $REMAP" cargo +esp build --release --locked --target xtensa-esp32s3-none-elf -Zbuild-std=core "$@"
    espflash save-image --chip esp32s3 --flash-size 16mb --flash-mode dio --flash-freq 40mhz --merge --skip-padding \
        --bootloader bootloader/bootloader.bin target/xtensa-esp32s3-none-elf/release/retro-flipside-64 "$out"
}
mkdir -p dist
image dist/retro-flipside-64.bin
[ -z "$QEMU" ] || image "$QEMU" --features qemu
if [ "$1" = test ]; then
    # For a bare ESP32-S3 that already has a boot program (write it to 0x10000):
    # only text on the USB port, and the computer plays both sides.
    RUSTFLAGS="-C link-arg=-nostartfiles $REMAP" cargo +esp build --release --locked --target xtensa-esp32s3-none-elf -Zbuild-std=core --features tour
    espflash save-image --chip esp32s3 --flash-size 16mb --flash-mode dio --flash-freq 40mhz \
        target/xtensa-esp32s3-none-elf/release/retro-flipside-64 dist/test_on_bare_esp32s3_app.bin
fi
(cd dist && sha256sum *.bin > SHA256SUMS.txt)
