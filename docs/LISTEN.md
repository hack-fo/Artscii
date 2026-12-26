# How the program hears a song

`src/listen.c` hears the whole song while its first moment plays. `src/song.c` turns the result into bars and levels for the scenes, `src/director.c` into a show: [DIRECTOR.md](DIRECTOR.md).

| In | Out (`src/listen.h`) |
|---|---|
| samples at the rate of the file, left and right, 8 kHz and more, at least 1 s | time of every beat, its place in the bar |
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

| Level | When | The show gets |
|---|---|---|
| `HEARD_BARS` | beat and bar .5 or more | beats, bars, parts, drops |
| `HEARD_BEATS` | only the beat is .5 or more | beats, counted in fours from the first one; parts |
| `HEARD_NOTHING` | else | loudness and attacks, bars of four seconds; the show flows, slowly |

## Begins at once

| | |
|---|---|
| first 60 s decoded | the song plays. `song_start()` hears its first 30 s: only the loudness and attacks count, the bars are slow and even |
| all decoded and heard | `song_analyse()`: the show made for the song takes over, in the same first scene and colours, without a jump |
| on the way | decoding and hearing use the cores the picture leaves free |

In 3/4 the beats are right, but the bars of the show have four.

## How good

| Set | Songs | |
|---|---:|---|
| Open | 136, 7.3 h | used while the program was made |
| Blind | 57, 3.3 h | no number was fitted on them |
| New | 69, 3.6 h | 39 made of other kinds of music, 30 more recordings; no number was fitted on them |

Made: by a program that knows the truth. Recordings: beats written down by people. What an earlier version got wrong on
the blind and new songs showed what to mend: steps 7, 8 and 12. This version heard them twice: after the first time one limit was changed because of an
open song (step 5); right and wrong stayed the same.

Percent of the songs:

| | Open: 136 | .. recordings: 64 | Blind: 57 | .. recordings: 22 | New: 69 | .. recordings: 30 |
|---|---:|---:|---:|---:|---:|---:|
| tempo | 82 | 82 | 75 | 71 | 81 | 87 |
| .. half or double counted as right | 93 | 90 | 87 | 81 | 91 | 93 |
| beats, within 70 ms | 78 | 77 | 65 | 57 | 80 | 83 |
| .. half or double counted as right | 86 | 82 | 77 | 67 | 88 | 90 |
| beats, within 20 ms | 76 | 83 | 66 | 100 | 75 | 100 |
| bars | 67 | 64 | 60 | 57 | 64 | 77 |
| .. half or two beats off counted as right | 76 | 69 | 69 | 62 | 70 | 80 |
| first drop is a real one | 81 | 46 | 89 | 50 | 64 | - |
| real drops found | 76 | 47 | 82 | 50 | 58 | - |
| borders of parts, within a bar | 59 | 54 | 55 | 42 | 46 | 48 |

Number of songs:

| How sure | Open | Blind | New |
|---|---:|---:|---:|
| sure of the beat | 113 | 42 | 60 |
| .. but wrong | 10 | 3 | 5 |
| sure of the bar | 95 | 34 | 50 |
| .. but wrong | 14 | 5 | 10 |
| not sure of the beat, but right | 5 | 1 | 1 |
| not sure of the bar, but right | 13 | 6 | 5 |
| speech, noise, silence, pads: rightly not sure | 11 of 11 | 5 of 5 | 5 of 5 |

Two of the 10 sure and wrong are versions of one song whose marks lie half a beat late.

### Genre by genre

Beats right / beats right at any level (half, double) / bars right, of so many songs. "Right": 85 of 100 beats within 70 ms.

| Genre | Open | Blind | New |
|---|---|---|---|
| 3/4, 6/8, 12/8 | 3 / 4 / 1 of 4 | 2 / 2 / 1 of 2 | 1 / 1 / 1 of 2 |
| 35 and 60 min | 2 / 2 / 2 of 2 | 0 / 0 / 0 of 1 | - |
| 5/4, 7/8, odd bars | 2 / 2 / 0 of 2 | 1 / 1 / 0 of 1 | 2 / 2 / 0 of 3 |
| ballad | 2 / 2 / 2 of 2 | 1 / 1 / 1 of 1 | 1 / 1 / 0 of 1 |
| begins before the one | 2 / 2 / 2 of 2 | 1 / 1 / 1 of 1 | 5 / 5 / 5 of 5 |
| classical, piano | 1 / 1 / 0 of 5 | 0 / 0 / 0 of 3 | - |
| drum & bass, jungle | 6 / 7 / 6 of 8 | 4 / 4 / 4 of 4 | - |
| drums alone | 6 / 6 / 5 of 6 | 1 / 2 / 1 of 3 | - |
| dubstep | 4 / 5 / 4 of 5 | 1 / 1 / 0 of 1 | - |
| folk, country, blues | 4 / 5 / 4 of 8 | 1 / 2 / 2 of 4 | 2 / 2 / 2 of 4 |
| footwork, amapiano, acid and other club music | - | - | 7 / 9 / 6 of 11 |
| funk, soul, disco | 3 / 4 / 2 of 5 | 2 / 2 / 2 of 2 | 2 / 2 / 2 of 2 |
| garage, breaks | 3 / 3 / 3 of 3 | 2 / 2 / 2 of 2 | - |
| half-time | 2 / 2 / 1 of 2 | 0 / 1 / 0 of 1 | 2 / 3 / 2 of 3 |
| hip-hop | 4 / 5 / 4 of 5 | 2 / 2 / 2 of 2 | 1 / 1 / 1 of 1 |
| house | 5 / 5 / 4 of 5 | 3 / 3 / 3 of 3 | 1 / 1 / 1 of 1 |
| jazz | 5 / 6 / 4 of 7 | 3 / 3 / 2 of 3 | 2 / 2 / 2 of 3 |
| long intro | 2 / 2 / 2 of 2 | 1 / 1 / 1 of 1 | 3 / 3 / 1 of 4 |
| metronome, clicks | - | - | 2 / 2 / 0 of 2 |
| off-beat bass, no kick | 1 / 1 / 1 of 2 | 0 / 0 / 0 of 1 | - |
| pop | 4 / 4 / 3 of 5 | 1 / 1 / 1 of 1 | 11 / 12 / 10 of 12 |
| reggae, latin | 3 / 3 / 2 of 3 | 0 / 0 / 0 of 1 | 3 / 4 / 3 of 4 |
| reggaeton, trap | 0 / 4 / 0 of 4 | 0 / 2 / 0 of 2 | - |
| rock, metal | 5 / 5 / 5 of 6 | 3 / 3 / 3 of 4 | 2 / 2 / 2 of 2 |
| techno, trance, psytrance | 10 / 10 / 8 of 11 * | 3 / 3 / 3 of 4 | - |
| tempo changes | 3 / 3 / 3 of 3 | 1 / 1 / 1 of 2 | 4 / 4 / 3 of 4 |
| the maker's own songs | 12 / 12 / 11 of 14 * | - | - |
| under 30 s | 3 / 3 / 3 of 4 | 1 / 2 / 1 of 2 | - |
| **all** | 97 / 108 / 82 of 125 * | 34 / 40 / 31 of 52 | 51 / 56 / 41 of 64 |

\* bars known for one song less; all: two.

### Treated badly

15 recordings and songs of the blind and new sets, each in 21 ways: beats and bars right in all 15, except:

| | Beats | Bars |
|---|---:|---:|
| 15 s from the middle | 14 | 12 |
| 30 s from the middle | 13 | 11 |
| bass only, below 200 Hz | 14 | 14 |
| another song mixed into the beginning | 14 | 14 |
| 60 s of pads before it | 14 | 14 |
| 60 s of silence before it | 15 | 14 |
| reverb of 2 s and a crowd | 15 | 14 |
| six times too loud, clipped | 15 | 14 |

Always right: beginning cut off, 60 s from the middle, 13 % faster, 12 % slower, telephone sound, noise as loud as the music, somebody talks over it,
very soft, one channel upside down, left channel only, 8 kHz, MP3 with 32 kbit/s, 45 s of speech before it.

### The maker's own songs

| | Cases | Tempo | Beats | Bars |
|---|---:|---:|---:|---:|
| 11 songs at .71 to 1.02 of their speed, up to .5 s of silence before | 41 | 41 | 41 | 36 |
| 20 to 60 s cut out of 4 songs | 32 | 30 | 32 | 32 |

The 5 wrong bars are two songs, two beats off. The 2 wrong tempos are half.

### Public collections

Published spectrograms in place of steps 1 and 2. The weights were fitted on these and the open songs, so new music may do a little worse; with
the collection left out of the fit of step 6, the beats came out .4 to 2.3 points lower.

| Percent | Pieces | Beats right | .. at any level | Says sure | .. and is right | Bars right | Sure of the bar | .. and is right |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GTZAN (ten styles) | 997 | 73 | 82 | 82 | 94 | 60 | 58 | 88 |
| HJDB (jungle, drum & bass) | 235 | 94 | 96 | 100 | 96 | 92 | 93 | 95 |
| Ballroom | 343 | 83 | 91 | 91 | 96 | 76 | 67 | 95 |
| Harmonix (pop, dance) | 90 | 81 | 90 | 84 | 97 | 61 | 69 | 89 |
| Hainsworth (mixed) | 222 | 67 | 77 | 76 | 94 | 57 | 52 | 91 |
| SMC (chosen because hard) | 217 | 9 | 14 | 16 | 63 | - | - | - |

51 open songs with one exact tempo and exact truth: beats 2.3 ms off on average. 50 of them at most 5.1 ms, one with a long soft beginning 17 ms.

## Time and size

2.3 GHz Xeon, four cores, other programs running. MP3, 1080x1920.

| Song | Plays after | Its show after | Reading and hearing, one core | Most memory | .. kept |
|---|---:|---:|---:|---:|---:|
| 3 min | .1 s | .2 to .4 s | .5 s | 73 MB | 65 MB |
| 5 min | .1 s | .4 s | .7 s | 122 MB | 111 MB |
| 60 min | .1 s | 6 s | 9 s | 1.35 GB | 1.29 GB |

Calculated from that: one second is enough for 10 minutes of music. On a machine three times as busy: .8 to 1.4 s for songs of 2 to 5 min.
Most memory: `artscii --listen`. The song is kept once, at its own rate, 21 MB a minute; the rate of the sound card is made while it plays.

| The same answers | |
|---|---|
| 1, 3, 4, 8 threads | 13 of 13 songs |
| Linux and Windows (Wine) | 13 of 13, to the last digit |
| sound card at 44.1, 48, 96 kHz: the same show | 13 of 13 |

## What it cannot do

| | |
|---|---|
| 5/4, 7/8 | beats mostly right, bars wrong in 6 of 6; sure of them in 3 |
| half or double | reggaeton, trap: counted twice as fast or half as fast as people do, 6 of 6 |
| bass between the beats, no kick | half a beat off in 2 of 3, and sure of it |
| free piano, classical | wrong in 7 of 8; sure in 1 |
| folk, country, blues | beats right in 7 of 16 |
| 3/4, 6/8, 12/8 | bars right in 3 of 8 |
| songs that change little | bars two beats off |
| sure of the bar | wrong in 1 of 7 (open and blind), 1 of 5 (new) |
| drops in recordings | half of them found |
| borders of parts | half of them found; moving them to the strongest change within a bar or two made it worse |

## Where the weights come from

The code is written for this program. Five tables of numbers in it (`weight`, `pick`, `bar_of`, `trust`, the limits in step 9) were fitted on the open songs
and on beat marks and spectrograms published with F. Foscarin, J. Schlüter, G. Widmer: *Beat this! Accurate beat tracking without DBN
postprocessing*, ISMIR 2024 ([data](https://zenodo.org/records/13922116), CC BY 4.0). No data of theirs is in the program.
