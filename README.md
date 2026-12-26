# artscii, real time: assembler + C

State: in development. The whole show runs live, own songs play. 70,144 bytes packed; the limit is 65,536 ([docs/64K.md](docs/64K.md)).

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
| `./build.sh win` | `build/artscii.exe` |
| `./build.sh linux` | `build/artscii` |
| `./build.sh all` | both |
| `NOASM=1 ./build.sh ...` | plain C instead of `letters.asm` |
| `PACK=1 ./build.sh win` | also `build/artscii-packed.exe`, 43 % of the size, unpacks itself in memory |
| `EXTRAS=1 ./build.sh ...` | long show with Tórshavn and the canal; larger than 64 KB |
| `OUT=dir ./build.sh ...` | other output folder |

Windows: `build.bat`, its first lines list what to install. Not tested on Windows yet.

## Run

Own track:

```bash
build/artscii
```

Own song, FLAC, MP3 or WAV:

```bash
build/artscii song.flac
```

The show starts eight bars before the strongest drop of the song. Beat and bars are found for music with a steady 120 to 180 beats a minute.

| Switch | |
|---|---|
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--mute` | no sound |
| `--threads N` | default: all cores |
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture, scene by scene |
| `--wav FILE.wav` | own track into a file |
| `--size WxH` | for `--shot` and `--bench`, default 1080x1920 |

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W | window / full screen |
| Space | pause |
| Left, Right | other scene |

## Speed

4 cores of a Xeon 2.3 GHz, Linux, `--bench`, own track, average of all scenes:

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
| `src/song.c` | beat, bars and drops of a song |
| `tools/press.c`, `src/unpress.asm` | packer and its unpacker |
| `src/world.c`, `data/world.bin` | map of Tórshavn: [docs/WORLD.md](docs/WORLD.md) |
| `src/platform_win.c`, `src/platform_linux.c` | window, sound, files, clock |

## Licence

Code: MIT. Map: © OpenStreetMap contributors (ODbL), ArcticDEM (CC BY 4.0), Polar Geospatial Center. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
