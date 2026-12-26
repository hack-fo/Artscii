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
setlocal
cd /d "%~dp0"
set "PATH=%PATH%;%ProgramFiles%\dotnet;%ProgramFiles%\LLVM\bin"

dotnet --version >nul 2>nul
if errorlevel 1 (
    echo Not found: the .NET SDK. The first lines of build.bat say how to get it.
    exit /b 1
)
if /i "%~1"=="full" (
    dotnet publish -r win-x64 -p:Full=true -p:PublishDir=out\full\
    if errorlevel 1 goto failed
    for %%f in (out\full\artscii.exe) do echo Done: %%f, %%~zf bytes
    exit /b 0
)

rem Is Visual Studio's linker there? If not: lld-link.
set VS=
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if exist "%VSWHERE%" for /f "delims=" %%i in ('""%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath"') do set "VS=%%i"
if defined VS (
    dotnet publish -r win-x64
    goto done
)
set LIBS=
for /f "delims=" %%i in ('gcc -print-file-name^=libd3d11.a 2^>nul') do set "LIBS=%%~dpi"
where lld-link >nul 2>nul
if errorlevel 1 set LIBS=
if not defined LIBS (
    echo Not found: a linker. The first lines of build.bat say how to get one.
    exit /b 1
)
dotnet publish -r win-x64 -p:Lld=true "-p:ImportLibs=%LIBS%."

:done
if errorlevel 1 goto failed
for %%f in (out\artscii.exe) do echo Done: %%f, %%~zf bytes
exit /b 0

:failed
echo Something went wrong, see above.
exit /b 1
