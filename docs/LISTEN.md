# How the program hears a song

`src/listen.c` reads the whole song before the show plays it. `src/song.c` turns the result into bars and levels for the scenes, `src/director.c` into a show: [DIRECTOR.md](DIRECTOR.md).

| In | Out (`src/listen.h`) |
|---|---|
| samples, left and right, 8 kHz and more, at least 1 s | time of every beat, its place in the bar |
| | time of every bar, 4/4 or 3/4 |
| | parts: calm, middle, build-up, full, drop; how strong; which one is the high point |
| | every 10 ms: loudness of bass, body, air, lead; kick; snare |
| | how sure: beat 0..1, bar 0..1 |

See what it hears: `artscii --listen SONG` (Linux build, or Windows with `PACK=0`).

## Steps

| | Step | How |
|---|---|---|
| 1 | Loudness | A soft master is turned up first: 90 % of all 10 ms pieces must be softer than .27. |
| 2 | Picture of the sound | 100 columns a second, 64 bands from 30 Hz to 16 kHz, logarithm. Own Fourier transform, 16 windows at once, on all cores. All later steps look at this picture only, on one core. |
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

| Level | When | The show gets |
|---|---|---|
| `HEARD_BARS` | beat and bar .5 or more | beats, bars, parts, drops |
| `HEARD_BEATS` | only the beat is .5 or more | beats, counted in fours from the first one; parts |
| `HEARD_NOTHING` | else | loudness and attacks, bars of four seconds; the show flows, slowly |

`song_start()` plays a song at once, before it has been heard: loudness and attacks as they come, a slow even count. When `song_analyse()` is
done, the true bars take over in about four seconds, never backwards. The platform code does not call it yet: today the song begins
when it has been heard. In 3/4 the beats are right, but the bars of the show have four.

## How good

136 test songs, 7.3 hours: 72 made by a program that knows the truth, 64 recordings with beats written down by people. Percent of the songs.

| | all | made | recordings |
|---|---:|---:|---:|
| tempo | 82 | 83 | 82 |
| .. half or double counted as right | 93 | 95 | 90 |
| beats, within 70 ms | 76 | 77 | 75 |
| .. half or double counted as right | 86 | 89 | 82 |
| beats, within 20 ms | 77 | 75 | 80 |
| bars | 66 | 67 | 64 |
| first drop is a real one | 79 | 94 | 38 |
| real drops found | 75 | 86 | 44 |
| borders of parts, within a bar | 60 | 61 | 54 |

| How sure | Songs of 136 |
|---|---:|
| sure of the beat, but wrong | 12 |
| sure of the bar, but wrong | 16 |
| not sure of the beat, but right | 2 |
| speech, noise, silence, pads: rightly not sure | 11 of 11 |

Public collections, published spectrograms in place of steps 1 and 2. The weights were fitted on these, so new music may do a little worse; with
the collection left out of the fit of step 6, the beats came out .4 to 2.3 points lower.

| | Pieces | Beats right | .. at any level | Says sure | .. and is right | Sure of the bar | .. and is right |
|---|---:|---:|---:|---:|---:|---:|---:|
| GTZAN (ten styles) | 997 | 73 | 82 | 84 | 94 | 57 | 76 |
| HJDB (jungle, drum & bass) | 235 | 94 | 95 | 100 | 95 | 98 | 93 |
| Ballroom | 343 | 83 | 92 | 91 | 95 | 47 | 91 |
| Harmonix (pop, dance) | 90 | 81 | 90 | 88 | 94 | 69 | 81 |
| Hainsworth (mixed) | 222 | 67 | 78 | 77 | 92 | 54 | 85 |
| SMC (chosen because hard) | 217 | 9 | 16 | 13 | 76 | 0 | - |

25 songs with one exact tempo and exact truth: beats 1.9 ms off on average, 5 ms at worst; tempo within .02 beats a minute.

## Time and size

2.3 GHz Xeon, processor time. The machine was busy; four cores are calculated from it: picture / 4 + rest.

| Song | Picture | Rest | One core | Four cores | Memory while it works | Memory kept |
|---|---:|---:|---:|---:|---:|---:|
| 5 min | .25 s | .09 s | .35 s | .16 s | 14 MB | .3 MB |
| 60 min | 3.0 s | .9 s | 3.9 s | 1.6 s | 140 MB | 2.2 MB |

The 60 minutes are calculated: rest measured, picture scaled up from 5 minutes. The decoded song comes on top: 120 MB for 5 minutes, 1.4 GB for 60.

21 KB of machine code, tables included. The same file gives the same result on any number of cores: 132 songs compared with 1 and 4 threads, 13 with 2.

## What it cannot do

| | |
|---|---|
| 5/4, 7/8 | beats right, bars wrong |
| half or double | reggaeton, trap: counted twice as fast or half as fast as people do |
| bass between the beats, no kick | may lie half a beat off, and be sure of it |
| free piano, classical | tempo often wrong; mostly it says so |
| 3/4, 6/8 | beats mostly right; bar lines in 1 of 4 test songs |
| drops in recordings | 44 of 100 found |
| songs that change little | bars may lie two beats off |

## Where the weights come from

The code is written for this program. Four tables of numbers in it (`weight`, `pick`, `trust`, the limits in step 8) were fitted on the test songs
and on beat marks and spectrograms published with F. Foscarin, J. Schlüter, G. Widmer: *Beat this! Accurate beat tracking without DBN
postprocessing*, ISMIR 2024 ([data](https://zenodo.org/records/13922116), CC BY 4.0). No data of theirs is in the program.
