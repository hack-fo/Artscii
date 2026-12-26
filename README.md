# artscii in real time: the C# version

One small program that draws glowing ASCII pictures live, on the processor alone. No graphics-card programming, no game
engine, no libraries, no web page. On Windows it is a single `artscii.exe` of 66,560 bytes that starts with a double click.
.NET does not have to be installed to run it.

**State:** this is the groundwork: engine, window, sound output, threads and test switches are there, with one test
picture (a twisted ring) and a plain test rhythm. The scenes and the music of the C version come next.

## Run

| | |
|---|---|
| Windows | Windows 10 or 11, 64 bit |
| Linux | 64 bit with X11 (`libX11`, `libXext`); made for testing, no sound |
| Processor | one with AVX2 and FMA: Intel since 2013, AMD since 2015. Without them the program says so and ends |

A new, unsigned exe can make Windows show "Windows protected your PC" when it was downloaded.

| Key | |
|---|---|
| Esc | quit |
| W or Alt+Enter | window / full screen |
| Space | stop and go on |
| Left, Right | one scene back or forward |
| F | show the rate |

| Switch | |
|---|---|
| `--window` | start in a window |
| `--rate` | show pictures per second from the start |
| `--mute` | no sound |
| `--threads N` | use N threads (otherwise: one per processor core) |
| `--gdi` | Windows: the plain old way to put pictures on the screen, in case the normal one makes trouble |
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | how fast is it here? |
| `--size WxH` | size for `--shot` and `--bench` (normally 1080x1920) |
| `--wav FILE` | the music into a file |

## Build

You need the [.NET 10 SDK](https://dotnet.microsoft.com/download) and a linker. The first build downloads Microsoft's
compiler packages (some hundred megabytes) from nuget.org; the project uses no other packages.

**On Windows:** `build.bat`. Its first lines have the commands that install what is missing:

* the SDK, and
* either Visual Studio Build Tools with "Desktop development with C++" (large),
* or LLVM (`lld-link`) plus GCC for Windows, of which only the import libraries are used (smaller).

**On Linux:** `./build.sh linux` needs `clang`. `./build.sh win` makes the Windows exe on Linux and needs `lld` and
`mingw-w64` (Debian, Ubuntu: `sudo apt install clang lld mingw-w64 libx11-6 libxext6`).

The result is in `out/`. GitHub builds and runs it on a real Windows with every push: `.github/workflows/build-csharp.yml`
keeps the programs, pictures and times as "artifacts" of the run.

## Two builds from the same source

* **Small** (what the scripts make): .NET's native compiler translates the program, but nothing of the .NET library or its
  runtime goes in. The few dozen types that the C# compiler insists on are in `src/Mini.cs`. There is no garbage
  collector: the compiler refuses to build a program that creates an object.
* **Full** (`build.bat full`, `./build.sh full`): the same source with the real .NET library. Much larger, no faster, but
  free of tricks. It proves that `Mini.cs` does nothing odd: both draw the same picture, byte for byte.

The small build relies on inner workings of the compiler (tested with 10.0.16) that Microsoft may change. If a newer SDK
refuses it, the full build still works.

## Size

No packer. All sizes in bytes, one test picture included.

| Build | Linux | Windows |
|---|---:|---:|
| Small | 54,800 | 66,560 |
| Full | 859,264 | about 750,000 (*) |

(*) linked on Linux for a test, with stand-ins for a few start-up parts of Microsoft's C library, so not quite what
`build.bat full` will give.

What the small `artscii.exe` consists of: 44,032 program code, 19,456 constants (3,984 of them the outlines of the
letters), 1,024 variables, 1,536 version information, 512 addresses for loading, 1,024 headers. The letters are drawn from
their outlines at the start, in the size the screen needs. Windows itself brings d3d11, dwmapi, gdi32, kernel32, ole32 and
user32.

Which switch brings what (full build, Linux, added one after the other; the picture stayed the same each time):

| Switch | Size | Saves |
|---|---:|---:|
| `PublishAot`, `IlcInstructionSet=x86-64-v3` | 1,160,592 | |
| `InvariantGlobalization` (no languages and calendars) | 1,045,456 | 115,136 |
| `StackTraceSupport=false` (no names in crash reports) | 947,040 | 98,416 |
| `DirectPInvoke` (system functions linked, not looked up) | 892,112 | 54,928 |
| `OptimizationPreference=Size` | 888,032 | 4,080 |
| `UseSystemResourceKeys` (no error texts) | 879,840 | 8,192 |
| `--reflectiondata:none` (follows `IlcDisableReflection`, which is gone) | 859,344 | 20,496 |
| `DebuggerSupport=false`, `EventSourceSupport=false`, `IlcFoldIdenticalMethodBodies` | 859,360 | 0 |
| **No .NET library at all** (`src/Mini.cs`) | 61,600 | 797,760 |
| System calls without a word to the garbage collector, which is not there | 56,664 | 4,936 |
| `OptimizationPreference=Size` once more | 54,800 | 1,864 |

`IlcDehydrate=false` makes the file larger (928,808), so it stays on.

## Speed

Milliseconds for one picture of 1080 x 1920, all 8,640 letters and the ray-marched ring behind them, on a rented
Xeon with 2.3 GHz that was busy with other work at the same time. The least of several runs is the number that means
something.

| | least | average | pictures a second |
|---|---:|---:|---:|
| Small, 1 thread | 9.5 | 10.0 to 10.4 | about 97 |
| Full, 1 thread | 9.5 | 10.0 | about 100 |
| Small, 4 threads | 3.3 | 5.0 | about 200 |
| Small, 4 threads, Windows exe under wine | 3.4 | 4.7 | about 215 |

Of the 10 ms on one thread the ring takes 8.4, choosing the letters 0.4 and setting them 1.3. `Size`, `Speed` and
no preference at all are equally fast: the loops that matter are written with vector instructions.

**No pauses.** `--bench` of the full build counts them: 537 pictures, 0 bytes of objects made, 0 garbage collections. In the
small build there is nothing that could collect.

## Threads

`src/Pool.cs` hands the work out itself. `Parallel.For` of .NET was measured against it (`-p:Full=true -p:Parallel=true`),
4 threads, 96 pieces per call:

| | own pool | `Parallel.For` |
|---|---:|---:|
| Empty pieces, the mere handing out | 1.5 µs | 2.2 to 3.1 µs |
| Real pieces, 0.84 ms of work: best case (0.21 would be perfect) | 0.22 ms | 0.31 ms |
| Objects made per picture | 0 bytes | about 6,000 bytes |
| Size of the full build | 859,264 | 1,038,304 |

On a busy machine a whole picture takes about as long with either. The own pool wins because it makes no garbage, is small
and works without the .NET library.

## How it works

1. A scene computes light: 3 x 4 samples for every letter, eight numbers at a time (`Vec.cs`, `Scenes.cs`).
2. The engine picks the letter whose shape fits the light best, and spreads a glow (`Engine.cs`).
3. It sets the letters with 16-bit whole numbers, eight dots at a time, straight into the picture.
4. The picture goes to the screen (`Windows.cs`: a swap chain that Windows shows without tearing; Direct3D only carries the
   finished picture). The sound card is the clock, so picture and music cannot drift apart.

## Moving a scene over from the C version

* `Vec.cs` has the names of `vec.h`: `mad`, `sel`, `vsin`, `noise`, `v3`... Most lines stay as they are. A plain number is
  allowed next to `*`; everywhere else write `F(1)`.
* A scene is an entry in `scene_list` with pointers to `init`, `frame` and `rows`, as in `demo.h`.
* No `new`, no arrays, no strings but `"..."u8`, no exceptions, no static fields with computed start values. Big tables:
  `static ReadOnlySpan<byte> name => [...]`; memory: `mem()`; short-lived memory: `stackalloc`, which is not free inside a loop.
* The compiler stops inlining when a function gets too large (512 local variables). Then `F()` and `mad()` turn into real
  calls and everything becomes slow. Split large `rows` functions, and look for it: `objdump -d out/artscii | grep call`.

## What is proven, what is not

Proven here: both builds on Linux; the Windows exe under wine, in a window and full screen, with all keys, both ways to the
screen; the same picture, byte for byte, from the small and the full build on both; the same sound file; other sizes
(1920 x 1080, 3840 x 2160, 1366 x 768, 1280 x 720); `build.sh`.

Not proven yet: a real Windows with a real screen (wine is not Windows), so also not that it holds 60 pictures a second
there; the sound output, as the test machine has no sound card; the GitHub run; `build.bat` with real compilers (only its
steps were tested, with a stand-in for `dotnet`).

## Licence

MIT, see `LICENSE`. The letters are the outlines of DejaVu Sans Mono Bold, whose licence is in `docs/LICENSE-DejaVu.txt`.
