@echo off
rem Builds out\artscii.exe on Windows. "build.bat full" builds out\full\artscii.exe with the real .NET library inside.
rem It needs the .NET 10 SDK and a linker. In a command window:
rem    winget install Microsoft.DotNet.SDK.10
rem and then ONE of these two:
rem  a) Visual Studio Build Tools with "Desktop development with C++" (large; the full build needs this one):
rem    winget install Microsoft.VisualStudio.2022.BuildTools --override "--passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
rem  b) lld-link from LLVM and the import libraries of GCC for Windows (smaller; only for the small build):
rem    winget install LLVM.LLVM
rem    winget install BrechtSanders.WinLibs.POSIX.UCRT
rem Then open a new command window and start build.bat.
rem
rem Before it, if wanted:
rem    set "TITLE=TEXT"    built-in --title        set "SIGN=TEXT"   built-in --sign
rem    set "SONG=NAME"     started without a song, the program plays the file of this name in its own folder
rem    set "PLAN=FILE"     built-in --plan (docs\PLAN.md). First a program with the test switches is built: it reads the plan and names a wrong line
rem    set PACK=0          artscii.exe is the plain program, with the test switches; otherwise it is packed (docs\PRESS.md)
rem                        and artscii-plain.exe lies beside it
rem    set PRESS=-t 120    the packer searches for two minutes; it prints what it found, which is as good as searching again
rem    set EXTRAS=1        does not stop above 64 KB; for scenes of your own
rem    set LINKER=lld-link takes b) although a) is there
setlocal
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\dotnet;%ProgramFiles%\LLVM\bin"

dotnet --version >nul 2>&1
if errorlevel 1 (
    echo Not found: the .NET SDK. The first lines of build.bat say how to get it.
    exit /b 1
)
if /i "%~1"=="full" (
    dotnet publish -r win-x64 -p:Full=true -p:PublishDir=out\full\
    if errorlevel 1 goto failed
    call :read_plan out\full\artscii.exe
    if errorlevel 1 goto failed
    for %%f in (out\full\artscii.exe) do echo Done: %%f, %%~zf bytes
    exit /b 0
)

rem Is Visual Studio's linker there? If not: lld-link.
set VS=
pushd "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer" 2>nul && (
    for /f "delims=" %%i in ('.\vswhere.exe -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2^>nul') do set "VS=%%i"
    popd
)
if /i "%LINKER%"=="lld-link" set VS=
if defined VS goto build
set LIBS=
for /f "delims=" %%i in ('gcc -print-file-name^=libd3d11.a 2^>nul') do if exist "%%~fi" set "LIBS=%%~dpi"
where lld-link >nul 2>&1
if errorlevel 1 set LIBS=
if not defined LIBS (
    echo Not found: a linker. The first lines of build.bat say how to get one.
    exit /b 1
)

:build
set MORE=
if not defined PLAN if not "%PACK%"=="0" goto small
call :publish
if errorlevel 1 goto failed
call :read_plan out\artscii.exe
if errorlevel 1 goto failed
if "%PACK%"=="0" goto size
:small
set MORE=-p:Smallest=true
call :publish
if errorlevel 1 goto failed
move /y out\artscii.exe out\artscii-plain.exe >nul
dotnet build -c Release -v quiet tools\press\press.csproj
if errorlevel 1 goto failed
dotnet out\press\press.dll out\artscii-plain.exe out\artscii.exe -v %PRESS%
if errorlevel 1 goto failed

:size
set LIMIT=65536
for %%f in (out\artscii.exe) do set SIZE=%%~zf
set /a LEFT=LIMIT-SIZE
if %SIZE% leq %LIMIT% (
    echo out\artscii.exe: %SIZE% bytes, %LEFT% below the limit of %LIMIT%
    exit /b 0
)
echo out\artscii.exe: %SIZE% bytes, larger than %LIMIT%
if "%PACK%"=="0" exit /b 0
if defined EXTRAS exit /b 0
echo Too large for 64k.
exit /b 1

:failed
echo Something went wrong, see above.
exit /b 1

:publish
if defined VS (
    dotnet publish -r win-x64 %MORE%
) else (
    dotnet publish -r win-x64 -p:Lld=true "-p:ImportLibs=%LIBS%." %MORE%
)
exit /b %ERRORLEVEL%

:read_plan
if not defined PLAN exit /b 0
%1 --acts > out\acts.txt
if not errorlevel 1 exit /b 0
type out\acts.txt
exit /b 1
