#!/bin/sh
# Linux: builds out/artscii, or the Windows program out/artscii.exe:   ./build.sh linux | win | full
# Needs the .NET 10 SDK, and clang for linux/full (libX11 and libXext to run it), lld and mingw-w64 for win. README.
set -e
cd "$(dirname "$0")"
case ${1:-linux} in
    linux) dotnet publish -r linux-x64;;
    win)   dotnet publish -r win-x64;;
    full)  dotnet publish -r linux-x64 -p:Full=true -p:PublishDir=out/full/;;
    *)     sed -n 2,3p "$0"; exit 1;;
esac
