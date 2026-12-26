#!/bin/sh
# Builds artscii.exe (Windows) and artscii (Linux):   ./build.sh win | linux | all
# Needs nasm and x86_64-w64-mingw32-gcc (packages nasm and gcc-mingw-w64-x86-64) for Windows, nasm and gcc for Linux.
# On Windows itself: build.bat.
#   NOASM=1   letters.c and decode_hot.c, the same loops in plain C, instead of letters.asm and decode_hot.asm
#   OUT=dir   somewhere else than build/      DEFS=... EXTRA=...  more switches and files, for tests
#   EXTRAS=1  the long show: with the flight over Torshavn and the ride down the canal
#   PACK=1    also artscii-packed.exe, the same program packed by our own packer (docs/PRESS.md)
#             PRESS="-t 120" lets it search for two minutes; it prints what it found, which is as good as searching again
set -e
cd "$(dirname "$0")"
WHAT=${1:-all}
OUT=${OUT:-build}
CC_WIN=${CC_WIN:-x86_64-w64-mingw32-gcc}
CC_LINUX=${CC_LINUX:-gcc}

FAST="-Os -mavx2 -mfma -ffast-math"     # pictures: may use everything the processor has. The loops are written with vectors by hand: -O2 makes them 15 KB larger, not faster
LTO="-flto -flto-partition=one"         # .. and the scenes share what they have in common
SURE="-Os -ffp-contract=off"            # music: the same bits on every machine; small, for it is 50 times faster than needed
PLAIN="-Os"                             # window and start: must run, and say politely what is missing, on any 64-bit processor
BOTH="-std=gnu11 -Wall -Wextra -Isrc -ffunction-sections -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -fno-stack-protector"

[ -z "$EXTRAS" ] || DEFS="$DEFS -DEXTRAS"

compile() { # system, nasm format, then the compiler with its own switches
    sys=$1; fmt=$2; shift 2
    mkdir -p "$OUT/$sys"
    objs=
    for f in src/*.c src/*.asm $EXTRA; do
        case $f in
            src/world*|src/scene_torshavn.c|src/scene_trip.c) [ -n "$EXTRAS" ] || continue;;
        esac
        case $f in
            src/platform_$sys.c) ;;
            src/platform_*|'src/*'*) continue;;
            *.asm) if [ -n "$NOASM" ] && [ -f "${f%.asm}.c" ]; then continue; fi;;
            *.c)   if [ -z "$NOASM" ] && [ -f "${f%.c}.asm" ]; then continue; fi;;
        esac
        o=$OUT/$sys/$(basename "$f").o
        objs="$objs $o"
        case $f in
            *.asm) nasm -f $fmt -Isrc/ -o "$o" "$f"; continue;;
            src/platform_*|src/main.c|src/rt.c) speed=$PLAIN;;
            src/music*|src/song*) speed=$SURE;;
            src/decode_hot.c) speed="-O3 -mavx2 -mfma -mbmi2 -mlzcnt -mpclmul";;
            src/decode.c) speed="-Oz -mavx2 -mfma -mbmi2 -mlzcnt";;     # every processor with AVX2 and FMA has these
            src/decode*) speed="-Oz -fno-inline -mavx2 -mfma -mbmi2 -mlzcnt -mpopcnt";;     # the hot loops are in the .asm
            src/letters.c) speed="-O2 -mavx2 -mfma -ffp-contract=off";;       # the same picture as letters.asm, to the bit
            *) speed="$FAST $LTO";;
        esac
        "$@" $BOTH $speed $DEFS -c -o "$o" "$f"
    done
}

if [ $WHAT != win ]; then
    compile linux elf64 "$CC_LINUX"
    "$CC_LINUX" $FAST $LTO -o "$OUT/artscii" $objs -Wl,--gc-sections,-z,noseparate-code -s -pthread -ldl
    ls -l "$OUT/artscii"
fi

if [ $WHAT != linux ]; then
    # GCC for Windows does not align the stack for 32-byte vectors. With the last switch the assembler writes the
    # unaligned form of those instructions, which is just as fast wherever the data happens to be aligned.
    # --stack: every thread has 256 KB of stack from the start; the rows of the letter engine need about 20.
    compile win win64 "$CC_WIN" -ffreestanding -Wa,-muse-unaligned-vector-move
    if [ -f src/artscii.rc ]; then
        ${WINDRES:-${CC_WIN%gcc}windres} -Isrc -o "$OUT/win/artscii.rc.o" src/artscii.rc
        objs="$objs $OUT/win/artscii.rc.o"
    fi
    "$CC_WIN" $FAST $LTO -ffreestanding -Wa,-muse-unaligned-vector-move -o "$OUT/artscii.exe" $objs -nostdlib -Xlinker --stack -Xlinker 1048576,262144 -Wl,-e,start,--subsystem,windows:10.0,--gc-sections,--build-id=none,--no-insert-timestamp -s \
        -lkernel32 -luser32 -lgdi32 -lshell32 -lole32 -ld3d11 -ldwmapi -lsynchronization -lgcc
    ls -l "$OUT/artscii.exe"
    if [ -n "$PACK" ]; then
        "$CC_LINUX" -O3 -march=native -ffp-contract=off -fno-math-errno -o "$OUT/press" tools/press.c -lm
        "$OUT/press" "$OUT/artscii.exe" "$OUT/artscii-packed.exe" -d "$OUT/win" $PRESS
        "$CC_LINUX" -O2 -o "$OUT/unpress" test/unpress.c && "$OUT/unpress" "$OUT/artscii-packed.exe" "$OUT/artscii.exe"
    fi
fi
