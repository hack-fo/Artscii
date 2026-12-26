# artscii, real time: assembler + C

State: in development. `artscii.exe`: 63,488 bytes, limit 65,536 ([docs/64K.md](docs/64K.md)). Own track and all scenes inside; plays FLAC, MP3, WAV.

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit, or Linux with X11 |
| Processor | x86-64 with AVX2 and FMA |
| Installed at run time | nothing else |

## Build

Linux (Debian/Ubuntu), builds both programs:

```bash
sudo apt install git nasm gcc gcc-mingw-w64-x86-64
```
```bash
git clone -b realtime-asm-c https://github.com/hack-fo/artscii.git
```
```bash
cd artscii && ./build.sh all
```

| Command | Result |
|---|---|
| `./build.sh win` | `build/artscii.exe`; not packed: `build/artscii-plain.exe` |
| `./build.sh linux` | `build/artscii` |
| `./build.sh all` | both |
| `NOASM=1 ./build.sh ...` | plain C instead of `letters.asm` and `decode_hot.asm` |
| `PACK=0 ./build.sh win` | not packed; has the test switches |
| `TITLE="TEXT" ./build.sh ...` | large text at the start; `\|` ends a line. Default: none |
| `SIGN="TEXT" ./build.sh ...` | small text in the lower right corner. Default: none |
| `EXTRAS=1 ./build.sh ...` | long show with Tórshavn and the canal; larger than 64 KB |
| `OUT=dir ./build.sh ...` | other output folder |

Windows: `build.bat`, its first lines list what to install. Not tested yet. `artscii.exe` was tested with Wine, not on Windows.

## Run

Own track:

```bash
build/artscii
```

Own song, FLAC up to 24 bits, MP3 or WAV:

```bash
build/artscii song.flac
```

The program finds beat, bars, parts and drops first ([docs/LISTEN.md](docs/LISTEN.md)). The show starts eight bars before the first strong drop. Songs without a clear beat start at second 0.

| Switch | |
|---|---|
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--title TEXT` | large text at the start; `\|` ends a line |
| `--sign TEXT` | small text in the lower right corner |
| `--mute` | no sound |
| `--threads N` | default: all cores |

Test switches, in the Linux program and in the Windows program built with `PACK=0`:

| Switch | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture, scene by scene |
| `--wav FILE.wav` | own track into a file |
| `--listen SONG` | what the program finds in a song, JSON |
| `--size WxH` | for `--shot` and `--bench`, default 1080x1920 |

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W | window / full screen |
| Space | pause |
| Left, Right | other scene |

## Speed

4 cores of a Xeon 2.3 GHz, Linux, `--bench`, own track, all scenes, an earlier build of 26 December 2026:

| Size | Average | Slowest picture |
|---|---:|---:|
| 1080x1920 | 2.4 ms | 12.6 ms |
| 1920x1080 | 3.0 ms | 23.4 ms |

60 pictures a second allow 16.7 ms.

## Files

| File | |
|---|---|
| `src/show.c` | the plan: which scene, from which bar, how many bars |
| `src/scene_*.c` | one scene each |
| `src/stage.c` | 3D shapes, light, shadow, mirror floor |
| `src/engine.c`, `src/letters.asm` | light to letters, glow |
| `src/music.c` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/decode*.c`, `src/decode_hot.asm` | FLAC, MP3, WAV |
| `src/listen.c` | beat, bars, parts and drops of a song: [docs/LISTEN.md](docs/LISTEN.md) |
| `src/song.c` | plays the song; bar and levels at every moment |
| `tools/press.c`, `src/unpress.asm` | packer and its unpacker: [docs/PRESS.md](docs/PRESS.md) |
| `tools/words.c` | `TITLE` and `SIGN` into the program |
| `src/world.c`, `data/world.bin` | map of Tórshavn: [docs/WORLD.md](docs/WORLD.md) |
| `src/platform_win.c`, `src/platform_linux.c` | window, sound, files, clock |

## Licence

Code: MIT. Map: © OpenStreetMap contributors (ODbL), ArcticDEM (CC BY 4.0), Polar Geospatial Center. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
