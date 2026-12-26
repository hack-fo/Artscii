# How the program hears a song

`src/Listen.cs` reads the whole song before the show plays it. `src/Song.cs` turns the result into bars and levels for the scenes.

| In | Out (`Heard`) |
|---|---|
| samples, left and right, 8 kHz and more, more than 1 s | time of every beat, its place in the bar |
| | time of every bar, 4/4 or 3/4 |
| | parts: calm, middle, build-up, full, drop; how strong; which one is the high point |
| | every 10 ms: loudness of bass, body, air, lead; kick; snare |
| | how sure: beat 0..1, bar 0..1 |

See what it hears: `artscii --listen SONG` (Linux build, or Windows with `PACK=0`).

| JSON | |
|---|---|
| `beats`, `bars`, `parts` | seconds: every beat, first beat of every bar, beginning of every part |
| `drops` | seconds, the strongest first |
| `sure` | `beat`, `bar`: .5 and more = the show builds on them |
| `ms` | time it took, without decoding |

## Rate

The song is heard at the rate of the file, before it is changed to the rate of the sound card. Same file, same show, on every computer.

| Rate of the file | Window of the Fourier transform |
|---|---|
| up to 11,264 Hz | 512 samples |
| up to 22,528 Hz | 1,024 samples |
| below 88,200 Hz | 2,048 samples |
| 88,200 Hz and more | 2,048, each the mean of 2 to 9 samples |

Song played for cards of 44,100, 48,000, 96,000 and 192,000 Hz, 4,000 moments each: bars at most .000015 apart, levels at most .0012 of 1.

## Steps

| | Step | How |
|---|---|---|
| 1 | Loudness | A soft master is turned up first: 90 % of all 10 ms pieces must be softer than .27. |
| 2 | Picture of the sound | 100 columns a second, 64 bands from 30 Hz to 16 kHz, logarithm. Own Fourier transform, 16 windows at once, on all cores. All later steps except 10 look at this picture only, on one core. |
| 3 | Attacks | In five groups of bands: how much louder than 30 ms ago, compared with what is usual within 3 s. |
| 4 | Row of beats | The row of times with the most attack on it. The distance may be 280 to 1090 ms and may change from beat to beat, but a change costs. This follows live drummers and changing tempo. |
| 5 | Steady grid | Music from machines has one tempo. The attacks are turned with the frequency of half notes, beats, eighths and sixteenths; only the exact tempo makes all pieces of 5 s point the same way. |
| 6 | Which count? | Row and grid, each also half a beat later, twice as fast, half as fast, a quarter off: 12 ways. 43 numbers for each: attacks on the beat and between, kick and snare taking turns, tempo, how clear the ones are. The best sum wins. |
| 7 | The one | Ten numbers for every beat (bass, kick, snare, change of colour, ...), weighed over seven beats. The best way through bars of three or four, where a bar of another length costs. |
| 8 | Parts | Where does the sound differ most between the bars before and after? Lengths of 8 and 16 bars are preferred. A build-up is a hiss that swells without attacks and breaks off: there is the drop. |
| 9 | Kick and snare | Peaks that sound like what falls on the one are kicks, like what falls on two and four are snares, in this song. |
| 10 | Fine timing | Steady songs: all beats laid on top of each other in steps of 2.5 ms, moved onto the attack. |
| 11 | How sure? | 11 signs, weighed. |

## In doubt less

| `sure` | When | The show gets |
|---|---|---|
| `Listen.SURE` | beat and bar .5 or more | beats, bars, parts, drops; begins eight bars before the first strong drop |
| `Listen.BEATS` | only the beat is .5 or more | beats, counted in fours from the first one; begins at second 0 |
| `Listen.NOTHING` | else | loudness and attacks; the show runs on the best guess of a beat |

The old music plays until the song is heard. In 3/4 the beats are right, but the bars of the show have four.

## How good

136 test songs, 7.3 hours: 72 made by a program that knows the truth, 64 recordings with beats written down by people. Percent of the songs.

| | all | made | recordings | all, assembler + C version |
|---|---:|---:|---:|---:|
| tempo | 82 | 83 | 82 | 82 |
| .. half or double counted as right | 93 | 95 | 90 | 93 |
| beats, within 70 ms | 77 | 77 | 77 | 76 |
| .. half or double counted as right | 86 | 89 | 82 | 86 |
| beats, within 20 ms | 78 | 75 | 83 | 77 |
| bars | 66 | 67 | 64 | 66 |
| first drop is a real one | 81 | 94 | 46 | 79 |
| real drops found | 76 | 86 | 47 | 75 |
| borders of parts, within a bar | 60 | 61 | 54 | 60 |

| How sure | Songs of 136 |
|---|---:|
| sure of the beat, but wrong | 11 |
| sure of the bar, but wrong | 15 |
| not sure of the beat, but right | 1 |
| speech, noise, silence, pads: rightly not sure | 11 of 11 |

31 made songs of 5 to 48 s with drums and exact truth (70 to 180 beats a minute, 8,000 to 192,000 Hz): 84 % of the beats within 10 ms, 4.3 ms off on
average. Assembler + C version: 81 %, 5.3 ms.

## Against the assembler + C version

| Input | Result |
|---|---|
| 134 songs at 48,000 Hz: neither program changes the rate | the same `--listen` output, `ms` aside |
| 39 songs, one of them an hour long, below 88,200 Hz: both at the rate of the file | the same bits: beats, bars, parts, levels |
| 136 songs as they are: the other version hears them at 48,000 Hz | the same count of beats in 132; all beats within 2 ms in 79. The rest: steady grid or row of beats, borders of parts, close decisions that fall the other way |

## Time and memory

2.3 GHz Xeon, 4 threads, machine busy.

| Song | Processor time | Time | Memory while it works | Memory kept |
|---|---:|---:|---:|---:|
| 5 min | .34 s | .7 s | 12 MB | .2 MB |
| 60 min | | 4.7 s | 130 MB | 2.1 MB |

The decoded song comes on top: 110 MB for 5 minutes, 1.3 GB for 60. The same file gives the same result with 1, 4 and 13 threads, on Linux and in the
Windows program (Wine).

## What it cannot do

| | |
|---|---|
| 5/4, 7/8 | beats right, bars wrong |
| half or double | reggaeton, trap: counted twice as fast or half as fast as people do |
| bass between the beats, no kick | may lie half a beat off, and be sure of it |
| free piano, classical | tempo often wrong; mostly it says so |
| songs that change little | bars may lie two beats off |

## Where the weights come from

The code is written for this program. Four tables of numbers in it (`weight`, `pick`, `trust`, the limits in step 8) are those of the assembler + C
version. They were fitted on test songs and on beat marks and spectrograms published with F. Foscarin, J. Schlüter, G. Widmer: *Beat this!
Accurate beat tracking without DBN postprocessing*, ISMIR 2024 ([data](https://zenodo.org/records/13922116), CC BY 4.0). No data of theirs is
in the program.
