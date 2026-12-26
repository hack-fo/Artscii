# artscii, real time: assembler only

`artscii.exe`: 4,608 bytes, not packed. 88 seconds of picture and drum & bass, computed while it runs.

![1920x1080](docs/wide.jpg)

![1080x1920](docs/upright.jpg)

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit |
| Processor | AVX2 and FMA. No check: without them the program closes |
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

With test switches:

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

## Run

Start `artscii.exe`. Black until the music is computed (about 6 s of processor time, shared by all cores). Any screen size, wide or upright. Ends after 88 s, or with Esc or Alt+F4.

Linux: `wine explorer /desktop=demo,1920x1080 artscii.exe`

## Bytes

| | |
|---|---:|
| Header, with 31 constants in its empty places | 512 |
| Windows: 17 functions from 5 DLLs | 570 |
| Data: shapes 96, voices and notes 108, other 51 | 255 |
| Shapes, movement, camera, light | 1,080 |
| Rays, choice of letter, dots | 859 |
| Glow | 74 |
| Start: window, font, tables | 457 |
| Main loop | 146 |
| Voices | 253 |
| Echo, limiter, 16 bit | 62 |
| Threads | 112 |
| Fill up to a multiple of 512 | 228 |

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

174 beats a minute, 64 bars. Own shapes and voices: `bForm` and `VOICES` in `src/tables.inc`.

## Files

| | |
|---|---|
| `src/intro.asm` | memory, threads, start, main loop |
| `src/pe.inc`, `data.inc`, `tables.inc` | header, constants, shapes and voices |
| `src/shape.inc` | position of the blocks |
| `src/trace.inc` | rays, letters, glow |
| `src/synth.inc` | music |
| `src/imports.inc` | functions of Windows |
| `src/test.inc`, `testvars.inc` | test program only |

## Measured

Wine 9.0, Xeon 2.3 GHz, 4 virtual cores, other programs running.

| | 1920x1080 | 1080x1920 |
|---|---:|---:|
| Letters | 160x55 | 90x97 |
| Processor time per picture, all threads together | 12.4 ms | 12.9 ms |
| Processor time, heaviest part (tunnel) | 15 ms | |

Not tested: real Windows, AMD processors, virus scanners, how the music sounds.

[64k rules](docs/64K.md). Licence: MIT. Other versions: [assembler + C](../../tree/realtime-asm-c), [C#](../../tree/realtime-csharp). Films: [main](../../tree/main).
