#!/bin/sh
# Builds artscii.exe (Windows) and artscii (Linux) into out/:   ./build.sh win | linux | all | full | test
#   full: the Linux program with the .NET library inside, out/full/.   test: with test/Test.cs inside, out/test/; its first lines say how to use it.
# Needs the .NET 10 SDK; for win also lld and mingw-w64, for the others clang, libX11 and libXext. README. On Windows itself: build.bat.
#
#   TITLE="TEXT"    built-in --title        SIGN="TEXT"  built-in --sign
#   PACK=0          artscii.exe is the plain program, with the test switches; otherwise it is packed (docs/PRESS.md) and artscii-plain.exe
#                   lies beside it
#   PRESS="-t 120"  the packer searches for two minutes; it prints what it found, which is as good as searching again
#   MAP=1           also costs.txt: how many bytes every function and table takes in the packed program
#   EXTRAS=1        does not stop above 64 KB; for scenes of your own
#   OUT=dir         somewhere else than out/
set -e
cd "$(dirname "$0")"
LIMIT=65536
OUT=${OUT:-out}
MORE="-p:PublishDir=$OUT/"
[ -z "$MAP" ] || { MORE="$MORE -p:Map=true"; mkdir -p "$OUT"; }

linux() { dotnet publish -r linux-x64 $MORE; ls -l "$OUT/artscii"; }
win() {
    if [ "$PACK" = 0 ]; then dotnet publish -r win-x64 $MORE
    else
        dotnet publish -r win-x64 -p:Smallest=true $MORE
        mv "$OUT/artscii.exe" "$OUT/artscii-plain.exe"
        dotnet build -c Release -v quiet -o "$OUT/press" tools/press/press.csproj
        dotnet "$OUT/press/press.dll" "$OUT/artscii-plain.exe" "$OUT/artscii.exe" -v $PRESS
        [ -z "$MAP" ] || { dotnet "$OUT/press/press.dll" "$OUT/artscii-plain.exe" "$OUT/costs.bin" -c "$OUT/artscii.map" > "$OUT/costs.txt"; rm "$OUT/costs.bin" "$OUT/artscii.map"; }
    fi
    size=$(wc -c < "$OUT/artscii.exe")
    if [ "$size" -le $LIMIT ]; then echo "$OUT/artscii.exe: $size bytes, $((LIMIT - size)) below the limit of $LIMIT"; return; fi
    echo "$OUT/artscii.exe: $size bytes, larger than $LIMIT"
    [ "$PACK" = 0 ] || [ -n "$EXTRAS" ] || { echo "Too large for 64k."; exit 1; }
}
case ${1:-all} in
    linux) linux;;
    win)   win;;
    all)   linux; win;;
    full)  dotnet publish -r linux-x64 -p:Full=true "-p:PublishDir=$OUT/full/";;
    test)  dotnet publish -r linux-x64 -p:Test=true "-p:PublishDir=$OUT/test/";;
    *)     sed -n 2,12p build.sh; exit 1;;
esac
