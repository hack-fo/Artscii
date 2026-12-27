#!/bin/sh
# Builds artscii.exe (Windows) and artscii (Linux) into out/:   ./build.sh win | linux | all | full | test
#   full: the Linux program with the .NET library inside, out/full/.   test: with test/Test.cs inside, out/test/; its first lines say how to use it.
# Needs the .NET 10 SDK; for win also lld and mingw-w64, for the others, and for win with PLAN, clang, libX11 and libXext. README. On Windows itself: build.bat.
#
#   TITLE="TEXT"    built-in --title        SIGN="TEXT"  built-in --sign
#   SONG=NAME       started without a song, the program plays the file of this name in its own folder
#   PLAN=FILE       built-in --plan (docs/PLAN.md). A Linux program is built with `win`, too: it reads the plan and names a wrong line
#   PACK=0          artscii.exe is the plain program, with the test switches; otherwise it is packed (docs/PRESS.md) and artscii-plain.exe
#                   lies beside it
#   PRESS="-t 120"  the packer searches for two minutes; it prints what it found, which is as good as searching again
#   MAP=1           also costs.txt: how many bytes every function and table takes in the packed program
#   EXTRAS=1        does not stop above 64 KB; for scenes of your own
#   OUT=dir         somewhere else than out/; only the packer stays in out/press
set -e
cd "$(dirname "$0")"
LIMIT=65536
OUT=${OUT:-out}
[ -z "$MAP" ] || mkdir -p "$OUT"

publish() { dotnet publish "$@" "-p:PublishDir=$OUT/" ${MAP:+-p:Map=true}; }
read_plan() { # a wrong line: say which one, and stop
    [ -z "$PLAN" ] || text=$("$1" --acts) || { echo "$text"; exit 1; }
}
linux() {
    publish -r linux-x64
    read_plan "$OUT/artscii"
    ls -l "$OUT/artscii"
}
win() {
    if [ "$PACK" = 0 ]; then publish -r win-x64
    else
        publish -r win-x64 -p:Smallest=true
        mv "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
        dotnet build -c Release -v quiet tools/press/press.csproj
        dotnet out/press/press.dll "$OUT/artscii-plain.exe" "$OUT/artscii.exe" -v $PRESS
        [ -z "$MAP" ] || { dotnet out/press/press.dll "$OUT/artscii-plain.exe" "$OUT/costs.bin" -c "$OUT/artscii.map" > "$OUT/costs.txt"; rm "$OUT/costs.bin" "$OUT/artscii.map"; }
    fi
    size=$(wc -c < "$OUT/artscii.exe")
    if [ "$size" -le $LIMIT ]; then echo "$OUT/artscii.exe: $size bytes, $((LIMIT - size)) below the limit of $LIMIT"; return; fi
    echo "$OUT/artscii.exe: $size bytes, larger than $LIMIT"
    [ "$PACK" = 0 ] || [ -n "$EXTRAS" ] || { echo "Too large for 64k."; exit 1; }
}
case ${1:-all} in
    linux) linux;;
    win)   [ -z "$PLAN" ] || linux; win;;
    all)   linux; win;;
    full)  dotnet publish -r linux-x64 -p:Full=true "-p:PublishDir=$OUT/full/"; read_plan "$OUT/full/artscii";;
    test)  dotnet publish -r linux-x64 -p:Test=true "-p:PublishDir=$OUT/test/"; read_plan "$OUT/test/artscii";;
    *)     sed -n 2,14p build.sh; exit 1;;
esac
