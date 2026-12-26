@echo off
rem Builds build\artscii.exe on Windows. Needs GCC for Windows and NASM. In a command window:
rem    winget install BrechtSanders.WinLibs.POSIX.UCRT
rem    winget install NASM.NASM
rem then open a new command window and start build.bat. (build.sh does the same on Linux and says why.)
rem
rem    set "TITLE=TEXT"    built-in --title         set "SIGN=TEXT"    built-in --sign
rem    set PACK=0          artscii.exe is the plain program; otherwise it is packed (docs\PRESS.md) and artscii-plain.exe lies beside it
rem    set "PRESS=-t 120"  the packer searches for two minutes
rem    set EXTRAS=1        the long show: with the flight over Torshavn and the ride down the canal; may be larger than 64 KB
setlocal enabledelayedexpansion
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\NASM;%LocalAppData%\bin\NASM"
set LIMIT=65536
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

gcc -o build\words.exe tools\words.c
if errorlevel 1 goto failed
build\words.exe > build\words.h

set LTO=-flto -flto-partition=one
set FAST=-Os -mavx2 -mfma -ffast-math
set SMALL=-fno-move-loop-invariants -fno-tree-loop-im -fno-schedule-insns2 -fira-algorithm=priority -fno-caller-saves -fno-tree-reassoc -fno-peephole2 -fno-reorder-functions
set ABI=-mabi=sysv -mno-red-zone -D_WIN64 -U__stdcall -D__stdcall=__attribute__((ms_abi)) -ffreestanding -Wa,-muse-unaligned-vector-move
set BOTH=-std=gnu11 %SMALL% -Wall -Wextra -Isrc -ffunction-sections -fno-asynchronous-unwind-tables -fno-unwind-tables -fno-ident -fno-stack-protector
set EXTRA=
if defined EXTRAS set EXTRA=-DEXTRAS
if not "%PACK%"=="0" set EXTRA=%EXTRA% -DSMALLEST
set OBJS=
for %%f in (src\*.c) do (
    set "NAME=%%~nf"
    set "SPEED=!FAST! !LTO! !EXTRA!"
    if "!NAME:~0,5!"=="music" set "SPEED=-Os -ffp-contract=off !LTO!"
    if "!NAME:~0,4!"=="song" set "SPEED=-Os -ffp-contract=off !LTO!"
    if "!NAME!"=="listen" set "SPEED=-Os -ffp-contract=off -mavx2 -mfma !LTO!"
    if not defined EXTRAS for %%n in (world scene_torshavn scene_trip) do if "!NAME!"=="%%n" set SPEED=
    if "!NAME:~0,6!"=="decode" set "SPEED=-Oz -fno-inline -mavx2 -mfma -mbmi2 -mlzcnt -mpopcnt !LTO!"
    if "!NAME!"=="decode" set "SPEED=-Oz -mavx2 -mfma -mbmi2 -mlzcnt !LTO!"
    if "!NAME!"=="platform_win" set "SPEED=-Os !LTO!"
    if "!NAME!"=="main" set "SPEED=-Os !LTO! !EXTRA! -include build/words.h"
    if "!NAME!"=="rt" set "SPEED=-Os"
    if exist "src\!NAME!.asm" set SPEED=
    if "!NAME!"=="platform_linux" set SPEED=
    if defined SPEED (
        echo %%f
        gcc !ABI! !BOTH! !SPEED! -c -o build\win\%%~nxf.o %%f
        if errorlevel 1 goto failed
        set "OBJS=!OBJS! build\win\%%~nxf.o"
    )
)
for %%f in (src\*.asm) do (
    set USE=1
    if "%%~nf"=="unpress" set USE=
    if not defined EXTRAS if "%%~nf"=="world_bin" set USE=
    if defined USE (
        echo %%f
        nasm -f win64 -DLINUX_WAY -Isrc/ -o build\win\%%~nxf.o %%f
        if errorlevel 1 goto failed
        set "OBJS=!OBJS! build\win\%%~nxf.o"
    )
)
windres -Isrc -o build\win\artscii.rc.o src\artscii.rc
if errorlevel 1 goto failed
gcc !ABI! %FAST% %LTO% -o build\artscii.exe %OBJS% build\win\artscii.rc.o -nostdlib -Xlinker --stack -Xlinker 1048576,262144 -Wl,-e,start,--subsystem,windows:10.0,--gc-sections,--build-id=none,--no-insert-timestamp -s -lkernel32 -luser32 -lgdi32 -lshell32 -lole32 -ld3d11 -ldwmapi -lsynchronization -lgcc
if errorlevel 1 goto failed
if "%PACK%"=="0" goto done
move /y build\artscii.exe build\artscii-plain.exe >nul
gcc -O3 -ffp-contract=off -fno-math-errno -o build\press.exe tools\press.c
if errorlevel 1 goto failed
build\press.exe build\artscii-plain.exe build\artscii.exe -d build/win %PRESS%
if errorlevel 1 goto failed

:done
for %%f in (build\artscii.exe) do set SIZE=%%~zf
echo build\artscii.exe: %SIZE% bytes, limit %LIMIT%
if %SIZE% GTR %LIMIT% if not "%PACK%"=="0" if not defined EXTRAS echo Too large for 64k. & exit /b 1
exit /b 0

:failed
echo Something went wrong, see above.
exit /b 1
