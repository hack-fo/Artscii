# artscii, real time: C#

State: in development. Engine, window, sound, own track and own songs work. Pictures: one test scene; the scenes of the [assembler + C version](../../tree/realtime-asm-c) come next.

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit, or Linux with X11 (sound: ALSA) |
| Processor | x86-64 with AVX2 and FMA |
| Installed at run time | nothing else, no .NET |

## Build

Linux (Debian/Ubuntu), with the [.NET 10 SDK](https://dotnet.microsoft.com/download):

```bash
sudo apt install git clang lld mingw-w64 libx11-6 libxext6
```
```bash
git clone -b realtime-csharp https://github.com/hack-fo/artscii.git
```
```bash
cd artscii && ./build.sh win
```

| Command | Result |
|---|---|
| `./build.sh win` | `out/artscii.exe` |
| `./build.sh linux` | `out/artscii` |
| `./build.sh full` | `out/full/artscii`, with the .NET library inside, same pictures |
| `./build.sh test` | `out/test/artscii`, how to use it: first lines of `test/Test.cs` |

Windows: `build.bat`, its first lines list what to install. The first build downloads Microsoft's compiler packages from nuget.org.

## Run

Own track:

```bash
out/artscii
```

Own song, FLAC, MP3 or WAV:

```bash
out/artscii song.flac
```

Or drop the file on the window or on `artscii.exe`. The show starts eight bars before the first strong drop of the song.

| Switch | |
|---|---|
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--mute` | no sound |
| `--threads N` | default: all cores |
| `--gdi` | Windows: picture to the screen without Direct3D |
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture |
| `--wav FILE.wav` | the music into a file |
| `--size WxH` | for `--shot` and `--bench`, default 1080x1920 |

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W, Alt+Enter | window / full screen |
| Space | pause |
| Left, Right | other scene |

## Songs

| | |
|---|---|
| FLAC | up to 24 bits, all rates |
| MP3 | MPEG 1, 2, 2.5 Layer III, fixed or variable bit rate |
| WAV | 8 to 32 bits, 32-bit float |
| Channels | the first two |
| Length | up to 100 minutes |
| Not | 32-bit FLAC, M4A, AAC, OGG, free-format MP3 |

## Size

| `artscii.exe`, bytes | |
|---|---:|
| Not packed | 126,976 |
| Packed with `tools/press.c` of the assembler + C version | 46,592 |
| Limit ([docs/64K.md](docs/64K.md)) | 65,536 |

The packer is not part of this branch yet.

| Machine code, bytes | |
|---|---:|
| Own track | 16,516 |
| Beat, bars, drop | 14,016 |
| MP3 | 10,488 |
| FLAC | 5,024 |
| WAV, other rates | 3,048 |

## Speed

Xeon 2.3 GHz, busy with other work, 1080x1920, test scene:

| Threads | Least | Average |
|---:|---:|---:|
| 1 | 9.5 ms | 10.4 ms |
| 4 | 3.3 ms | 5.0 ms |

60 pictures a second allow 16.7 ms.

| Song, processor time | Decode | To 48,000 Hz | Beat, bars, drop |
|---|---:|---:|---:|
| FLAC, 24 bit, 309 s | 212 ms | 230 ms | 130 ms |
| MP3, 106 s | 107 ms | 70 ms | 45 ms |

## Files

| File | |
|---|---|
| `src/Main.cs` | start, switches, main loop |
| `src/Scenes.cs` | scenes |
| `src/Engine.cs`, `src/Glyphs.cs` | light to letters, glow |
| `src/Vec.cs` | eight numbers at a time |
| `src/Pool.cs` | threads |
| `src/Music.cs`, `src/Tone.cs` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/Decode.cs`, `src/Flac.cs`, `src/Mp3.cs`, `src/Mp3Tables.cs` | FLAC, MP3, WAV |
| `src/Song.cs` | beat, bars and drop of a song |
| `src/Mini.cs` | replaces the .NET library |
| `src/Windows.cs`, `src/Linux.cs` | window, sound, files, clock |

Rules for the code: no `new`, no arrays, no strings except `"..."u8`, no exceptions. Tables: `static ReadOnlySpan<byte> name => [...]`. Memory: `mem()`.

## Tested

| | |
|---|---|
| Linux; Windows program under Wine | same pictures and sound files |
| Small and full build | same pictures and sound files |
| FLAC (72 files), WAV (22) | same bits as the assembler + C version |
| MP3 (121 files) | against ffmpeg at most -101 dB apart |
| Broken files (15,945) | no crash |
| Windows with screen and sound card | not yet |

## Licence

Code: MIT. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [assembler + C](../../tree/realtime-asm-c), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
