# How the program hears a song

`src/Listen.cs` hears the whole song while its first moment plays. `src/Song.cs` turns the result into bars and levels for the scenes, `src/Director.cs` into a show: [DIRECTOR.md](DIRECTOR.md).

| In | Out (`Heard`) |
|---|---|
| samples, left and right, 8 kHz and more, at least 1 s | time of every beat, its place in the bar |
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

3 songs, each at 44,100, 88,200, 96,000, 176,400 and 192,000 Hz: as many beats and bars at every rate; the same parts and drops in 2 songs. The third: 3 drops at 44,100, 88,200 and 176,400 Hz, 4 at 96,000 and 192,000 Hz.

## Steps

| | Step | How |
|---|---|---|
| 1 | Loudness | A soft master is turned up first: 90 % of all 10 ms pieces must be softer than .27. |
| 2 | Picture of the sound | 100 columns a second, 64 bands from 30 Hz to 16 kHz, logarithm. Own Fourier transform, 16 windows at once, on all cores. All later steps except 11 look at this picture only, on one core. |
| 3 | Attacks | In five groups of bands: how much louder than 30 ms ago, compared with what is usual within 3 s. |
| 4 | Row of beats | The row of times with the most attack on it. The distance may be 280 to 1090 ms and may change from beat to beat, but a change costs. This follows live drummers and changing tempo. |
| 5 | Steady grid | Music from machines has one tempo. The attacks are turned with the frequency of half notes, beats, eighths and sixteenths; only the exact tempo makes all pieces of 5 s point the same way. A whole number of beats a minute is taken if it is less than .08 beats away at the end of the song. |
| 6 | Which count? | Row and grid, each also half a beat later, twice as fast, half as fast, a quarter off: 12 ways. 43 numbers for each: attacks on the beat and between, kick and snare taking turns, tempo, how clear the ones are. The best sum wins. Where rows of 16 beats last exactly as long as the grid says, the row has to be clearly better than the grid. |
| 7 | The one | Ten numbers for every beat (bass, kick, snare, change of colour, ...), weighed over seven beats. Beats without drums around them count less: chords of a soft beginning come early or late. The best way through bars of three or four, where a bar of another length costs. |
| 8 | Turned? | All bars on top of each other: odds, attacks on the 16 sixteenths, changes of colour, loudness. 36 weights say whether the one is rather the second, third or fourth beat. |
| 9 | Parts | Where does the sound differ most between the bars before and after? Lengths of 8 and 16 bars are preferred. A build-up is a hiss that swells without attacks and breaks off: there is the drop. |
| 10 | Kick and snare | Peaks that sound like what falls on the one are kicks, like what falls on two and four are snares, in this song. |
| 11 | Fine timing | Steady songs: all beats laid on top of each other in steps of 2.5 ms, moved onto the attack. |
| 12 | How sure? | Six signs, weighed: attacks on the beat over between; rows as long as the grid says; lead over the same beat moved; the one over the off beats; lead of the bar over the bar turned; four in a bar. Fewer than 16 beats: not sure. |

If left minus right is louder than left plus right, one channel is upside down: it is turned back first.

## In doubt less

| `sure` | When | The show gets |
|---|---|---|
| `Listen.SURE` | beat and bar .5 or more | beats, bars, parts, drops |
| `Listen.BEATS` | only the beat is .5 or more | beats, counted in fours from the first one; parts |
| `Listen.NOTHING` | else | loudness and attacks, bars of four seconds; the show flows, slowly |

## Begins at once

| | |
|---|---|
| first 60 s decoded | the song plays. Its first 30 s are heard: only the loudness and attacks count, the bars are slow and even |
| all decoded and heard | the show made for the song takes over, in the same first scene and colours, without a jump |
| on the way | decoding and hearing use the cores the picture leaves free |

In 3/4 the beats are right, but the bars of the show have four.

## How good

136 test songs, 7.3 hours: 72 made by a program that knows the truth, 64 recordings with beats written down by people. They were used while the
program was made. Percent of the songs:

| | all | made | recordings |
|---|---:|---:|---:|
| tempo | 82 | 83 | 82 |
| .. half or double counted as right | 93 | 95 | 90 |
| beats, within 70 ms | 78 | 78 | 77 |
| .. half or double counted as right | 86 | 91 | 82 |
| beats, within 20 ms | 76 | 72 | 83 |
| bars | 67 | 69 | 64 |
| .. half or two beats off counted as right | 76 | 81 | 69 |
| first drop is a real one | 81 | 94 | 46 |
| real drops found | 76 | 86 | 47 |
| borders of parts, within a bar | 59 | 61 | 54 |

| How sure | Songs of 136 |
|---|---:|
| sure of the beat | 113 |
| .. but wrong | 10 |
| sure of the bar | 95 |
| .. but wrong | 14 |
| not sure of the beat, but right | 5 |
| speech, noise, silence, pads: rightly not sure | 11 of 11 |

## Against the assembler + C version

| Input | Result |
|---|---|
| 136 songs as they are, `--listen` | the same beats, bars, parts, drops and `sure` in 133. The other 3: a few times .001 s apart, `sure` .001 apart in one |
| the judge's numbers for the 136 test songs | the same |
| 2 songs at 88,200 Hz | the same |

## Time and memory

2.3 GHz Xeon, 4 cores, other programs running, 1920x1080. "Plays", "show": seconds after the song was dropped, `--test drop`. Memory: `--listen`, the most.

| Song | Plays | Its show | Memory |
|---|---:|---:|---:|
| 6 songs, 1.5 to 5 min | .1 to .2 | .25 to .7 | 185 MB for 5 min, FLAC |
| 60 min, MP3 | .3 to .4 | 9 to 18 | 1.4 GB |

The song is kept once, at its own rate, 21 MB a minute; the rate of the
sound card is made while it plays.

| The same answers | |
|---|---|
| 1, 3, 8 threads | 4 of 4 songs |
| Linux and Windows (Wine) | 6 of 6, to the last digit |

## What it cannot do

| | |
|---|---|
| 5/4, 7/8 | beats right, bars wrong |
| half or double | reggaeton, trap: counted twice as fast or half as fast as people do |
| bass between the beats, no kick | may lie half a beat off, and be sure of it |
| free piano, classical | tempo often wrong; mostly it says so |
| songs that change little | bars may lie two beats off |

## Where the weights come from

The code is written for this program. Five tables of numbers in it (`weight`, `pick`, `bar_of`, `trust`, the limits in step 9) are those of the assembler + C
version. They were fitted on test songs and on beat marks and spectrograms published with F. Foscarin, J. Schlüter, G. Widmer: *Beat this!
Accurate beat tracking without DBN postprocessing*, ISMIR 2024 ([data](https://zenodo.org/records/13922116), CC BY 4.0). No data of theirs is
in the program.
