# artscii, real time: assembler only

`artscii.exe`: 5,632 bytes, not packed. 88 seconds of picture and drum & bass, computed while it runs.

`artscii-song.exe`: 14,336 bytes, not packed. Plays your FLAC, MP3 or WAV file; the song leads the show. Every song gets shapes, colours and a room of its own; the same file always gets the same show.

![1920x1080](docs/wide.jpg)

![1080x1920](docs/upright.jpg)

## Recordings

`artscii-song.exe` of 27 December 2026, before every song had shapes and colours of its own, running live with the whole song, 30 seconds each, 1080x1920, 60 pictures a second. Picture and sound were recorded in Wine 9 while the program ran, then lined up: the stand-in sound card was up to 0.05 s late. The letters are those of Wine's font; on Windows it is Consolas.

| File | Song | Part |
|---|---|---|
| [`and_you_thought`](demo/asm_and_you_thought.mp4) | Bare Up - And You Thought | 3:04.5 to 3:34.5 |
| [`fuck_my_computer`](demo/asm_fuck_my_computer.mp4) | Ninajirachi - Fuck My Computer (Frost Children Remix) | 2:04.1 to 2:34.1 |
| [`if_you_come_down`](demo/asm_if_you_come_down.mp4) | Ilya Gadaev, It Alone, safetypleace - If you come down | 2:16 to 2:46 |

The music belongs to its artists; the MIT licence is for the code.

## Needs

| | |
|---|---|
| System | Windows 10/11 64-bit |
| Processor | AVX2 and FMA; with your own song also BMI2, LZCNT, MOVBE (every Intel and AMD processor with AVX2). No check: without them the program closes |
| Memory | own track 118 MB; a song of 5 minutes 190 MB (1920x1080, Wine included). Reserved: 1,217 MB with your own song |

## Build

[NASM](https://www.nasm.us) 2.16 or newer. Tested: 2.16.01, 2.16.03, 3.01 and 3.02 on Linux, 3.02 on Windows Server 2025.

Windows, Command Prompt:

```bat
winget install Git.Git
winget install NASM.NASM
```

Then in a new Command Prompt (NASM does not add itself to the path):

```bat
set "PATH=%PATH%;%ProgramFiles%\NASM;%LocalAppData%\bin\NASM"
git clone --depth 1 -b realtime-asm https://github.com/hack-fo/artscii.git
cd artscii
```

Ubuntu, Debian:

```bash
sudo apt install git nasm
git clone --depth 1 -b realtime-asm https://github.com/hack-fo/artscii.git
cd artscii
```

| Program | |
|---|---|
| Own track | `nasm -f bin -I src/ -o artscii.exe src/intro.asm` |
| Your own song | `nasm -f bin -DSONG -I src/ -o artscii-song.exe src/intro.asm` |

The same line and the same NASM give the same file every time, byte for byte. Between the four NASM versions at most 2 bytes differ: another way to write the same instruction.

## Switches

For NASM, all for both programs except `PLAN`:

| | | Bytes: own track | Your own song |
|---|---|---:|---:|
| `-DSONG` | your own song in place of the own track | | 14,336 |
| `-DPLAN="'plan.inc'"` | with `-DSONG`: shapes, lengths and colours from this list, not from the song. A wrong name or number, a word alone, no `ACT`, no such file, a folder: NASM stops | | 14,336 |
| `-DSIGN="'your text'"` | small line at the bottom right, ASCII, up to 87 characters | 6,144 | 14,336 |
| `-DTITLE="'LINE 1\|LINE 2'"` | large words in the first four seconds, ASCII, `\|` starts a new line | 6,656 | 14,848 |
| `-DTEST` | test program with the switches below | 16,896 | 25,088 |

Without `SIGN` and `TITLE` there is no text in the picture.

| Test program | |
|---|---|
| `--shot SECOND FILE.bmp` | one picture into a file; may be repeated |
| `--size WxH` | for example `1080x1920`; from 640x360 |
| `--film FROM FPS COUNT FILE` | raw pictures one after the other, 32 bits a dot |
| `--bench [SECONDS]` | time per picture |
| `--scene 0..7` | with `--bench`: only this scene |
| `--wav FILE.wav` | music into a file |
| `--window` | window instead of full screen |
| `--say` | with `-DSONG`: tempo, first bar line, the 32 numbers of the song, list of shapes, time of each step |
| `--mine 0..255` | with `-DSONG`: all numbers of the shapes that belong to the song are this one; 0 and 255: the ends of their ranges |
| `--notes FILE` | with `-DSONG`: what was heard, 64 bytes for each 1/100 s (see `src/hear.inc`) |
| `--pcm FILE` | with `-DSONG`, FLAC only: the unpacked samples, left and right in turn, 32 bits each |

`--shot`, `--film`, `--bench`, `--wav`, `--pcm`: the program ends after it. `--say`, `--notes`, `--window`: the show goes on.

## Run

```
artscii.exe
```
```
artscii-song.exe FILE [START [BPM [BEAT]]]
```

| | | Nothing or 0 |
|---|---|---|
| `FILE` | FLAC, MP3 or WAV, told apart by the content. Or drop the file on the program. Name: only letters of the Windows code page | `song.flac` in the folder the program is started in |
| `START` | second of the song to begin with; `88.3` or `88,3` | its beginning |
| `BPM` | beats a minute, 45 to 360 | found, 90 to 180 |
| `BEAT` | second at which a bar begins | found |

```
artscii-song.exe "my song.mp3"
artscii-song.exe "my song.flac" 60 174 88.3
```

Any screen size, wide or upright. Ends with the music, or with Esc, Alt+F4 or Close in the task bar. No picture until the music is computed or the song is read: see [Measured](#measured). Linux: `wine explorer /desktop=demo,1920x1080 artscii.exe`

| The song | The show |
|---|---|
| changes: two bars against the two before; bass that comes in counts three times | next shape, 8 to 32 bars each, at most 64 s, multiples of 8 preferred. It comes together in the bar before |
| strongest drop | the cube turns during the 8 bars or more before it and is whole on it. No drop: whole at the end |
| part louder than the average | knot, tunnel, spikes: 16 kinds |
| part softer than the average | whirl of cubes, columns, tower: 16 kinds |
| length, tempo, loudness of the bands | the song's own numbers: see below |
| loudness now | speed of all movement |
| kick | light runs along rope, tower, columns, tunnel; the spikes grow |
| snare | the shape springs open, up to 12 %; a ring runs over the floor |
| bass, against the 1.6 s around it | the shape opens |
| kick or snare | one turn of the cube; rope, tower, columns: a jerk |
| no steady beat | everything half as fast |

What belongs to one song alone. 32 numbers of 0 to 255, `MINE`. Length in steps of 0.16 s, two bars in steps of 0.01 s and the loudness of six bands against the lowest one in steps of 6 dB make them (`%%step`, `%%luck`); what is measured replaces some. The steps are that wide so that FLAC and MP3 of one song get the same: see [Measured](#measured).

| | From | Changes |
|---|---|---|
| Which kinds | those steps | one loud and one calm kind come in every second act of their sort, the next ones in every fourth, eighth.. |
| Cube | those steps | 3, 4 or 5 blocks along an edge, or 3 and tilted |
| Colours | those steps | six colours: place and step on a way from turquoise over blue, violet, pink, orange to yellow. They cover 38 to 77 % of it. An act has two of them; tunnels and columns two that are close to each other |
| Stripes | those steps, kind | which blocks have the two colours the other way round |
| Room | those steps | 0 to 12 squares along each axis |
| Way round of the camera, how blocks fly to the next shape | those steps | |
| Letters | those steps | 15, 25, 32 or 40: what is full is made of `&`, `0`, `@` or `B` |
| How often a rope or tower goes round, how far the arms of the columns bend | those steps | |
| Radius of the shape | loud and soft parts far apart | larger |
| Radius of its second circle, width of the blocks | bass | larger |
| Height, depth of the blocks | the two bands above it | larger |
| How fast a rope, tower or tunnel runs; tilt | hits a second | more |
| Camera: distance, height, how fast it goes round | voice, treble, high treble | more |
| Twist, tilt, distance and height of the camera, its sway | bar the act begins with, added to the song's number | other ones in each act |

Shapes: `bForm` in [`src/forms.inc`](src/forms.inc), 36 kinds. For each of 16 numbers the least, and what the song adds at most.

Your own plan, [`src/plan.inc`](src/plan.inc): shape, bars, colours. After the last line it begins again, unless less than a bar is left. A name: the song says which kind of it. `KIND+0` to `KIND+35`: always this line of `bForm`. Colours by name, or those of the song: `FIRST`, `SECOND`, `THIRD`.

```
ACT     SPIKES, 24, PINK+16*VIOLET
ACT     KIND+3, 16, FIRST+16*SECOND
```
```
nasm -f bin -DSONG -DPLAN="'plan.inc'" -I src/ -o artscii-song.exe src/intro.asm
```

The own track: 174 beats a minute, 64 bars. Shapes: `bForm` in `src/tables.inc`; voices: `VOICES` in `src/band.inc`.

## Limits

| | |
|---|---|
| FLAC | up to 24 bits |
| MP3 | MPEG 1, 2 and 2.5 layer III, 8 to 320 kbit/s, constant or variable. Silence added by the encoder is cut off |
| WAV | 8 to 32 bits, float of 32 bits |
| All others, MP3 with a free bit rate, less than 8,000 samples a second, `START` behind the end | a message |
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
| Numbers, colours, table of the shapes | 355 | 1,432 |
| Shapes, movement, camera, light | 2,026 | 2,155 |
| Rays, colours, choice of letter, dots | 1,045 | 1,100 |
| Glow | 74 | 74 |
| Start: window, font, tables | 441 | 419 |
| Main loop, messages | 162 | 184 |
| Threads | 111 | 111 |
| Voices | 266 | |
| Echo, limiter, 16 bit | 62 | |
| Command line, reading the file, message | | 256 |
| WAV, which kind of file | | 291 |
| FLAC | | 819 |
| MP3: Huffman codes, bands, other small tables of the standard, packed | | 716 |
| MP3: unpacking them, making all other tables | | 799 |
| MP3: finding frames, their heads and bits | | 615 |
| MP3: loudness, Huffman codes | | 863 |
| MP3: left and right | | 227 |
| MP3: filters, 16 bit | | 410 |
| Ears: loudness of eight bands | | 288 |
| Ears: tempo 162, steady or not 40 | | 202 |
| Ears: first beat of the bar | | 282 |
| Ears: kick and snare | | 166 |
| Ears: helpers | | 68 |
| Lead: numbers of the song, its colours, room, letters | | 422 |
| Lead: where the song changes, strongest drop | | 146 |
| Lead: length of the acts | | 94 |
| Lead: shapes and colours of the acts | | 192 |
| Lead: numbers of one shape | | 153 |
| Lead: when the cube is whole | | 60 |
| Lead: bars to places in the song | | 85 |
| Lead: act, strokes, bass and snare for every picture | | 323 |
| Wave header, start of the sound | | 159 |
| Fill up to a multiple of 512 | 8 | 35 |
| **Sum** | **5,632** | **14,336** |

The song is not in the program.

## How it works

| Picture | |
|---|---|
| `curve` | all shapes are one formula: a circle whose centre runs along another circle. 18 numbers a shape; your own song: 16, and 16 for what the song adds |
| `build` | 125 blocks; each is computed in the last and the next shape and mixed. Colours are not mixed, they change |
| `place` | what a shape adds to `curve`: strands, columns, tunnel, spikes. Cube: one turn of a layer per beat, undone from the last to the first: it ends solved |
| `strip` | 4x4 rays a letter, eight at a time (AVX2) |
| `.cull` | list of the blocks that touch a pair of letters. Your own song: nearest first; behind what all eight rays have met nothing more is looked at |
| `emit` | light, colours of the six sides. Every block has a darker twin below the floor: the mirror |
| `.room` | the room is one more block, seen from inside; its lines are the edges of many squares |
| `.look` | letter with the closest ink in 4x4 fields (`vpsadbw`); 41 letters, from the space to the H |
| `kNear` | your own song: a colour that is too bright gets less of red, green and blue alike. It stays a colour: no white |
| `cWall` | your own song: dark walls and lines of the room get less green: orange turns to red there, not to brown |
| `cRing` | your own song: light walls of a tunnel, less green, too: they fill the picture and would flicker |
| `kHalo` | black rim: a letter gets dark where the last picture had something nearer around it. Your own song: less while a tunnel forms or breaks up |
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
| `%%bar` | what a cut is worth at each bar: change + 2 x bass that comes in; strongest drop: bass that comes in x loudness from there on |
| `%%cut` | best row of acts, computed from the end back. Always a cut at the drop and 8 bars before it |
| `%%step`, `%%luck` | the numbers of the song |
| `RELATED` | kinds that get two colours close to each other |
| `%%act` | shapes: how often 2 divides the number of the loud (calm) act says which of the song's loud (calm) kinds |
| `form` | the numbers of one shape: least + span x number of the song |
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
| `src/data.inc`, `tables.inc` | numbers, colours, shapes of the own track |
| `src/forms.inc` | shapes for your own song |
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
| Processor time per picture, one thread, own track, without Wine | 6.4 ms | 5.7 ms |
| Same, heaviest scene (tunnel) | 12.2 ms | 10.9 ms |
| 1, 2 or 4 threads | same pictures | |

| Flashes of the whole picture in the worst second, 28 / 112 fields (allowed: 3) | 1920x1080 | 1080x1920 | 960x540 | 540x960 |
|---|---:|---:|---:|---:|
| Own track | 3 / 3 | 3 / 2 | 1 / 1 | 1 / 0 |
| Single pictures darker than 0.6 of both neighbours, all of these | 0 | 0 | 0 | 0 |

Flashes: linear light, 60 pictures a second, at multiples of 1/60 s; a rise of 0.1 or more in a quarter of the fields. Wide pictures: fields 4x7 and 7x4, 8x14 and 14x8, the larger count. What only moves does not count. Single dark pictures: only where the next one has 0.03 of full light or more.

A rise that lasts longer than 1/15 s can count twice. Own track, 28 fields, second from 66.4 s: 4 at 1280x720 and 1366x768; with all pictures 5 to 8.5 ms later also at 1600x900, 1920x1080, 1920x1200 and 2560x1440. The light rises twice in it.

| Your own song: flashes in the worst second, 28 / 112 fields (allowed: 3) | |
|---|---:|
| 3 whole songs, 360x640 | 1 / 1 |
| 1 whole song, 640x360 | 2 / 1 |
| 10 songs, the 60 s with the most kicks and snares, 360x640 | 1 / 0 |
| 32 kinds of shapes, six bars each, turquoise + blue, yellow + orange, violet + pink, 360x640 | 2 / 1 |
| 2 songs, 40 s each, 1080x1920 | 1 / 1 |
| 1 song, 40 s, 1920x1080 | 2 / 1 |

| Your own song: processor time per picture, one thread, without Wine | Average | Worst |
|---|---:|---:|
| 3 whole songs, 1080x1920 | 5.2 to 6.1 ms | 10.6 ms |
| 1 whole song, 1920x1080 | 6.3 ms | 9.7 ms |
| Each of the 36 kinds of shapes, 1080x1920 | 4.5 to 7.3 ms | 7.9 ms |

| Your own song: 136 pieces, 10 s to 60 min | |
|---|---:|
| Different shows | 136 |
| Pairs of songs with no kind of shape in common | 57 % |
| Pairs with half of the kinds or more in common | 1 % |

| The same show (shapes and bars) from another file of the same song | Of 58 songs |
|---|---:|
| WAV made from it | 57 |
| MP3, 320 kbit/s | 55 |
| MP3, 192 kbit/s | 53 |
| MP3, 128 kbit/s | 51 |

| Start to the first sound | |
|---|---:|
| Own track | 4.6 to 5 s |
| FLAC, 309 s of 24 bits | 0.5 s |
| MP3, 188 s | 0.6 s |
| WAV, 88 s | 0.2 s |
| MP3, 60 min | 7 to 10 s |
| Esc while the own track is computed: until it ends | 0.1 to 0.7 s |

| Decoders | |
|---|---:|
| FLAC, 68 files (8 to 24 bits, 1 to 8 channels, all kinds of blocks) | all samples equal |
| MP3 against ffmpeg, 241 files (all rates and kinds, 121 songs) | same length; at most 1 of 32,768 apart |
| of these: ffmpeg further apart, libmpg123 at most 1 | 3 |
| 360 MP3 files without their beginning, against the C version | at most 2 of 32,768 apart |
| WAV against ffmpeg, 20 files (8 to 32 bits, float, 1 to 6 channels) | at most 1 of 32,768 apart |
| WAV of 12 and 20 bits, without a length, with a wrong one, 0 to 4,294,967,295 Hz | all samples equal |
| 65,000 broken FLAC, MP3 and WAV files, decoders only | no crash, no hang |
| 8,000 broken files with odd numbers, whole song program of 27 December (12,288 bytes), forbidden pages between its arrays | no crash, no hang |
| 122 odd files (1 sample, silence, noise, 0 to 4,294,967,295 Hz, other formats) | no crash |
| The 136 pieces below, 8 pictures each | no crash |
| Played sound against the decoded song, one FLAC, MP3, WAV each | sample for sample the same |
| Processor time: FLAC 309 s, MP3 188 s, MP3 60 min | 0.17 s, 0.4 s, 6.7 s |

Ears and lead against pieces whose truth is known. Known: 136 (64 real, 72 made, 10 s to 60 min); the thresholds were set by hand on them, `bBar` was fitted on others. Unseen: 57 songs, 52 of them with a beat.

| Right | Known | Unseen |
|---|---:|---:|
| Tempo | 92 of 125 | 40 of 52 |
| Tempo, or half or double | 111 of 125 | 43 of 52 |
| Beat, or every second one | 83 of 125 | 28 of 52 |
| First beat of the bar | 57 of 123 | 22 of 52 |
| Club music only: tempo | 58 of 63 | 22 of 22 |
| Club music only: beat, or every second one | 58 of 63 | 21 of 22 |
| Club music only: first beat of the bar | 49 of 61 | 17 of 22 |
| Drop, within half a bar, where a steady beat was found | 32 of 40 | 6 of 14 |
| Borders that are borders in the truth, too, where a steady beat was found | 78 % | 78 % * |
| Borders of the truth that were found, where a steady beat was found | 67 % | 61 % * |

\* before the last change of the cuts, not measured again.

| Test on real Windows (GitHub, `windows-latest`), every push ([`build-asm.yml`](.github/workflows/build-asm.yml)): pictures, WAV, FLAC, full screen, end. MP3 not: no encoder there | yes |
| There, processor without AVX-512 (AMD EPYC 7763), own song: 1080x1920, 1024x768, 1920x1080, 20 times each | always the same picture |
|---|---|
| Build | all four programs, twice, same bytes |
| Own track | pictures, music, times; full screen, closes |
| Your own song: own track as WAV and FLAC | plan, picture; full screen, closes from the task bar |

Not tested: a real graphics or sound card, AMD processors, virus scanners, how the music sounds.

Licence: MIT. Other versions: [assembler + C](../../tree/realtime-asm-c), [C#](../../tree/realtime-csharp). Films: [main](../../tree/main).
