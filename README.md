# artscii, real time: C#

`artscii.exe`: 64,512 bytes, limit 65,536 ([docs/64K.md](docs/64K.md)). Own track and seven scenes inside; plays FLAC, MP3, WAV. No text in the picture unless you ask for it. Machine code by NativeAOT, no .NET library inside.

## Recordings

`artscii.exe` running live with the whole song, 30 seconds each, 1080x1920, 60 pictures a second. Picture and sound were recorded in Wine 9 while the program ran, then lined up: the stand-in sound card was up to 0.03 s late.

| File | Song | Part |
|---|---|---|
| [`and_you_thought`](demo/csharp_and_you_thought.mp4) | Bare Up - And You Thought | 3:04.5 to 3:34.5 |
| [`fuck_my_computer`](demo/csharp_fuck_my_computer.mp4) | Ninajirachi - Fuck My Computer (Frost Children Remix) | 2:04.1 to 2:34.1 |
| [`if_you_come_down`](demo/csharp_if_you_come_down.mp4) | Ilya Gadaev, It Alone, safetypleace - If you come down | 2:16 to 2:46 |

The music belongs to its artists; the MIT licence is for the code.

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
git clone --depth 1 -b realtime-csharp https://github.com/hack-fo/artscii.git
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

In a new command window (`cmd`, not PowerShell):

```bat
git clone --depth 1 -b realtime-csharp https://github.com/hack-fo/artscii.git
cd artscii
build.bat
```

Result: `out\artscii.exe`, `out\artscii-plain.exe`. If Visual Studio's C++ tools are installed, `build.bat` takes their linker, and the last two of the four installs are not needed. `build.bat full` works only with Visual Studio's C++ tools.

Virus scanners: Windows Defender found nothing (27 December 2026); others not tested. `artscii-plain.exe` is the same program, not packed.

## For your song

Play it:

```bash
out/artscii song.flac
```

The show the program makes, as a plan file; change lines, look again ([docs/PLAN.md](docs/PLAN.md)):

```bash
out/artscii --acts song.flac > plan.txt
out/artscii --plan plan.txt song.flac
```

Your own program: started without a song it plays the `song.flac` beside it, with your show and your words:

```bash
SONG=song.flac PLAN=plan.txt TITLE="MY|SONG" ./build.sh all
cp song.flac out
out/artscii
```

Windows; `--acts` needs a build with `PACK=0`, and `cmd` does not wait for it: `plan.txt` is complete after about a second:

```bat
out\artscii.exe song.flac
```
```bat
set PACK=0
build.bat
out\artscii.exe --acts song.flac > plan.txt
```
```bat
set PACK=
out\artscii.exe --plan plan.txt song.flac
```
```bat
set "SONG=song.flac"
set "PLAN=plan.txt"
set "TITLE=MY|SONG"
build.bat
copy song.flac out
out\artscii.exe
```

| | Default | Set by hand |
|---|---|---|
| How long a scene plays | from the parts of the song | `PLAN`, `--plan`: bars, seconds, or up to the next part |
| How long the show is | the whole song | the same |
| Song in the exe | no | no; it lies beside it. Not there: the own track plays |

## Build switches

`build.sh`: before the command, `SIGN="hack.fo" ./build.sh all`. `build.bat`: `set "SIGN=hack.fo"`, then `build.bat`; it stays set in this command window until `set SIGN=`.

| Switch | |
|---|---|
| `SONG=NAME` | started without a song, the program plays the file of this name in its own folder |
| `PLAN=FILE` | built-in `--plan`; a relative name is seen from the project folder. A wrong line ends the build. `./build.sh win` then builds `out/artscii`, too: it reads the plan |
| `TITLE=TEXT` | built-in `--title`. Default: none |
| `SIGN=TEXT` | built-in `--sign`. Default: none |
| `PACK=0` | not packed; has the test switches |
| `PRESS="-t 120"` | searches two minutes for better packing |
| `EXTRAS=1` | does not stop above 65,536 bytes; for scenes of your own |
| `MAP=1` | also `out/costs.txt`: packed bytes of every function; `build.sh` only |
| `OUT=dir` | other output folder, seen from the project folder; `build.sh` only |
| `LINKER=lld-link` | not Visual Studio's linker, although it is there; `build.bat` only |

## Run

`artscii` or `artscii.exe`: own track. `artscii song.flac`, or drop a song on the window (Windows): FLAC, MP3 or WAV.

The song plays at once, from second 0. The program hears all of it while it plays and makes a show for it; the same song always gets the same one ([docs/DIRECTOR.md](docs/DIRECTOR.md)). How often beats and bars are right: [docs/LISTEN.md](docs/LISTEN.md#how-good). A song dropped while another one is still being heard is ignored.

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
| **Not in the packed `artscii.exe`** | |
| `--acts` | the show as a plan file; behind `#` the second where the act begins |
| `--shot SECOND FILE.bmp` | one picture into a file. The flash limit then knows only the 20 pictures before it |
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

## Songs

| | |
|---|---|
| FLAC | up to 24 bits |
| MP3 | MPEG 1, 2, 2.5 Layer III, fixed or variable bit rate |
| WAV | 8 to 32 bits, 32 and 64-bit float |
| Rate | 8,000 to 400,000 Hz |
| Channels | the first two |
| Length | 1 second or more, up to 100 minutes at 44,100 Hz (2^28 samples a channel) |
| Not | 32-bit FLAC, M4A, AAC, OGG, free-format MP3 |

## Show

Own track: `src/Show.cs`, 88 bars of 1.38 s, 2:01, then from the start again:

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
| Flashes | a flash: within 1/15 s, a quarter of 28 fields, or of 112, more gain a tenth of full light (linear) than lose as much; the fourth in one second is held back |
| Picture | pixels go to the graphics card as one finished image; no shaders |
| C# without its library | `src/Mini.cs`: names of the built-in types and what the compiler calls by name. No garbage collector, no exceptions, no reflection |
| Packer | [docs/PRESS.md](docs/PRESS.md) |

## Size

`artscii.exe`, 27 December 2026. Used: 64,141 bytes; files are multiples of 512. Not packed: 206,848. With `SONG`, `PLAN` (12 lines) and `TITLE`: 64,512, used 64,295.

| Part, packed | Bytes |
|---|---:|
| hears songs: `Listen.cs`, `Song.cs` | 9,100 |
| makes the show for a song, or from a plan file: `Director.cs` | 3,100 |
| scenes | 11,500 |
| FLAC, MP3, WAV: `Decode.cs`, `Flac.cs`, `Mp3.cs` | 7,800 |
| 3D stage: `Stage.cs`, `Vec.cs` | 6,200 |
| letters, glow, flashes: `Engine.cs` | 6,200 |
| window, sound, threads, start, reads plan files: `Windows.cs`, `Main.cs`, `Pool.cs`, `Show.cs`, `Mini.cs` | 5,800 |
| own track: `Music.cs`, `Tone.cs` | 4,100 |
| texts: `Text.cs`, without `SceneTitle.cs` | 400 |
| letter shapes: `Glyphs.cs` | 2,700 |
| other tables | 4,400 |
| names of 65 Windows functions | 600 |
| unpacker, header, icon | 2,100 |

## Speed

Processor time for one picture on **one core** of a Xeon 2.3 GHz, Linux, own track, 26 December 2026, milliseconds. Every half second of the show, best of 6 runs; smallest result of 5 rounds, because other programs were running. "Worst": the slowest of these moments. 60 pictures a second allow 16.7 ms. Measured with `out/test/artscii --test speed`. The version of 27 December 2026 needs .5 to 4.3 % fewer instructions a picture (counted by valgrind, 7 moments, 1080x1920).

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

A song plays .1 to .2 s after it was dropped, its show is there after .25 to .7 s, songs of 1.5 to 5 min: [docs/LISTEN.md](docs/LISTEN.md#time-and-memory).

## Tested

| | |
|---|---|
| Linux, X11 (Xvfb), song of 5 min, 18 s: start, keys, end | yes; memory 127 MB, at most 202 MB |
| `artscii.exe` with Wine 9: start with and without a song, `--plan`, wrong plan, end; built with `SONG`, `PLAN`, `TITLE`, the song beside it | yes; memory 281 MB at most, with a song of 5 min 455 MB |
| .. 15 drops in 33 s, 3 of them while another song was loading | yes; memory 340, 341, 341 MB after each third |
| Same picture Linux/Windows (Wine), 3 songs and own track, 2 moments each | yes, every pixel |
| Same beats, bars, parts Linux/Windows (Wine), 6 songs | yes, every digit |
| 64 plan files, right, wrong, empty, 30 MB, binary, Windows line ends (`test/plan.sh`): Linux, own track and 3 songs; Wine, own track | every wrong line named, the acts fill the music |
| `data/show.txt` with `--plan` and with `PLAN=`, own track, 12 moments | every pixel as without it |
| 30 plan files in this and the assembler + C version, own track and 3 songs | the same acts; 30 pictures: 99.78 to 100 % of the pixels within 8 of 255 |
| Acts of 5 s and of 1 s from beginning to end, 3 songs of 3 to 5 min | every cut within .2 s of its place |
| Shows of 136 songs written with `--acts` and read with `--plan` | the same acts, lengths within .02 bar |
| Sound of the assembler + C version: 4 songs, 8,000 to 96,000 Hz | same samples in 3; the 4th: 1,096 of 9.7 million differ by 1 of 32,768 |
| Show of the assembler + C version, 136 songs | same scenes, bars, colours (`--acts`), speeds; strokes differ in 1: [docs/DIRECTOR.md](docs/DIRECTOR.md#checked) |
| Flashes in any second, linear light of every pixel (`--test light`), in 28 and in 112 fields, counted in [three ways](docs/DIRECTOR.md#flashes), 60 pictures a second: own track and 3 whole songs, 540x960, 960x540, 1080x1920, 1920x1080 | at most 3 |
| .. 136 songs, up to 60 s each, 540x960 | at most 3 |
| .. at 144 pictures a second: own track and 3 whole songs, 540x960 and 960x540; own track, 1920x1080; 136 songs, up to 12 s round the second with the most flashes, 540x960; 17 stretches of 30 to 40 s with plans | at most 3 |
| .. at 30, 75, 100 and 120, own track, 540x960; at 165 and 240, 5 stretches of 30 to 42 s | at most 3 |
| .. at uneven moments (pictures missing, up to 4 ms early or late, 4 to 25 ms apart, up to 2 s late), 36 stretches of 30 to 40 s, own track, a song, a hard plan | at most 3 in 34; 4 in one of the three ways in 2 |
| .. key Right pressed 25 to 98 times in 14 to 30 s, plans with acts of one bar: 10 runs in a window (X11); 72 computed ones, jumps forward and back | at most 3 |
| .. .. computed at 144 pictures a second, 48 runs | at most 3 in 46; in 2 one rise is counted twice by one or two of the three ways |
| .. with 76 random plans, acts of 1 s to 4 bars in changing colours, own track and 32 songs, 40 s each, 540x960, 960x540, 1080x608 | at most 3 |
| .. with 8 hard plans (acts of one second, of one bar in changing colours, one short piece over and over), 48 stretches of 45 to 60 s, own track and 3 songs | at most 3 |
| .. single pictures darker than .6 of the ones before and after: own track and 3 whole songs | 1, own track, 77.25 s: the first of a scene that begins in the dark |
| .. .. 136 songs; with the plans | 13 in 13 songs; 95 in 37 of 124 stretches. All but one of them within .07 s of a cut |
| .. counted without what gets darker at the same time (things that move) | up to 6 in 28 fields, 14 in 112 |
| Decoders: 78 FLAC and 10 WAV files against the assembler + C version; 121 MP3 files against libmpg123 | same bits; same length, at most -106 dB apart |
| 14,596 broken FLAC, MP3 and WAV files | no crash, no access outside the memory of the file |
| `./build.sh full`: .NET library inside | same picture, 2 moments; with `--plan`, 1 moment |
| A plan with a wrong line, `PLAN=`: `build.sh` with every command, `build.bat` | the build ends with the message |
| `build.sh` with spaces in `OUT` and `PLAN` | yes |
| `build.bat`, steps and messages, in Wine with stand-ins for `dotnet`, `gcc`, `lld-link`, `vswhere` | yes |
| Windows Server 2025, every push, [`build-csharp.yml`](.github/workflows/build-csharp.yml): `build.bat` with Microsoft's linker and with `lld-link`, pictures and music like Linux, plan file, a program for one song, window, full screen, own song, end; Windows Defender, packed and plain | yes; nothing found |
| Real graphics card, real sound card | **no** |

## Files

| File | |
|---|---|
| `src/Main.cs` | start, switches, plan file, clock |
| `src/Show.cs` | the plan of the own track: which scene, from which bar, how many bars |
| `data/show.txt` | the same as a plan file: [docs/PLAN.md](docs/PLAN.md) |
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
| `src/Director.cs` | makes the show for a song: [docs/DIRECTOR.md](docs/DIRECTOR.md); or from a plan file |
| `src/Mini.cs` | replaces the .NET library |
| `src/Windows.cs`, `src/Linux.cs` | window, sound, files, clock |
| `src/artscii.res` | the icon |
| `tools/press`, `src/unpress.asm` | packer and its unpacker: [docs/PRESS.md](docs/PRESS.md) |
| `test/Test.cs`, `test/unpress.sh`, `test/plan.sh` | tests; how to run: first lines of each |

Rules for the code: no `new`, no arrays, no strings except `"..."u8`, no exceptions. Tables: `Table<float>([...])`, `static ReadOnlySpan<byte> name => [...]`. Memory: `mem()`, on the stack `Pad`, `Room`, `Hall`.

## Licence

Code: MIT. Letters: DejaVu Sans Mono, [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt).

Other versions: [assembler + C](../../tree/realtime-asm-c), [assembler only](../../tree/realtime-asm). Films: [main](../../tree/main).
