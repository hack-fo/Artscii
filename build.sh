#!/bin/sh
# Builds artscii.exe (Windows) and artscii (Linux):   ./build.sh win | linux | all
# Needs gcc and nasm, for Windows also x86_64-w64-mingw32-gcc (Debian, Ubuntu: apt install gcc nasm gcc-mingw-w64-x86-64).
# On Windows itself: build.bat.
#
#   TITLE="TEXT"  built-in --title        SIGN="TEXT"  built-in --sign
#   SONG=NAME     started without a song, the program plays the file of this name in its own folder
#   PLAN=FILE     built-in --plan (docs/PLAN.md). Then the Linux program is built with `win`, too: it reads the plan and names a wrong line
#   PACK=0        artscii.exe is the plain program; otherwise it is packed (docs/PRESS.md) and artscii-plain.exe lies beside it
#   PRESS="-t 120"  the packer searches for two minutes; it prints what it found, which is as good as searching again
#   EXTRAS=1      the long show: with the flight over Torshavn and the ride down the canal; may be larger than 64 KB
#   NOASM=1       letters.c and decode_hot.c, the same loops in plain C, instead of letters.asm and decode_hot.asm; larger than 64 KB
#   OUT=dir       somewhere else than build/      DEFS=... EXTRA=...  more switches and files, for tests
set -e
cd "$(dirname "$0")"
WHAT=${1:-all}
OUT=${OUT:-build}
LIMIT=65536
CC_WIN=${CC_WIN:-x86_64-w64-mingw32-gcc}
CC_LINUX=${CC_LINUX:-gcc}

# What makes code easier to guess for the packer: no reordering, constants where they are used, no other tricks. Every switch was tried
# with GCC 13 and 16 and stayed if the packed program became smaller and the pictures stayed the same: docs/PRESS.md
SMALL="-fno-move-loop-invariants -fno-tree-loop-im -fno-schedule-insns2 -fira-algorithm=priority -fno-caller-saves -fno-tree-reassoc -fno-peephole2 -fno-reorder-functions"
SMALL="$SMALL -fno-tree-dominator-opts -fno-store-merging -fno-tree-loop-optimize -fno-tree-tail-merge -fno-optimize-sibling-calls -fno-strict-aliasing -fno-partial-inlining"
SMALL="$SMALL -fno-align-loops -fno-unroll-loops -malign-data=abi --param=gcse-cost-distance-ratio=0 --param=sink-frequency-threshold=100"
PICTURES="-fno-shrink-wrap -fno-tree-pre -fno-ipa-cp -fno-rerun-cse-after-loop"
OTHERS="-fno-tree-forwprop -fno-expensive-optimizations -fno-tree-ccp -fno-code-hoisting"       # the first two would change the last bit of some points

FAST="-Os $PICTURES -mavx2 -mfma -ffast-math"   # pictures: may use everything the processor has. The loops are written with vectors by hand: -O2 makes them 15 KB larger, not faster
LTO="-flto -flto-partition=one"         # .. and the scenes share what they have in common
SURE="-Os $OTHERS -ffp-contract=off"    # music: the same bits on every machine; small, for it is 50 times faster than needed
PLAIN="-Os $OTHERS"                     # window and start: must run, and say politely what is missing, on any 64-bit processor
BOTH="-std=gnu11 -Wall -Wextra -Isrc -ffunction-sections -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -fno-stack-protector"

[ -z "$EXTRAS" ] || DEFS="$DEFS -DEXTRAS"

mkdir -p "$OUT"
"$CC_LINUX" -o "$OUT/words" tools/words.c && TITLE="$TITLE" SIGN="$SIGN" SONG="$SONG" PLAN="$PLAN" "$OUT/words" > "$OUT/words.h"

compile() { # system, nasm format, then the compiler with its own switches
    sys=$1; fmt=$2; shift 2
    mkdir -p "$OUT/$sys"
    objs=$OUT/$sys/objs                 # their names, for a folder with spaces in quotes
    : > "$objs"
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
        printf '"%s"\n' "$o" >> "$objs"
        small=$SMALL
        case $f in
            *.asm) nasm -f $fmt -DLINUX_WAY -Isrc/ -o "$o" "$f"; continue;;
            src/rt.c) speed=$PLAIN;;
            src/main.c) speed="$PLAIN $LTO -include words.h";;
            src/platform_*) speed="$PLAIN $LTO";;
            src/music*|src/song*) speed="$SURE $LTO";;
            src/listen.c) speed="$SURE -mavx2 -mfma $LTO";;     # the same file, the same show, on every machine
            src/decode_hot.c) small=; speed="-O3 -mavx2 -mfma -mbmi2 -mlzcnt -mpclmul";;
            src/decode.c) speed="-Oz $OTHERS -mavx2 -mfma -mbmi2 -mlzcnt $LTO";;     # every processor with AVX2 and FMA has these
            # the hot loops are in the .asm. Not all of OTHERS: -fno-expensive-optimizations would change the last bit of some MP3 samples
            src/decode*) speed="-Oz -fno-tree-forwprop -fno-tree-ccp -fno-code-hoisting -fno-inline -mavx2 -mfma -mbmi2 -mlzcnt -mpopcnt $LTO";;
            src/letters.c) small=; speed="-O2 -mavx2 -mfma -ffp-contract=off";;       # the same picture as letters.asm, to the bit
            # with the usual switches some points of these three would change
            src/scene_mirrors.c) speed="$FAST -fpartial-inlining --param=gcse-cost-distance-ratio=10 $LTO";;
            src/scene_whirl.c) speed="$FAST -ftree-loop-optimize -fno-ivopts $LTO";;
            src/scene_trip.c) speed="$FAST -ftree-loop-optimize $LTO";;
            *) speed="$FAST $LTO";;
        esac
        "$@" $BOTH -I"$OUT" $small $speed $DEFS -c -o "$o" "$f"
    done
}

if [ $WHAT != win ] || [ -n "$PLAN" ]; then
    compile linux elf64 "$CC_LINUX"
    "$CC_LINUX" $FAST $LTO -o "$OUT/artscii" @"$objs" -Wl,--gc-sections,-z,noseparate-code -s -pthread -ldl
    [ -z "$PLAN" ] || "$OUT/artscii" --acts > "$OUT/acts.txt" || { cat "$OUT/acts.txt"; exit 1; }
    ls -l "$OUT/artscii"
fi

if [ $WHAT != linux ]; then
    # Inside, functions call each other the Linux way: ten registers less to save, 1,700 bytes less in the packed program. Only what
    # Windows calls and what is called in Windows goes its way. No red zone, for Windows does not know of one.
    ABI="-mabi=sysv -mno-red-zone -D_WIN64 -U__stdcall -D__stdcall=__attribute__((ms_abi))"
    # GCC for Windows does not align the stack for 32-byte vectors. With the last switch the assembler writes the
    # unaligned form of those instructions, which is just as fast wherever the data happens to be aligned.
    CC="$CC_WIN $ABI -ffreestanding -Wa,-muse-unaligned-vector-move"
    compile win win64 $CC
    if [ -f src/artscii.rc ]; then
        ${WINDRES:-${CC_WIN%gcc}windres} -Isrc -o "$OUT/win/artscii.rc.o" src/artscii.rc
        printf '"%s"\n' "$OUT/win/artscii.rc.o" >> "$objs"
    fi
    # --stack: every thread has 256 KB of stack from the start; the rows of the letter engine need about 20.
    $CC $FAST $LTO -o "$OUT/artscii.exe" @"$objs" -nostdlib -Xlinker --stack -Xlinker 1048576,262144 -Wl,-e,start,--subsystem,windows:6.0,--gc-sections,--build-id=none,--no-insert-timestamp -s \
        -lkernel32 -luser32 -lgdi32 -lshell32 -lole32 -ld3d11 -ldwmapi -lsynchronization -lgcc
    if [ "$PACK" != 0 ]; then
        mv "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
        "$CC_LINUX" -O3 -march=native -ffp-contract=off -fno-math-errno -o "$OUT/press" tools/press.c -lm
        "$OUT/press" "$OUT/artscii-plain.exe" "$OUT/artscii.exe" -d "$OUT/win" $PRESS
        "$CC_LINUX" -O2 -o "$OUT/unpress" test/unpress.c && "$OUT/unpress" "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
    fi
    size=$(wc -c < "$OUT/artscii.exe")
    echo "$OUT/artscii.exe: $size bytes, limit $LIMIT"
    if [ $size -gt $LIMIT ] && [ "$PACK" != 0 ] && [ -z "$EXTRAS$NOASM" ]; then echo "Too large for 64k."; exit 1; fi
fi
