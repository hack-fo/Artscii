# artscii, real time: assembler + C

State: in development. All scenes run live. Not done: 64 KB limit ([docs/64K.md](docs/64K.md)), own songs, final order of scenes.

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
| `OUT=dir ./build.sh ...` | other output folder |

Windows: `build.bat`, its first lines list what to install. Not tested on Windows yet.

## Run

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

## Files

| File | |
|---|---|
| `src/show.c` | list and order of the scenes |
| `src/scene_*.c` | one scene each |
| `src/stage.c` | 3D shapes, light, shadow, mirror floor |
| `src/engine.c`, `src/letters.asm` | light to letters, glow |
| `src/music.c` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/song.c` | beat, bars and drops of a song |
| `src/world.c`, `data/world.bin` | map of Tórshavn: [docs/WORLD.md](docs/WORLD.md) |
| `src/platform_win.c`, `src/platform_linux.c` | window, sound, files, clock |

## Licence

Code: MIT. Map: © OpenStreetMap contributors (ODbL), ArcticDEM (CC BY 4.0), Polar Geospatial Center. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
