# artscii, real time: C#

`artscii.exe`: 62,976 bytes, limit 65,536 ([docs/64K.md](docs/64K.md)). Own track and seven scenes inside; plays FLAC, MP3, WAV. No text in the picture unless you ask for it. Machine code by NativeAOT, no .NET library inside.

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit, or Linux with X11 (sound: ALSA) |
| Processor | x86-64 with AVX2 and FMA |
| Installed at run time | nothing else, no .NET |

## Build on Linux

Debian, Ubuntu; builds both programs. First the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0), then:

```bash
sudo apt install git clang lld mingw-w64 libx11-6 libxext6
```
```bash
git clone -b realtime-csharp https://github.com/hack-fo/artscii.git
```
```bash
cd artscii && ./build.sh all
```

| Command | Result |
|---|---|
| `./build.sh win` | `out/artscii.exe`; the same program not packed: `out/artscii-plain.exe` |
| `./build.sh linux` | `out/artscii` |
| `./build.sh all` | both |
| `./build.sh full` | `out/full/artscii`: Linux, the .NET library inside |
| `./build.sh test` | `out/test/artscii`: Linux, with [`test/Test.cs`](test/Test.cs) |

The first build downloads Microsoft's compiler packages from nuget.org.

## Build on Windows

```bat
winget install Git.Git
winget install Microsoft.DotNet.SDK.10
winget install LLVM.LLVM
winget install BrechtSanders.WinLibs.POSIX.UCRT
```

In a new command window:

```bat
git clone -b realtime-csharp https://github.com/hack-fo/artscii.git
cd artscii
build.bat
```

Result: `out\artscii.exe`, `out\artscii-plain.exe`. If Visual Studio's C++ tools are installed, `build.bat` takes their linker, and the last two of the four installs are not needed. `build.bat full` works only with Visual Studio's C++ tools.

Windows Defender lets the packed `artscii.exe` through (Dec 2026); other virus scanners: not tested. `artscii-plain.exe` is the same program, not packed.

## Build switches

Linux: `TITLE="JÓL" SIGN="hack.fo" ./build.sh all`. Windows: `set "TITLE=JÓL"`, `set "SIGN=hack.fo"`, then `build.bat`. The other switches the same way.

| Switch | |
|---|---|
| `TITLE=TEXT` | built-in `--title`. Default: none |
| `SIGN=TEXT` | built-in `--sign`. Default: none |
| `PACK=0` | not packed; has the test switches |
| `PRESS="-t 120"` | searches two minutes for better packing |
| `EXTRAS=1` | does not stop above 65,536 bytes; for scenes of your own |
| `MAP=1` | also `out/costs.txt`: packed bytes of every function; `build.sh` only |
| `OUT=dir` | other output folder; `build.sh` only |
| `LINKER=lld-link` | not Visual Studio's linker, although it is there; `build.bat` only |

## Run

Own track:

```bash
out/artscii
```

Own song, FLAC, MP3 or WAV:

```bash
out/artscii song.flac
```

Windows: `artscii.exe`, `artscii.exe song.flac`, or drop a song on the window. The show starts eight bars before the first strong drop; songs without a clear beat start at second 0 ([docs/LISTEN.md](docs/LISTEN.md)).

| Switch | |
|---|---|
| `--title TEXT` | large text in the first three bars; `\|` ends a line; up to 80 letters |
| `--sign TEXT` | small text in the lower right corner; up to 240 letters |
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--mute` | no sound |
| `--threads N` | default: all cores |
| `--gdi` | Windows: picture to the screen without Direct3D |

Letters for both texts: A–Z a–z 0–9, all ASCII signs, Á Ð Í Ó Ú Ý Æ Ø á ð í ó ú ý æ ø. The title shows small letters as large ones. Others are left out. Long texts become smaller and break into lines. `--title ""` and `--sign ""` switch a built-in text off.

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W | window / full screen; Windows also Alt+Enter |
| Space | pause |
| Left, Right | other scene |

Test switches, in the Linux program and in `artscii.exe` built with `PACK=0`:

| Switch | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture, scene by scene |
| `--wav FILE.wav` | the music into a file |
| `--listen SONG` | what the program finds in a song, JSON |
| `--size WxH` | for `--shot` and `--bench`; W and H 64 to 8192; default 1080x1920 |

## Songs

| | |
|---|---|
| FLAC | up to 24 bits |
| MP3 | MPEG 1, 2, 2.5 Layer III, fixed or variable bit rate |
| WAV | 8 to 32 bits, 32-bit float |
| Rate | 8,000 to 400,000 Hz |
| Channels | the first two |
| Length | more than 1 second, up to 100 minutes at 44,100 Hz (2^28 samples a channel) |
| Not | 32-bit FLAC, M4A, AAC, OGG, free-format MP3 |

## Show

`src/Show.cs`, 88 bars of 1.38 s, 2:01, then from the start again:

| Bars | Scene |
|---|---|
| 0–3 | title, only with `--title`; otherwise the cube starts here |
| 0–16 | cube |
| 16–20, 40–44 | knot |
| 20–24, 44–48 | tunnel |
| 24–32, 48–56 | whirlpool and flower |
| 32–40, 64–72 | tower |
| 56–64 | mirrors over water |
| 72–88 | cube, second half |

## How it works

| Step | |
|---|---|
| Music | 88 bars of notes as text; every sound is computed. [docs/MUSIC.md](docs/MUSIC.md) |
| Scene | light, distance and material for 3 x 5 points per letter. 1080x1920: 90 x 96 letters, 129,600 points |
| Letter | the letter whose shape fits the 15 points best; 8 cells at once |
| Glow | the light of every cell spreads over its neighbours |
| Flashes | a flash: within 1/15 s, a quarter of 28 fields more gain a tenth of full light (linear) than lose as much; the fourth in one second is held back |
| Picture | pixels go to the graphics card as one finished image; no shaders |
| C# without its library | `src/Mini.cs`: names of the built-in types and what the compiler calls by name. No garbage collector, no exceptions, no reflection |
| Packer | [docs/PRESS.md](docs/PRESS.md) |

## Size

`artscii.exe`, 26 December 2026. Used: 62,843 bytes; files are multiples of 512. Not packed: 196,096.

| Part, packed | Bytes |
|---|---:|
| hears songs: `Listen.cs`, `Song.cs` | 9,200 |
| scenes | 12,400 |
| FLAC, MP3, WAV: `Decode.cs`, `Flac.cs`, `Mp3.cs` | 7,800 |
| 3D stage: `Stage.cs`, `Vec.cs` | 7,000 |
| letters and glow: `Engine.cs` | 6,300 |
| window, sound, threads, start: `Windows.cs`, `Main.cs`, `Pool.cs`, `Show.cs`, `Mini.cs` | 5,900 |
| own track: `Music.cs`, `Tone.cs` | 4,300 |
| texts: `Text.cs`, without `SceneTitle.cs` | 400 |
| letter shapes: `Glyphs.cs` | 2,800 |
| other tables | 4,300 |
| names of 65 Windows functions | 600 |
| unpacker, header, icon | 2,000 |

## Speed

Processor time for one picture on **one core** of a Xeon 2.3 GHz, Linux, own track, 26 December 2026, milliseconds. Every half second of the show, best of 6 runs; smallest result of 5 rounds, because other programs were running. "Worst": the slowest of these moments. 60 pictures a second allow 16.7 ms. Measured with `out/test/artscii --test speed`.

| Scene | 1080x1920 | 1920x1080 | 2560x1440 | 3840x2160 |
|---|---:|---:|---:|---:|
| cube | 3.4 | 3.2 | 3.8 | 6.4 |
| knot | 4.2 | 3.9 | 4.3 | 7.3 |
| tunnel | 3.8 | 3.8 | 4.1 | 7.3 |
| whirlpool | 5.1 | 5.5 | 5.9 | 9.2 |
| tower | 5.8 | 5.3 | 5.9 | 9.2 |
| mirrors | 5.9 | 5.6 | 6.8 | 9.2 |
| **average** | **4.5** | **4.3** | **4.9** | **7.8** |
| **worst** | **7.1** | **7.0** | **7.4** | **10.7** |

| Song of 121 s, 48,000 Hz | FLAC, 16 bits | MP3, 192 kbit/s | WAV |
|---|---:|---:|---:|
| decode, processor time, ms, best of 20 | 63 | 145 | 57 |

Hearing it before it plays: 0.4 s on 4 threads ([docs/LISTEN.md](docs/LISTEN.md)).

## Tested

| | |
|---|---|
| Linux, X11 (Xvfb), 150 s: start, keys, end; FLAC, MP3, WAV | yes; memory 24 MB at 65 s, 28 MB at 145 s |
| `artscii.exe` with Wine 9: start, keys, window size, minimise, end, FLAC, MP3, WAV, a file it cannot play | yes; memory 283 MB at 74 s, 288 MB at 144 s |
| `artscii-plain.exe` with Wine 9: full screen, FLAC, end | yes |
| Song dropped on the window, with Wine | yes |
| Same picture Linux/Windows (Wine), 7 moments of the own track, one of a song; packed and not packed | yes, every pixel |
| Same music Linux/Windows (Wine), and as the assembler + C version | yes, every sample |
| Pictures of the assembler + C version, own track, 64 moments at 1080x1920, 34 at 1920x1080 | 99.6 to 100 % of the letters the same, mean 99.9 % |
| Flashes in one second, own track and 3 whole songs, 1080x1920 and 1920x1080, linear light of every pixel (`--test light`), 60 pictures a second | at most 3 |
| The same at 30 and 144 pictures a second, own track and 121 s of a song, 1080x1920 | at most 3 |
| Decoders: 72 FLAC and 22 WAV files against the assembler + C version; 121 MP3 files against ffmpeg | same bits; at most -101 dB apart |
| 22,502 broken FLAC, MP3 and WAV files | no crash, no access outside the memory of the file |
| `./build.sh full`: .NET library inside | same picture, 1 moment |
| `build.bat`, steps and messages, in Wine with stand-ins for `dotnet`, `gcc`, `lld-link` | yes |
| Windows Defender on Windows Server 2025: the packed and the plain program | nothing found |
| Windows Server 2025: `build.bat` with Microsoft's linker and with `lld-link`, pictures and music like Linux, window, full screen, own song, end; every push, [`build-csharp.yml`](.github/workflows/build-csharp.yml) | yes |
| Real graphics card, real sound card | **no** |

## Files

| File | |
|---|---|
| `src/Main.cs` | start, switches, clock |
| `src/Show.cs` | the plan: which scene, from which bar, how many bars |
| `src/Scene*.cs` | the scenes |
| `src/Stage.cs` | 3D shapes, light, shadow, mirror floor, camera |
| `src/Engine.cs`, `src/Glyphs.cs` | light to letters, glow, flashes; letter shapes |
| `src/Text.cs` | title and signature |
| `src/Vec.cs` | eight numbers at a time |
| `src/Pool.cs` | threads |
| `src/Music.cs`, `src/Tone.cs` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/Decode.cs`, `src/Flac.cs`, `src/Mp3.cs`, `src/Mp3Tables.cs` | FLAC, MP3, WAV |
| `src/Listen.cs` | beat, bars, parts and drops of a song: [docs/LISTEN.md](docs/LISTEN.md) |
| `src/Song.cs` | plays the song; bar and levels at every moment |
| `src/Mini.cs` | replaces the .NET library |
| `src/Windows.cs`, `src/Linux.cs` | window, sound, files, clock |
| `src/artscii.res` | the icon |
| `tools/press`, `src/unpress.asm` | packer and its unpacker: [docs/PRESS.md](docs/PRESS.md) |
| `test/Test.cs`, `test/unpress.sh` | tests |

Rules for the code: no `new`, no arrays, no strings except `"..."u8`, no exceptions. Tables: `Table<float>([...])`, `static ReadOnlySpan<byte> name => [...]`. Memory: `mem()`, on the stack `Pad`, `Room`, `Hall`.

## Licence

Code: MIT. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [assembler + C](../../tree/realtime-asm-c), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
