#!/bin/sh
# The packer writes the machine code of the unpacker itself (tools/press/Unpacker.cs). Is it the same as src/unpress.asm?
# Needs nasm. ./build.sh win first, then: test/unpress.sh [program.exe]
# Three ways, so that every line is used: as usual; without the icon; with a piece in the data that is packed already.
set -e
cd "$(dirname "$0")/.."
IN=${1:-out/artscii-plain.exe}
ASM=$PWD/src/unpress.asm
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
try() { # what, program, switches
    what=$1; exe=$2; shift 2
    dotnet out/press/press.dll "$exe" "$D/packed.exe" -n "$D" "$@"
    (cd "$D" && nasm -f bin -Ox -o nasm.exe "$ASM")                          # its pieces are looked for in the working folder first
    cmp "$D/packed.exe" "$D/nasm.exe"
    echo "$what: the same, $(wc -c < "$D/nasm.exe") bytes"
}
try "usual" "$IN" -b 24
try "without icon" "$IN" -b 24 -r
try "with a piece that is only copied" "$IN" -b 24 -f
