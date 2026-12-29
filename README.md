# artscii, real time: assembler + C

`artscii.exe`: 63,488 bytes, limit 65,536 ([docs/64K.md](docs/64K.md)). Own track and seven scenes inside; plays FLAC, MP3, WAV. No text in the picture unless you ask for it.

## Recordings

`artscii.exe` of 05:20 UTC, 27 December 2026, before every song had shapes and colours of its own, running live with the whole song, 30 seconds each, 1080x1920, 60 pictures a second. Picture and sound were recorded in Wine 9 while the program ran, then lined up: the stand-in sound card was up to 0.19 s off.

| File | Song | Part |
|---|---|---|
| [`and_you_thought`](demo/asm-c_and_you_thought.mp4) | Bare Up - And You Thought | 3:04.5 to 3:34.5 |
| [`fuck_my_computer`](demo/asm-c_fuck_my_computer.mp4) | Ninajirachi - Fuck My Computer (Frost Children Remix) | 2:04.1 to 2:34.1 |
| [`if_you_come_down`](demo/asm-c_if_you_come_down.mp4) | Ilya Gadaev, It Alone, safetypleace - If you come down | 2:16 to 2:46 |

The music belongs to its artists; the MIT licence is for the code.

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
git clone --depth 1 -b realtime-asm-c https://github.com/hack-fo/artscii.git
```
```bash
cd artscii && ./build.sh all
```

| Command | Result |
|---|---|
| `./build.sh win` | `build/artscii.exe`, packed; `build/artscii-plain.exe`, the same program not packed |
| `./build.sh linux` | `build/artscii` |
| `./build.sh all` | both |

## Build on Windows

```bat
winget install Git.Git
winget install BrechtSanders.WinLibs.POSIX.UCRT
winget install NASM.NASM
```

In a new command window (`cmd`, not PowerShell):

```bat
git clone --depth 1 -b realtime-asm-c https://github.com/hack-fo/artscii.git
cd artscii
build.bat
```

Result: `build\artscii.exe`, `build\artscii-plain.exe`.

Virus scanners: Windows Defender found nothing in the version before this one (27 December 2026); others not tested. `artscii-plain.exe` is the same program, not packed.

## For your song

Play it:

```bash
build/artscii song.flac
```

The show the program makes, as a plan file; change lines, look again ([docs/PLAN.md](docs/PLAN.md)):

```bash
build/artscii --acts song.flac > plan.txt
build/artscii --plan plan.txt song.flac
```

Your own program: started without a song it plays the `song.flac` beside it, with your show and your words:

```bash
SONG=song.flac PLAN=plan.txt TITLE="MY|SONG" ./build.sh all
cp song.flac build
build/artscii
```

Windows; `cmd` does not wait for the first command, `plan.txt` is complete after about a second:

```bat
build\artscii.exe --acts song.flac > plan.txt
```
```bat
build\artscii.exe --plan plan.txt song.flac
```
```bat
set "SONG=song.flac"
set "PLAN=plan.txt"
set "TITLE=MY|SONG"
build.bat
copy song.flac build
build\artscii.exe
```

| | Default | Set by hand |
|---|---|---|
| How long a scene plays | from the parts of the song | `PLAN`, `--plan`: bars, seconds, or up to the next part |
| Song in the exe | no | no; it lies beside it. Not there: the own track plays |

## Build switches

`build.sh`: before the command, `SIGN="hack.fo" ./build.sh all`. `build.bat`: `set "SIGN=hack.fo"`, then `build.bat`; it stays set in this command window until `set SIGN=`.

| Switch | |
|---|---|
| `SONG=NAME` | started without a song, the program plays the file of this name in its own folder |
| `PLAN=FILE` | built-in `--plan`; a relative name is seen from the project folder. A wrong line ends the build |
| `TITLE=TEXT` | built-in `--title`. Default: none |
| `SIGN=TEXT` | built-in `--sign`. Default: none |
| `PACK=0` | not packed |
| `PRESS="-t 120"` | searches two minutes for better packing |
| `EXTRAS=1` | long show with Tórshavn and the canal, 158,720 bytes |
| `NOASM=1` | plain C instead of `letters.asm` and `decode_hot.asm`, 66,560 bytes, over the limit; `build.sh` only |
| `OUT=dir` | other output folder, seen from the project folder; `build.sh` only |

## Run

`artscii` or `artscii.exe`: own track. `artscii song.flac`, or drop a song on the window (Windows): FLAC, MP3 or WAV.

The song plays at once, from second 0. The program hears all of it while it plays, .1 to .5 s for songs up to 5 min, and makes a show for it; the same song always gets the same one ([docs/DIRECTOR.md](docs/DIRECTOR.md); what in a song decides what in the picture: [shapes](docs/DIRECTOR.md#5-shapes), [colours](docs/DIRECTOR.md#3-colours)). How often beats and bars are right: [docs/LISTEN.md](docs/LISTEN.md#how-good).

WAV: 8, 16, 24, 32 bits; 32 and 64-bit float. All files: 8 to 400 kHz, one second or more. A song dropped while another one is still being heard is ignored.

| Switch | |
|---|---|
| `--plan FILE` | your own show: [docs/PLAN.md](docs/PLAN.md) |
| `--title TEXT` | large text in the first three bars; `\|` ends a line; up to 80 letters |
| `--sign TEXT` | small text in the lower right corner; up to 240 letters |
| `--window` | window instead of full screen |
| `--rate` | show pictures per second |
| `--mute` | no sound |
| `--threads N` | 1 to 32. Default: all cores |
| `--gdi` | Windows: picture to the screen without Direct3D |
| `--acts` | the show as a plan file; behind `#` the second where the act begins |
| `--shot SECOND FILE.bmp` | one picture into a file |
| `--bench [SECONDS]` | time per picture, scene by scene |
| `--wav FILE.wav` | the music into a file |
| `--listen SONG` | what the program finds in a song, JSON |
| `--size WxH` | for `--shot` and `--bench`; W and H 64 to 8192; default 1080x1920 |

Letters for both texts: A–Z a–z 0–9, all ASCII signs, Á Ð Í Ó Ú Ý Æ Ø á ð í ó ú ý æ ø. The title shows small letters as large ones. Others are left out. Long texts become smaller and break into lines. `--title ""`, `--sign ""`, `--plan ""` switch off what is built in.

| Key | |
|---|---|
| Esc | end |
| F | rate |
| W | window / full screen; Windows also Alt+Enter |
| Space | pause |
| Left, Right | other scene |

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
| Flashes | a flash: within 1/15 s, a quarter of 28 fields, or of 112, more gain a tenth of full light (linear) than lose as much; the fourth in one second is held back |
| Picture | pixels go to the graphics card as one finished image; no shaders |

## Size

`artscii.exe`, 29 December 2026, GCC 13.3. Used: 63,486 bytes; files are multiples of 512.

| Part, packed | Bytes |
|---|---:|
| hears songs: `listen.c`, `song.c` | 8,100 |
| makes the show for a song: `director.c` | 3,200 |
| scenes | 13,100 |
| 3D stage: `stage.c`, `vec.h` | 5,800 |
| letters, glow, flashes: `engine.c`, `letters.asm` | 5,100 |
| window, sound, threads, start: `platform_win.c`, `main.c`, `pool.c`, `rt.c` | 5,900 |
| FLAC, MP3, WAV: `decode*` | 5,800 |
| own track: `music.c`, `tone.h` | 3,600 |
| texts: `text.c`, without `scene_title.c` | 400 |
| code the compiler shares between files | 400 |
| letter shapes | 2,700 |
| other tables | 6,700 |
| names of 69 Windows functions | 600 |
| unpacker, header, icon, table for Windows | 2,100 |

Title and signature: 1,500 of these bytes (title scene 940, `text.c` 390, its dot letters 190), without their letter shapes and their lines in `engine.c` and `main.c`.

## Speed

Processor time for one picture on **one core** of a Xeon 2.3 GHz, Linux, own track, 29 December 2026, milliseconds. `--threads 1 --bench 6`: every act from its start on; smallest result of 5 rounds, because other programs were running. "Worst": the slowest picture. 60 pictures a second allow 16.7 ms.

| Scene | 1080x1920 | 1920x1080 | 2560x1440 | 3840x2160 |
|---|---:|---:|---:|---:|
| cube | 3.5 | 3.5 | 4.0 | 6.3 |
| knot | 4.1 | 4.0 | 4.6 | 6.6 |
| tunnel | 3.4 | 3.4 | 3.9 | 5.6 |
| whirlpool | 4.9 | 5.2 | 5.8 | 8.0 |
| tower | 5.4 | 5.1 | 5.8 | 8.3 |
| mirrors | 5.1 | 4.7 | 5.3 | 7.8 |
| **average** | **4.2** | **4.1** | **4.7** | **7.0** |
| **worst** | **6.3** | **6.9** | **6.4** | **9.0** |

Songs, 1080x1920, one thread, 5 songs, average of a whole `--bench`: 4.3 to 5.4. Four threads: 1.5 to 2.0.

Windows Server 2025 on GitHub's machine, 1080x1920, the version before this one, own track, 27 December 2026: four threads average 1.9, worst 3.5; one thread 4.2 and 9.0.

## Tested

| | |
|---|---|
| Linux, X11 (Xvfb): start, keys, window and full screen, FLAC, plan, end; 300 s without a key | yes; memory 28 MB from 90 s to 300 s |
| `artscii.exe` with Wine 9: start, keys, window size, end, FLAC, MP3, WAV | yes; memory 243 MB after 75 s, 253 MB after 145 s |
| End with Wine 9 on a busy machine, 90 times | 3 times code 139: Wine stops a thread that is just ending and fails itself. The version before: 1 of 47 |
| Same picture Linux/Windows (Wine, packed), own track 10 moments, 5 songs 6 moments each | yes; in 4 moments of 3 songs 1 to 5 values by 1 of 255 |
| Same picture assembler/C, own track, 4 moments; one thread/four, 4 songs, 16 moments | yes, every pixel |
| Same music Linux/Windows | yes, every sample |
| `build.bat` with GCC 16.2 for Windows, in Wine; also with `SONG`, `PLAN`, `TITLE`, `SIGN`, `EXTRAS` | yes |
| Flashes in any second, linear light of every pixel, in 28 and in 112 fields, counted in [three ways](docs/DIRECTOR.md#flashes), 60 pictures a second: own track, 540x960, 960x540, 1080x1920, 1920x1080 | at most 3 |
| .. at 144 pictures a second: own track, 540x960, 960x540, 1920x1080 | at most 3 |
| Flashes in any second, 28 fields, counted in one way: 3 whole songs, 540x960 and 960x540, 60 pictures a second, one of them at 144, too; 15 songs, 60 s round the middle, 540x960 | at most 3 |
| .. at 24, 25, 30, 48, 50, 72, 75, 85, 90, 100, 120, 160, 165, 200, 240, 360, own track, 540x960 | at most 3 |
| .. single pictures darker than .6 of the ones before and after, 60 pictures a second: own track | 1, 77.25 s: the first of a scene that begins in the dark |
| 18 songs dropped on the window one after the other, some while another was loading, with Wine | yes; memory 283 to 345 MB, the same in every round |
| Song dropped at 1080x1920, four cores of a 2.3 GHz Xeon, 6 songs of 1.5 to 5 min | plays after .1 s, its show after .1 to .3 s; pictures meanwhile 2.6 to 4.1 ms, worst 9.9 |
| All but window and sound card, with checks for addresses, undefined steps and overflow: 10 songs, 9 files of silence, noise or about 10 s, 60 min; all scenes in five orders of the colours | nothing found |
| 27,000 broken files, decoders alone | no harm |
| Windows Server 2025, every push, [`build-asm-c.yml`](.github/workflows/build-asm-c.yml): `build.bat`, pictures and music like Linux, plan file, a program for one song, a wrong plan, window, full screen, own song, end; Windows Defender | the version before this one: yes, 27 December 2026, GCC 15.2; nothing found |
| 64 plan files, right, wrong, empty, binary, Windows line ends (`test/plan.sh`), own track and one song | every wrong line named, no harm |
| `data/show.txt` with the own track, 12 moments | every pixel as without it |
| Shows of 139 songs written with `--acts` and read with `--plan` | the same acts; 6 songs: one up to .02 bars longer or shorter; 2 songs: mirrors of more than 28 bars become two acts |
| Acts of 5 s and of 1 s from beginning to end, 3 songs of 3 to 5 min | every cut within .2 s of its place |
| MP3 with a picture or other data before or after the music, up to 5 times as large: 4 songs, 9 kinds each | the same show as without |
| Real graphics card, real sound card | **no** |

## Files

| File | |
|---|---|
| `src/show.c` | the plan of the built-in track: which scene, from which bar, how many bars |
| `data/show.txt` | the same as a plan file: [docs/PLAN.md](docs/PLAN.md) |
| `src/scene_*.c` | one scene each |
| `src/stage.c` | 3D shapes, light, shadow, mirror floor |
| `src/engine.c`, `src/letters.asm` | light to letters, glow, flashes |
| `src/text.c` | title and signature |
| `src/music.c` | own track: [docs/MUSIC.md](docs/MUSIC.md) |
| `src/decode*.c`, `src/decode_hot.asm` | FLAC, MP3, WAV |
| `src/listen.c` | beat, bars, parts and drops of a song: [docs/LISTEN.md](docs/LISTEN.md) |
| `src/song.c` | plays the song; bar and levels at every moment |
| `src/director.c` | makes the show for a song: [docs/DIRECTOR.md](docs/DIRECTOR.md); or from a plan file |
| `src/platform_win.c`, `src/platform_linux.c` | window, sound, files, clock |
| `src/world.c`, `data/world.bin` | map of Tórshavn, only with `EXTRAS=1`: [docs/WORLD.md](docs/WORLD.md) |
| `tools/press.c`, `src/unpress.asm` | packer and its unpacker: [docs/PRESS.md](docs/PRESS.md) |
| `tools/words.c` | `TITLE`, `SIGN`, `SONG` and the text of `PLAN` into the program |
| `tools/glyphs.py` | letter shapes from the font file; not needed for building |
| `tools/curves.py` | the numbers for sine, exponential, logarithm, arc tangent in `vec.h`; not needed for building |
| `test/*` | tests; how to build and run: first lines of each |

## Licence

Code: MIT. Map: © OpenStreetMap contributors (ODbL), ArcticDEM (CC BY 4.0), Polar Geospatial Center. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
