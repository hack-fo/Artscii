# artscii, real time: assembler only

`artscii.exe`: 4,608 bytes, not packed. 88 seconds of picture and drum & bass, computed while it runs.

![1920x1080](docs/wide.jpg)

![1080x1920](docs/upright.jpg)

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit |
| Processor | AVX2 and FMA; with your own song also BMI2, LZCNT, MOVBE (every Intel and AMD processor with AVX2). No check: without them the program closes |
| Memory | about 75 MB at 1920x1080 |

## Build

[NASM](https://www.nasm.us) 2.16 or newer. Windows: `winget install NASM.NASM`, then open a new terminal. Ubuntu, Debian:

```bash
sudo apt install git nasm
```
```bash
git clone -b realtime-asm https://github.com/hack-fo/artscii.git
```
```bash
cd artscii && nasm -f bin -I src/ -o artscii.exe src/intro.asm
```

The result is the same file every time, byte for byte. No text in the picture. With your own line at the bottom right (ASCII, up to 87 characters, same file size):

```bash
nasm -f bin -DSIGN="'your text'" -I src/ -o artscii.exe src/intro.asm
```

With your own song, a second program:

```bash
nasm -f bin -DSONG -I src/ -o artscii-song.exe src/intro.asm
```

| Switch for NASM | |
|---|---|
| `-DSONG` | plays a FLAC file in place of the own track |
| `-DBARS=16` | with `-DSONG`: bars until the shape changes. Even, 4 or more |
| `-DSIGN="'your text'"` | line at the bottom right, both programs |
| `-DTEST` | test switches, both programs |

```bash
nasm -f bin -DTEST -I src/ -o artscii-test.exe src/intro.asm
```

| Switch, test program only | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file; may be repeated |
| `--size WxH` | for example `1080x1920` |
| `--bench [SECONDS]` | time per picture |
| `--wav FILE.wav` | music into a file |
| `--window` | window instead of full screen |
| `--say` | with `-DSONG`: tempo, first change of shape, time of each step |
| `--pcm FILE` | with `-DSONG`: the unpacked samples, left and right in turn, 32 bits each |

## Run

Start `artscii.exe`. Black until the music is computed (about 6 s of processor time, shared by all cores). Any screen size, wide or upright. Ends after 88 s, or with Esc or Alt+F4.

Linux: `wine explorer /desktop=demo,1920x1080 artscii.exe`

## Run with your own song

```
artscii-song.exe FILE [START [BPM [BEAT]]]
```

| | | Nothing or 0 |
|---|---|---|
| `FILE` | FLAC, up to 24 bits; of more than two channels the first two. Or drop the file on the program | `song.flac` in the folder the program is started in |
| `START` | second of the song to begin with | its beginning |
| `BPM` | beats a minute | found, 90 to 180 |
| `BEAT` | second at which a shape may change: a first beat, best that of the drop | found |

```
artscii-song.exe "my song.flac"
artscii-song.exe "my song.flac" 60 174 88.3
```

The song plays from `START` to its end; the eight shapes follow each other until then. The bass pushes the blocks apart.

| Limit | |
|---|---|
| Length | 25 min at 44.1 kHz; file up to 256 MB. The rest is not played |
| Tempo | one for the whole song |
| Sound | played with 16 bits a sample; more are cut off |
| Broken file | plays up to the break; checksums are not looked at |
| Memory | 560 MB reserved; used: the file, its sound (10 MB a minute) and 40 MB |

## Bytes

| | |
|---|---:|
| Header, with 31 constants in its empty places | 512 |
| Windows: 17 functions from 5 DLLs | 570 |
| Data: shapes 96, voices and notes 108, other 55 | 259 |
| Shapes, movement, camera, light | 1,083 |
| Rays, choice of letter, dots | 859 |
| Glow | 74 |
| Start: window, font, tables | 457 |
| Main loop | 164 |
| Voices | 253 |
| Echo, limiter, 16 bit | 62 |
| Threads | 112 |
| Fill up to a multiple of 512 | 203 |

`artscii-song.exe`: 6,656 bytes, not packed; the song is not in it.

| | |
|---|---:|
| Header | 512 |
| Windows: 22 functions from 5 DLLs | 678 |
| Shapes, camera, light, rays, letters, glow, threads, window, font, main loop | 2,968 |
| FLAC decoder with its table | 847 |
| Command line, reading the file, message | 246 |
| Listener, tempo, beat | 560 |
| Notes to bars, wave header | 238 |
| Numbers for all this | 114 |
| Fill up to a multiple of 512 | 493 |

## How it works

| Where | |
|---|---|
| `curve` | all shapes are one formula: a circle whose centre runs along another circle. 12 numbers a shape |
| `build` | 125 blocks; each is computed in the last and the next shape and mixed |
| `place` | cube: one turn of a layer per beat; time runs backward from the middle on, so it ends solved |
| `strip` | 4x4 rays a letter, eight at a time (AVX2) |
| `.cull` | list of the blocks that touch a pair of letters |
| `emit` | light. Every block has a darker twin below the floor: the mirror |
| `.look` | letter with the closest ink in 4x4 fields (`vpsadbw`) |
| `blur`, `.dot` | glow: each letter takes 72 % from its neighbour, right, left, down, up |
| `synth` | eight voices, one formula: a sine bent by a second sine and by noise |
| `since` | time since the last hit, used by sound and picture |
| `bump` | 1 / (1 + x^4): every fade |

With `-DSONG`, in `src/song.inc`:

| Where | |
|---|---|
| `look` | 57 bits from any place in the file. All reading goes through it |
| `rice` | one difference: zeros counted with `lzcnt`, low bits cut out of the same 57 |
| `bRows` | the four fixed predictors, written as FLAC weights: the reader for the file's own weights reads them, too |
| `.raw` | constant and plain blocks run through the same loop as all others |
| `.out` | left and right from middle and difference, eight samples at a time (AVX2) |
| `%%hop` | 100 notes a second: how much louder it became, how much bass there is |
| `%%tempo` | 2,700 tempos from 90 to 180. For each: attacks x triangle waves of 1, 2, 4, 8 times the beat; the largest sum wins |
| `%%step` | first beat: the half beat where the bass of three seconds exceeds that of the three before the most |

174 beats a minute, 64 bars. Own shapes and voices: `bForm` and `VOICES` in `src/tables.inc`.

## Files

| | |
|---|---|
| `src/intro.asm` | memory, threads, start, main loop |
| `src/pe.inc`, `data.inc`, `tables.inc` | header, constants, shapes and voices |
| `src/shape.inc` | position of the blocks |
| `src/trace.inc` | rays, letters, glow |
| `src/synth.inc` | music |
| `src/song.inc`, `songvars.inc` | with `-DSONG`: FLAC decoder, beat finder, their memory |
| `src/imports.inc` | functions of Windows |
| `src/test.inc`, `testvars.inc` | test program only |

## Measured

Wine 9.0, Xeon 2.3 GHz, 4 virtual cores, other programs running.

| | 1920x1080 | 1080x1920 |
|---|---:|---:|
| Letters | 160x55 | 90x97 |
| Processor time per picture, all threads together | 12.4 ms | 12.9 ms |
| Processor time, heaviest part (tunnel) | 15 ms | |

With your own song:

| | |
|---|---:|
| FLAC decoder against the MD5 or the known samples of 72 files (8 to 24 bits, 1 to 8 channels, all block types) | all samples equal |
| 36,000 broken FLAC files | no crash |
| Decoder, 309 s of 24-bit stereo, processor time | 0.21 s |
| From the start of the program to the music, same song, already in the memory of the system, busy machine | 1 s |
| 97 songs with a steady tempo: tempo found (or its half or double) | 97 |
| beat found | 82 |
| first beat of a bar found | 68 |

Windows Server 2025, every push ([`build-asm.yml`](.github/workflows/build-asm.yml)): build, pictures, music, full screen, end. `artscii-song.exe`: only built there.

Not tested: a real graphics or sound card, AMD processors, virus scanners, how the music sounds.

[64k rules](docs/64K.md). Licence: MIT. Other versions: [assembler + C](../../tree/realtime-asm-c), [C#](../../tree/realtime-csharp). Films: [main](../../tree/main).
