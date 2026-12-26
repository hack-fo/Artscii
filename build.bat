@echo off
rem Builds build\artscii.exe on Windows. It needs GCC for Windows and NASM, both free. In a command window:
rem    winget install BrechtSanders.WinLibs.POSIX.UCRT
rem    winget install NASM.NASM
rem Then open a new command window and start build.bat, or build.bat packed for the small one too (docs\PRESS.md). (build.sh does the same on Linux and says why.)
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\NASM;%LocalAppData%\bin\NASM"
set MISSING=
gcc --version >nul 2>nul
if errorlevel 1 set MISSING=!MISSING! GCC
nasm -v >nul 2>nul
if errorlevel 1 set MISSING=!MISSING! NASM
if defined MISSING (
    echo Not found:%MISSING%. The first lines of build.bat say how to get it.
    exit /b 1
)
if not exist build\win mkdir build\win

set BOTH=-std=gnu11 -Wall -Wextra -Isrc -ffunction-sections -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -fno-stack-protector -ffreestanding -Wa,-muse-unaligned-vector-move
set OBJS=
for %%f in (src\*.c) do (
    set "NAME=%%~nf"
    set "SPEED=-O2 -mavx2 -mfma -ffast-math"
    if "!NAME:~0,5!"=="music" set "SPEED=-Os -ffp-contract=off"
    if "!NAME:~0,4!"=="song" set "SPEED=-Os -ffp-contract=off"
    if "!NAME:~0,5!"=="world" set "SPEED=-Os -mavx2 -mfma -ffast-math"
    if "!NAME:~0,6!"=="decode" set "SPEED=-Os -mavx2 -mfma -mbmi2 -mlzcnt -mpclmul"
    for %%n in (platform_win main rt) do if "!NAME!"=="%%n" set "SPEED=-Os"
    if exist "src\!NAME!.asm" set SPEED=
    if "!NAME!"=="platform_linux" set SPEED=
    if defined SPEED (
        echo %%f
        gcc %BOTH% !SPEED! -c -o build\win\%%~nxf.o %%f
        if errorlevel 1 goto failed
        set "OBJS=!OBJS! build\win\%%~nxf.o"
    )
)
for %%f in (src\*.asm) do (
    echo %%f
    nasm -f win64 -Isrc/ -o build\win\%%~nxf.o %%f
    if errorlevel 1 goto failed
    set "OBJS=!OBJS! build\win\%%~nxf.o"
)
windres -Isrc -o build\win\artscii.rc.o src\artscii.rc
if errorlevel 1 goto failed
gcc -o build\artscii.exe %OBJS% build\win\artscii.rc.o -nostdlib -Xlinker --stack -Xlinker 1048576,262144 -Wl,-e,start,--subsystem,windows:10.0,--gc-sections,--build-id=none,--no-insert-timestamp -s -lkernel32 -luser32 -lgdi32 -lshell32 -lole32 -ld3d11 -ldwmapi -lsynchronization -lgcc
if errorlevel 1 goto failed
for %%f in (build\artscii.exe) do echo Done: %%f, %%~zf bytes
if /i not "%~1"=="packed" exit /b 0
gcc -O3 -ffp-contract=off -fno-math-errno -o build\press.exe tools\press.c
if errorlevel 1 goto failed
build\press.exe build\artscii.exe build\artscii-packed.exe -d build/win
if errorlevel 1 goto failed
exit /b 0

:failed
echo Something went wrong, see above.
exit /b 1
