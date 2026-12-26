# artscii, real time: assembler only

`artscii.exe`: 5,632 bytes, not packed. 88 seconds of picture and drum & bass, computed while it runs.

`artscii-song.exe`: 12,288 bytes, not packed. Plays your FLAC, MP3 or WAV file; the song leads the show.

![1920x1080](docs/wide.jpg)

![1080x1920](docs/upright.jpg)

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit |
| Processor | AVX2 and FMA; with your own song also BMI2, LZCNT, MOVBE (every Intel and AMD processor with AVX2). No check: without them the program closes |
| Memory | own track 118 MB; a song of 5 minutes 190 MB (1920x1080, Wine included). Reserved: 1,217 MB with your own song |

## Build

[NASM](https://www.nasm.us) 2.16 or newer. Windows: `winget install NASM.NASM`, then open a new terminal. Ubuntu, Debian:

```bash
sudo apt install git nasm
```
```bash
git clone -b realtime-asm https://github.com/hack-fo/artscii.git && cd artscii
```

| Program | |
|---|---|
| Own track | `nasm -f bin -I src/ -o artscii.exe src/intro.asm` |
| Your own song | `nasm -f bin -DSONG -I src/ -o artscii-song.exe src/intro.asm` |

The same line gives the same file every time, byte for byte.

## Switches

For NASM, all for both programs except `PLAN`:

| | | Bytes: own track | Your own song |
|---|---|---:|---:|
| `-DSONG` | your own song in place of the own track | | 12,288 |
| `-DPLAN='"plan.inc"'` | with `-DSONG`: shapes, lengths and colours from this list, not from the song | | 12,288 |
| `-DSIGN="'your text'"` | small line at the bottom right, ASCII, up to 87 characters | 6,144 | 12,800 |
| `-DTITLE="'LINE 1\|LINE 2'"` | large words in the first four seconds, ASCII, `\|` starts a new line | 6,656 | 13,312 |
| `-DTEST` | test program with the switches below | 16,896 | 25,088 |

Without `SIGN` and `TITLE` there is no text in the picture.

| Test program | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file; may be repeated |
| `--size WxH` | for example `1080x1920` |
| `--film FROM FPS COUNT FILE` | raw pictures one after the other, 32 bits a dot |
| `--bench [SECONDS]` | time per picture |
| `--scene 0..7` | with `--bench`: only this scene |
| `--wav FILE.wav` | music into a file |
| `--window` | window instead of full screen |
| `--say` | with `-DSONG`: tempo, first bar line, list of shapes, time of each step |
| `--notes FILE` | with `-DSONG`: what was heard, 64 bytes for each 1/100 s (see `src/hear.inc`) |
| `--pcm FILE` | with `-DSONG`, FLAC only: the unpacked samples, left and right in turn, 32 bits each |

## Run

```
artscii.exe
```
```
artscii-song.exe FILE [START [BPM [BEAT]]]
```

| | | Nothing or 0 |
|---|---|---|
| `FILE` | FLAC, MP3 or WAV, told apart by the content. Or drop the file on the program | `song.flac` in the folder the program is started in |
| `START` | second of the song to begin with | its beginning |
| `BPM` | beats a minute, 45 to 360 | found, 90 to 180 |
| `BEAT` | second at which a bar begins | found |

```
artscii-song.exe "my song.mp3"
artscii-song.exe "my song.flac" 60 174 88.3
```

Any screen size, wide or upright. Ends with the music, or with Esc, Alt+F4 or Close in the task bar. Own track: black until the music is computed (4.6 to 5 s on the machine below). Linux: `wine explorer /desktop=demo,1920x1080 artscii.exe`

| The song | The show |
|---|---|
| changes: two bars against the two before | next shape. 8 to 32 bars each, at most 64 s, multiples of 8 preferred |
| strongest drop | the cube turns during the 8 bars or more before it and is whole on it. No drop: whole at the end |
| part louder than the average | knot, tunnel, spikes |
| part softer than the average | whirl of cubes, columns, tower |
| total loudness | order and colours |
| loudness now | speed of all movement |
| kick | light runs along rope, tower, columns, tunnel; the spikes grow |
| snare | the cubes spring apart; a ring runs over the floor |
| bass | the blocks move apart |
| kick or snare | one turn of the cube; rope, tower, columns: a jerk |
| no steady beat | everything half as fast |

Your own plan, [`src/plan.inc`](src/plan.inc): shape, bars, colours. After the last line it begins again.

```
ACT     SPIKES, 24, PINK+16*VIOLET
```
```bash
nasm -f bin -DSONG -DPLAN='"plan.inc"' -I src/ -o artscii-song.exe src/intro.asm
```

The own track: 174 beats a minute, 64 bars. Shapes: `bForm` in `src/tables.inc`; voices: `VOICES` in `src/band.inc`.

## Limits

| | |
|---|---|
| FLAC | up to 24 bits |
| MP3 | MPEG 1, 2 and 2.5 layer III, 8 to 320 kbit/s, constant or variable. Silence added by the encoder is cut off |
| WAV | 8, 16, 24, 32 bits, float |
| All others, MP3 with a free bit rate, less than 8,000 samples a second | a message |
| Channels | of more than two the first two |
| Length | 76 min at 44.1 kHz; file up to 256 MB. The rest is not played |
| Tempo | one for the whole song; bars of four beats |
| Sound | played with 16 bits a sample; more are cut off |
| Broken file | FLAC plays up to the break, MP3 goes on behind it; checksums are not looked at |
| Size of the program | at most 65,536 bytes: [64k rules](docs/64K.md) |

## Bytes

| | Own track | Your own song |
|---|---:|---:|
| Header, with voices and notes or the numbers of the ears in it | 512 | 512 |
| Windows: 17 or 22 functions from 5 DLLs | 570 | 678 |
| Numbers, colours, table of the shapes | 355 | 333 |
| Shapes, movement, camera, light | 2,024 | 1,929 |
| Rays, colours, choice of letter, dots | 1,045 | 1,045 |
| Glow | 74 | 74 |
| Start: window, font, tables | 451 | 429 |
| Main loop | 164 | 179 |
| Threads | 112 | 112 |
| Voices | 259 | |
| Echo, limiter, 16 bit | 62 | |
| Command line, reading the file, message | | 240 |
| WAV, which kind of file | | 285 |
| FLAC | | 819 |
| MP3: Huffman codes, bands, other small tables of the standard, packed | | 716 |
| MP3: unpacking them, making all other tables | | 799 |
| MP3: finding frames, their heads and bits | | 615 |
| MP3: loudness, Huffman codes | | 863 |
| MP3: left and right | | 227 |
| MP3: filters, 16 bit | | 410 |
| Ears: loudness of eight bands | | 281 |
| Ears: tempo 162, steady or not 40 | | 202 |
| Ears: first beat of the bar | | 282 |
| Ears: kick and snare | | 167 |
| Ears: helpers | | 68 |
| Lead: where the song changes, strongest drop | | 137 |
| Lead: length of the acts | | 94 |
| Lead: shapes and colours | | 166 |
| Lead: when the cube is whole | | 60 |
| Lead: bars to places in the song | | 89 |
| Lead: act, strokes and bass for every picture | | 287 |
| Wave header, start of the sound | | 159 |
| Fill up to a multiple of 512 | 4 | 31 |
| **Sum** | **5,632** | **12,288** |

The song is not in the program.

## How it works

| Picture | |
|---|---|
| `curve` | all shapes are one formula: a circle whose centre runs along another circle. 18 numbers a shape |
| `build` | 125 blocks; each is computed in the last and the next shape and mixed. Colours are not mixed, they change |
| `place` | what a shape adds to `curve`: strands, columns, tunnel, spikes. Cube: one turn of a layer per beat, undone from the last to the first: it ends solved |
| `strip` | 4x4 rays a letter, eight at a time (AVX2) |
| `.cull` | list of the blocks that touch a pair of letters |
| `emit` | light, colours of the six sides. Every block has a darker twin below the floor: the mirror |
| `.room` | the room is one more block, seen from inside; its lines are the edges of many squares |
| `.look` | letter with the closest ink in 4x4 fields (`vpsadbw`); 41 letters, from the space to the H |
| `kHalo` | black rim: a letter gets dark where the last picture had something nearer around it |
| `blur`, `.dot` | glow: each letter takes 72 % from its neighbour, right, left, down, up |
| `bump` | 1 / (1 + x^4): every fade, picture and sound |

| Own track | |
|---|---|
| `synth` | eight voices, one formula: a sine bent by a second sine and by noise |
| `since` | time since the last hit, used by sound and picture |

| Reading the song | |
|---|---|
| `look` | 57 bits from any place in the file. FLAC and MP3 read through it |
| `rice` | FLAC, one difference: zeros counted with `lzcnt`, low bits cut out of the same 57 |
| `bRows` | FLAC, the four fixed predictors, written as weights: the reader for the file's own weights reads them, too |
| `.raw` | FLAC, constant and plain blocks run through the same loop as all others |
| `number` | MP3 tables packed as questions "is it this one?" for an adaptive arithmetic coder. `tools/mp3data.py` writes them |
| `.leaf` | MP3, 20 Huffman trees, all codes of 19 bits: one look finds the code. 11 bits first, all 19 only for a longer one: stays in the cache |
| `LINES` | MP3, how the scales are written: MPEG 1 is read with the table of MPEG 2 |
| `.power`, `.turn` | MP3, n^(4/3), 2^(n/4), sines: worked out at the start |
| `bWin` | MP3, the 512 numbers of the window are ten cosines |
| `mix` | MP3, numbers times a matrix: used by both filters |

| Hearing it, before it plays | |
|---|---|
| `%%wave` | eight filters, each half as fast as the one before. What one lets through and the next does not is a band |
| `%%loud` | 100 notes a second: loudness of each band against its average, as a running sum. The bits of a float serve as its logarithm |
| `turn` | how much louder it becomes: three sums, three subtractions, whatever the length |
| `%%tempo` | 2,700 tempos from 90 to 180. For each: attacks x triangle waves of 1, 2, 4, 8 times the beat; the largest sum wins |
| `%%fold` | all bars on top of each other: loudness of the bands at 128 places |
| `%%place` | first beat: the place where the bar resembles `bBar` most and most bass comes in. `bBar`: 16 steps x 8 bands x 4 bits, fitted on 1,088 published pieces |
| `%%beat` | stroke: nearly as strong as the strongest of the last second; at least 0.34 s after the last of its kind. Snare only on beats 2 and 4 |

| Leading the show | |
|---|---|
| `%%bar` | what a cut is worth at each bar; strongest drop: bass that comes in x loudness from there on |
| `%%cut` | best row of acts, computed from the end back. Always a cut at the drop and 8 bars before it |
| `%%act` | shapes: one of three loud or three calm ones, each list in turn |
| `%%whole` | the cube runs backward from the stroke on which it has to be whole |
| `LEAD_TIME` | for every picture: act, turn, kick, snare, bass, clock |

| Small | |
|---|---|
| Header | written by hand; its spare 128 bytes hold voices and notes, or the numbers of the ears |
| Addresses | program at 400000h: pointers of 32 bits. Variables, numbers and functions within 128 bytes of a register |
| Numbers | those used by eight rays at once are stored once and spread at the start |

## Files

| | |
|---|---|
| `src/intro.asm` | memory, threads, start, main loop |
| `src/pe.inc`, `imports.inc` | header, functions of Windows |
| `src/data.inc`, `tables.inc` | numbers, colours, shapes |
| `src/shape.inc` | position, light and colours of the blocks |
| `src/trace.inc` | rays, letters, glow |
| `src/synth.inc`, `band.inc` | own track: sound, voices and notes |
| `src/song.inc`, `songvars.inc` | command line, FLAC, start of the sound; memory |
| `src/wav.inc` | which kind of file, WAV |
| `src/mp3.inc`, `mp3data.inc` | MP3, its packed tables |
| `src/hear.inc`, `ears.inc` | ears, their numbers |
| `src/lead.inc`, `plan.inc` | lead, example of an own plan |
| `src/title.inc` | with `-DTITLE`: large words |
| `src/test.inc`, `testvars.inc` | test program only |
| `tools/mp3data.py` | makes `mp3data.inc`; not needed to build |
| `tools/flac.py` | WAV to FLAC, for the test on Windows |

## Measured

Wine 9.0, Xeon 2.3 GHz, 4 virtual cores, other programs running. Real Windows: only what the last table lists.

| Picture | 1920x1080 | 1080x1920 |
|---|---:|---:|
| Letters | 160x55 | 90x97 |
| Processor time per picture, all threads together | 8.9 ms | 9.1 ms |
| Same, heaviest scene (tunnel) | 12.7 ms | 12.6 ms |
| Whole-picture flashes in the worst second, own track, 60 pictures a second (allowed: 3) | 2 | 2 |
| Same, 8 songs, 25 min, 360x640 | | 3 |
| 1, 2 or 4 threads | same pictures | |

| Start to the first sound | |
|---|---:|
| Own track | 4.6 to 5 s |
| FLAC, 309 s of 24 bits | 0.5 s |
| MP3, 188 s | 0.6 s |
| WAV, 88 s | 0.2 s |

| Decoders | |
|---|---:|
| FLAC, 68 files (8 to 24 bits, 1 to 8 channels, all kinds of blocks) | all samples equal |
| MP3 against ffmpeg, 241 files (all rates and kinds, 121 songs) | same length; at most 1 of 32,768 apart |
| of these: ffmpeg further apart, libmpg123 at most 1 | 3 |
| 360 MP3 files without their beginning, against the C version | at most 2 of 32,768 apart |
| WAV against ffmpeg, 20 files (8 to 32 bits, float, 1 to 6 channels) | at most 1 of 32,768 apart |
| 65,000 broken FLAC, MP3 and WAV files | no crash, no hang |
| 15 odd files (1 sample, silence, noise, 1 to 192,000 Hz) x 13 sets of numbers | no crash |
| Played sound against the decoded song, one FLAC, MP3, WAV each | sample for sample the same |
| Processor time: FLAC 309 s, MP3 188 s, MP3 60 min | 0.17 s, 0.4 s, 6.7 s |

Ears and lead against 136 pieces whose truth is known (64 real, 72 made, 10 s to 60 min). None of them was used to fit `bBar`; the thresholds were set by hand on them.

| Right | |
|---|---:|
| Tempo | 92 of 125 |
| Tempo, or half or double | 111 of 125 |
| Beat, or every second one | 81 of 125 |
| First beat of the bar | 55 of 123 |
| Drop, within half a bar, where one was found | 32 of 40 |
| Borders that are borders in the truth, too (made pieces) | 79 % |
| Borders of the truth that were found (made pieces) | 62 % |
| Last three seconds of all pieces | no crash |

| Test on real Windows (GitHub, `windows-latest`), every push ([`build-asm.yml`](.github/workflows/build-asm.yml)): pictures, WAV, FLAC, full screen, end. MP3 not: no encoder there | yes |
|---|---|
| Build | all four programs, twice, same bytes |
| Own track | pictures, music, times; full screen, closes |
| Your own song: own track as WAV and FLAC, as MP3 if ffmpeg is there | plan, picture; full screen, closes from the task bar |

Not tested: a real graphics or sound card, AMD processors, virus scanners, how the music sounds.

Licence: MIT. Other versions: [assembler + C](../../tree/realtime-asm-c), [C#](../../tree/realtime-csharp). Films: [main](../../tree/main).
