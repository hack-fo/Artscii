#!/bin/sh
# Builds artscii.exe (Windows) and artscii (Linux):   ./build.sh win | linux | all
# Needs gcc and nasm, for Windows also x86_64-w64-mingw32-gcc (Debian, Ubuntu: apt install gcc nasm gcc-mingw-w64-x86-64).
# On Windows itself: build.bat.
#
#   TITLE="TEXT"  built-in --title        SIGN="TEXT"  built-in --sign
#   PACK=0        artscii.exe is the plain program; otherwise it is packed (docs/PRESS.md) and artscii-plain.exe lies beside it
#   PRESS="-t 120"  the packer searches for two minutes; it prints what it found, which is as good as searching again
#   EXTRAS=1      the long show: with the flight over Torshavn and the ride down the canal; may be larger than 64 KB
#   NOASM=1       letters.c and decode_hot.c, the same loops in plain C, instead of letters.asm and decode_hot.asm
#   OUT=dir       somewhere else than build/      DEFS=... EXTRA=...  more switches and files, for tests
set -e
cd "$(dirname "$0")"
WHAT=${1:-all}
OUT=${OUT:-build}
LIMIT=65536
CC_WIN=${CC_WIN:-x86_64-w64-mingw32-gcc}
CC_LINUX=${CC_LINUX:-gcc}

FAST="-Os -mavx2 -mfma -ffast-math"     # pictures: may use everything the processor has. The loops are written with vectors by hand: -O2 makes them 15 KB larger, not faster
LTO="-flto -flto-partition=one"         # .. and the scenes share what they have in common
SURE="-Os -ffp-contract=off"            # music: the same bits on every machine; small, for it is 50 times faster than needed
PLAIN="-Os"                             # window and start: must run, and say politely what is missing, on any 64-bit processor
# What makes code easier to guess for the packer: no reordering, constants where they are used, no other tricks. 4,700 bytes less in the packed program
SMALL="-fno-move-loop-invariants -fno-tree-loop-im -fno-schedule-insns2 -fira-algorithm=priority -fno-caller-saves -fno-tree-reassoc -fno-peephole2 -fno-reorder-functions"
BOTH="-std=gnu11 $SMALL -Wall -Wextra -Isrc -ffunction-sections -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -fno-stack-protector"

[ -z "$EXTRAS" ] || DEFS="$DEFS -DEXTRAS"

mkdir -p "$OUT"
"$CC_LINUX" -o "$OUT/words" tools/words.c && TITLE="$TITLE" SIGN="$SIGN" "$OUT/words" > "$OUT/words.h"

compile() { # system, nasm format, then the compiler with its own switches
    sys=$1; fmt=$2; shift 2
    mkdir -p "$OUT/$sys"
    objs=
    for f in src/*.c src/*.asm $EXTRA; do
        case $f in
            src/world*|src/scene_torshavn.c|src/scene_trip.c) [ -n "$EXTRAS" ] || continue;;
            src/unpress.asm) continue;;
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
            *.asm) nasm -f $fmt -DLINUX_WAY -Isrc/ -o "$o" "$f"; continue;;
            src/rt.c) speed=$PLAIN;;
            src/main.c) speed="$PLAIN $LTO -include $OUT/words.h";;
            src/platform_*) speed="$PLAIN $LTO";;
            src/music*|src/song*) speed="$SURE $LTO";;
            src/listen.c) speed="$SURE -mavx2 -mfma $LTO";;     # the same file, the same show, on every machine
            src/decode_hot.c) speed="-O3 -mavx2 -mfma -mbmi2 -mlzcnt -mpclmul";;
            src/decode.c) speed="-Oz -mavx2 -mfma -mbmi2 -mlzcnt $LTO";;     # every processor with AVX2 and FMA has these
            src/decode*) speed="-Oz -fno-inline -mavx2 -mfma -mbmi2 -mlzcnt -mpopcnt $LTO";;     # the hot loops are in the .asm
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
    # Inside, functions call each other the Linux way: ten registers less to save, 1,700 bytes less in the packed program. Only what
    # Windows calls and what is called in Windows goes its way. No red zone, for Windows does not know of one.
    ABI="-mabi=sysv -mno-red-zone -D_WIN64 -U__stdcall -D__stdcall=__attribute__((ms_abi))"
    # GCC for Windows does not align the stack for 32-byte vectors. With the last switch the assembler writes the
    # unaligned form of those instructions, which is just as fast wherever the data happens to be aligned.
    CC="$CC_WIN $ABI -ffreestanding -Wa,-muse-unaligned-vector-move"
    [ "$PACK" = 0 ] || DEFS="$DEFS -DSMALLEST"      # the packed program has no --shot, --bench, --wav, --listen: 1,600 bytes
    compile win win64 $CC
    if [ -f src/artscii.rc ]; then
        ${WINDRES:-${CC_WIN%gcc}windres} -Isrc -o "$OUT/win/artscii.rc.o" src/artscii.rc
        objs="$objs $OUT/win/artscii.rc.o"
    fi
    # --stack: every thread has 256 KB of stack from the start; the rows of the letter engine need about 20.
    $CC $FAST $LTO -o "$OUT/artscii.exe" $objs -nostdlib -Xlinker --stack -Xlinker 1048576,262144 -Wl,-e,start,--subsystem,windows:10.0,--gc-sections,--build-id=none,--no-insert-timestamp -s \
        -lkernel32 -luser32 -lgdi32 -lshell32 -lole32 -ld3d11 -ldwmapi -lsynchronization -lgcc
    if [ "$PACK" != 0 ]; then
        mv "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
        "$CC_LINUX" -O3 -march=native -ffp-contract=off -fno-math-errno -o "$OUT/press" tools/press.c -lm
        "$OUT/press" "$OUT/artscii-plain.exe" "$OUT/artscii.exe" -d "$OUT/win" $PRESS
        "$CC_LINUX" -O2 -o "$OUT/unpress" test/unpress.c && "$OUT/unpress" "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
    fi
    size=$(wc -c < "$OUT/artscii.exe")
    echo "$OUT/artscii.exe: $size bytes, $((LIMIT - size)) below the limit of $LIMIT"
    if [ $size -gt $LIMIT ] && [ "$PACK" != 0 ] && [ -z "$EXTRAS" ]; then echo "Too large for 64k."; exit 1; fi
fi
