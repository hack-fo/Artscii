# artscii, real time: assembler + C

`artscii.exe`: 65,536 bytes, limit 65,536 ([docs/64K.md](docs/64K.md)). Own track and seven scenes inside; plays FLAC, MP3, WAV. No text in the picture unless you ask for it.

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit, or Linux with X11 |
| Processor | x86-64 with AVX2 and FMA |
| Installed at run time | nothing else |

## Build on Linux

Debian, Ubuntu; builds both programs:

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
| `./build.sh win` | `build/artscii.exe`; the same program not packed: `build/artscii-plain.exe` |
| `./build.sh linux` | `build/artscii` |
| `./build.sh all` | both |

## Build on Windows

```bat
winget install Git.Git
winget install BrechtSanders.WinLibs.POSIX.UCRT
winget install NASM.NASM
```

In a new command window:

```bat
git clone -b realtime-asm-c https://github.com/hack-fo/artscii.git
cd artscii
build.bat
```

Result: `build\artscii.exe`, `build\artscii-plain.exe`.

Virus scanners may block the packed `artscii.exe`. `artscii-plain.exe` is the same program, not packed.

## Build switches

Linux: `TITLE="JÓL" SIGN="hack.fo" ./build.sh all`. Windows: `set "TITLE=JÓL"`, `set "SIGN=hack.fo"`, then `build.bat`. The other switches the same way.

| Switch | |
|---|---|
| `TITLE=TEXT` | built-in `--title`. Default: none |
| `SIGN=TEXT` | built-in `--sign`. Default: none |
| `PACK=0` | not packed; has the test switches |
| `PRESS="-t 120"` | searches two minutes for better packing |
| `EXTRAS=1` | long show with Tórshavn and the canal, 163,328 bytes |
| `DEFS="-DCOMPOSED=60.5"` | the built-in show for one song, with its drop at second 60.5 of the file; `build.sh` only |
| `NOASM=1` | plain C instead of `letters.asm` and `decode_hot.asm`; `build.sh` only |
| `OUT=dir` | other output folder; `build.sh` only |

## Run

Own track:

```bash
build/artscii
```

Own song, FLAC, MP3 or WAV:

```bash
build/artscii song.flac
```

Windows: `artscii.exe`, `artscii.exe song.flac`, or drop a song on the window. The song plays at once, from second 0. The program hears all of it while it plays, .2 to .5 s for songs up to 5 min, and makes a show for it; the same song always gets the same one ([docs/DIRECTOR.md](docs/DIRECTOR.md)). How often beats and bars are right: [docs/LISTEN.md](docs/LISTEN.md#how-good).

WAV: 8, 16, 24, 32 bits; 32 and 64-bit float. All files: 8 to 400 kHz, one second or more. A song dropped while another one is still being heard is ignored.

| Switch | |
|---|---|
| `--title TEXT` | large text in the first three bars; `\|` ends a line; up to 80 letters |
| `--sign TEXT` | small text in the lower right corner; up to 240 letters |
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--mute` | no sound |
| `--threads N` | default: all cores |

Letters for both texts: A–Z a–z 0–9, all ASCII signs, Á Ð Í Ó Ú Ý Æ Ø á ð í ó ú ý æ ø. The title shows small letters as large ones. Others are left out. Long texts become smaller and break into lines. `--title ""` and `--sign ""` switch a built-in text off.

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W | window / full screen |
| Space | pause |
| Left, Right | other scene |

Test switches, in the Linux program and in `artscii.exe` built with `PACK=0`:

| Switch | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture, scene by scene |
| `--wav FILE.wav` | the music into a file |
| `--listen SONG` | what the program finds in a song, JSON |
| `--size WxH` | for `--shot` and `--bench`, default 1080x1920 |

## Show

Built-in track: `src/show.c`, 88 bars of 1.38 s, 2:01, then from the start again:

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
| Music | 88 bars of notes as text; every sound is computed. 2.7 % of one core. [docs/MUSIC.md](docs/MUSIC.md) |
| Scene | light, distance and material for 3 x 5 points per letter. 1080x1920: 90 x 96 letters, 129,600 points |
| Letter | the letter whose shape fits the 15 points best; 8 cells at once |
| Glow | the light of every cell spreads over its neighbours |
| Flashes | the light of 28 fields is known before the picture is shown; a fourth flash within a second is held back |
| Picture | pixels go to the graphics card as one finished image; no shaders |

## Size

`artscii.exe`, 26 December 2026. Used: 65,178 bytes; files are multiples of 512. Another compiler than GCC 13 may need more: read the last line of the build.

| Part, packed | Bytes |
|---|---:|
| hears songs: `listen.c`, `song.c` | 8,300 |
| makes the show for a song: `director.c` | 2,100 |
| scenes | 13,100 |
| 3D stage: `stage.c`, `vec.h` | 7,400 |
| letters, glow, flashes: `engine.c`, `letters.asm` | 5,500 |
| window, sound, threads, start: `platform_win.c`, `main.c`, `pool.c`, `rt.c` | 6,300 |
| FLAC, MP3, WAV: `decode*` | 6,500 |
| own track: `music.c`, `tone.h` | 4,300 |
| texts: `text.c`, without `scene_title.c` | 400 |
| letter shapes | 2,700 |
| other tables | 6,200 |
| names of 68 Windows functions | 600 |
| unpacker, header, icon, table for Windows | 1,800 |

Title and signature: 2,100 of these bytes (title scene 1,080, `text.c` 430, its dot letters 210, Faroese letter shapes 380), without their lines in `engine.c` and `main.c`.

## Speed

Processor time for one picture on **one core** of a Xeon 2.3 GHz, Linux, own track, 26 December 2026, milliseconds. Every half second of the show, best of 6 runs; smallest result of 5 rounds, because other programs were running. "Worst": the slowest of these moments. 60 pictures a second allow 16.7 ms.

| Scene | 1080x1920 | 1920x1080 | 2560x1440 | 3840x2160 |
|---|---:|---:|---:|---:|
| cube | 3.2 | 3.1 | 3.6 | 6.3 |
| knot | 3.9 | 3.7 | 4.2 | 6.9 |
| tunnel | 3.2 | 3.1 | 3.8 | 6.7 |
| whirlpool | 4.9 | 5.1 | 5.9 | 8.8 |
| tower | 5.3 | 5.1 | 5.6 | 8.5 |
| mirrors | 4.9 | 4.6 | 5.2 | 8.6 |
| **average** | **4.1** | **4.0** | **4.6** | **7.4** |
| **worst** | **6.5** | **6.8** | **7.3** | **11.0** |

Four threads, Windows Server 2025 on GitHub's machine, 1080x1920: average 1.9, worst 5.2.

## Tested

| | |
|---|---|
| Linux, X11 (Xvfb), 150 s: start, keys, window size, end | yes; memory 28 MB from 65 s to 145 s |
| `artscii.exe` with Wine 9: start, keys, window size, end, FLAC, MP3, WAV | yes; memory 284 MB from 75 s to 145 s |
| Same picture Linux/Windows, assembler/C, own track, 5 moments; Linux/Windows, 4 songs, 5 moments | yes, every pixel |
| Same music Linux/Windows | yes, every sample |
| `build.bat` with GCC 16.2 for Windows, in Wine | yes |
| Flashes in any second, linear light, counted from the pixels: 21 songs and own track at 540x960, 4 of the hardest and own track at 1080x1920 or 1920x1080 | at most 3 |
| 18 songs dropped on the window one after the other, some while another was loading, with Wine | yes; memory 283 to 345 MB, the same in every round |
| Song dropped at 1080x1920, four cores of a 2.3 GHz Xeon, 6 songs of 2 to 5 min | plays after .1 s, its show after .2 to .45 s; pictures meanwhile 5 to 8 ms, worst 18 |
| 80 broken and strange files, checks for addresses and overflow; 27,000 more for the decoders | no harm |
| Windows Server 2025: `build.bat`, start, window, full screen, own song, end; every push, [`build-asm-c.yml`](.github/workflows/build-asm-c.yml) | yes |
| Real graphics card, real sound card | **no** |

## Files

| File | |
|---|---|
| `src/show.c` | the plan: which scene, from which bar, how many bars |
| `src/scene_*.c` | one scene each |
| `src/stage.c` | 3D shapes, light, shadow, mirror floor |
| `src/engine.c`, `src/letters.asm` | light to letters, glow, flashes |
| `src/text.c` | title and signature |
| `src/music.c` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/decode*.c`, `src/decode_hot.asm` | FLAC, MP3, WAV |
| `src/listen.c` | beat, bars, parts and drops of a song: [docs/LISTEN.md](docs/LISTEN.md) |
| `src/song.c` | plays the song; bar and levels at every moment |
| `src/director.c` | makes the show for a song: [docs/DIRECTOR.md](docs/DIRECTOR.md) |
| `src/platform_win.c`, `src/platform_linux.c` | window, sound, files, clock |
| `src/world.c`, `data/world.bin` | map of Tórshavn, only with `EXTRAS=1`: [docs/WORLD.md](docs/WORLD.md) |
| `tools/press.c`, `src/unpress.asm` | packer and its unpacker: [docs/PRESS.md](docs/PRESS.md) |
| `tools/words.c` | `TITLE` and `SIGN` into the program |
| `tools/glyphs.py` | letter shapes from the font file; not needed for building |
| `tools/curves.py` | the numbers for sine, exponential, logarithm, arc tangent in `vec.h`; not needed for building |
| `test/*.c` | tests; how to build and run: first lines of each |

## Licence

Code: MIT. Map: © OpenStreetMap contributors (ODbL), ArcticDEM (CC BY 4.0), Polar Geospatial Center. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
