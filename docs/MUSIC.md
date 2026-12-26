# The music

One drum & bass track, 174 beats a minute, 88 bars, 2:01, made while the program runs. There is no recording and no
sample in the program: only a score of letters and digits, and arithmetic that turns it into sound (`src/Music.cs`,
`src/Tone.cs`, 17 KB of machine code). `src/Song.cs` (14 KB) is for the other case, when somebody brings their
own song: it finds the beat, the bars and the drop. The files are read by `src/Decode.cs`, `Flac.cs` and `Mp3.cs`.

This page is the recipe. With it (and with the source beside it, which counts where the two differ) the track can be
built again in another language so that every sample has the same bits. Check sums for testing are at the end.

Honest note: the track was made and checked by measuring only (loudness, spectrum, timing, harmony on paper, compared with
finished drum & bass records). When this page was written, nobody had listened to it yet.

## 1. Form

| Bars | Part | What happens |
|---|---|---|
| 0-7 | intro | chord pad, bells, long bass notes, soft rim shots; hats come in |
| 8-15 | build-up | kick on every beat, the hook behind a low filter that opens; from bar 12 a snare roll that climbs, rising wind; the last beat is empty |
| 16-31 | drop 1 | two-step drums, reese bass, growls in the gaps; the hook comes back from bar 22 |
| 32-39 | drop 1, second half | full hats, livelier bass, the hook with new line ends, bells |
| 40-47 | break | everything falls away, hook and pad, kick on every beat, second roll |
| 48-63 | drop 2 | first without the hook: new bass rhythm and growls that answer; hook back from bar 56 |
| 64-71 | half time | drums at half speed, dark; roll from bar 68 |
| 72-79 | finale | chords in a new order, the highest hook line, everything open |
| 80-87 | ending | drums thin out, filters close; the last bars come back to the sound of the intro, so the track goes round without a seam |

Key: G minor. Two bars for each chord:

| Digit | Chord | Bass note (MIDI) | Notes of pad and bells (MIDI) |
|---|---|---|---|
| 0 | G minor with a ninth | 31 (G1) | 55 58 62 69 |
| 1 | F with a ninth | 29 (F1) | 53 57 60 67 |
| 2 | E flat major 7 | 27 (Eb1) | 51 58 62 67 |
| 3 | D7 | 26 (D1) | 54 57 60 66 |

Order: `0123` for every eight bars, except bars 64-71 `0023` and bars 72-79 `2103`.

## 2. Score

The song has 44 *slots* of two bars. A slot of a track holds one pattern of 32 sixteenths, or `.` = nothing.

### Order of the patterns

```
             0    8    16   24   32   40   48   56   64   72   80     (bar)
KICK         .... ccc. aaba aabe babe ..c. abae bbbe dd.. bbbe aa..
SNARE        .... ..hi fffj fffj fffj ..hi fffj fffj gghi fffj ff..
GHOST        .... .... kkkk kkkk llll .... llll llll k... llll kk..
HAT          ..oo mmm. mmmm mmmm nnnn .... nnnn nnnn mm.. nnnn mmoo
OPEN         .... .... ..pp pppp pppp .... pppp qqqq .... qqqq p...
RIM          ss.. .... rrrr rrrr rrrr .... rrrr rrrr ss.. rrrr rrss
CRASH        .... .... t... t... t.t. t... t.t. t.t. t... t.t. t...
BASS         wwww www. uuuu uuuv vvvv ww.. yyyy vvvv xx.. vvyy wwww
GROWL        .... .... zzAz z.z. zzzA .... AAAB z.zA BB.. z.zA ....
HOOK         .... CDE. ...F CDEF GHIJ CDE. .... GHIJ ..I. IHGJ C.E.
ARP          KKKK KKKK .... .... KKKK KKKK .... .... ..KK KKKK KKKK
LEVEL        L..M ...N O... .... P... L..N O... P... O.MN P... O.ML
```

### Patterns

Drums: the digit says how hard (digit / 9). `.` = nothing new.

```
kick   a 9.........9.....9.........9.....    snare  f ....9.......9.......9.......9...
       b 9.........9.....9..7......9..6..           g ........9...............9.......
       c 8...8...8...8...8...8...8...8...           h 4...4...4...4...5...5...5...5...
       d 9.....8.........9.....8...8.....           i 5.5.5.5.6.6.6.6.6666777788899...
       e 9.........9.....9..8..8.........           j ....9.......9.......9..9..9.9.99
ghost  k .......3.2.....3.......3.2....23    hat    m 4.7.4.7.4.7.4.7.4.7.4.7.4.7.4.75
       l ..2....4.2.....4.2.....3.2.4..34           n 52735273527352735273527352735275
rim    r ...5..4....5..3....5..4..5...3..           o ..3...3...3...3...3...3...3...3.
       s ...4..................4.........    open   p ..7...7.8.7...7...7...7.8.7...7.
crash  t 9...............................           q 6.7.6.7.8.7.6.7.6.7.6.7.8.7.6.7.
```

Bass: half tones above the bass note of the chord (`c` = an octave), `-` = note off. Growl: the vowel it begins with (1-5),
`-` = off.

```
bass   u 0.......-.0...0.0.....0.-.0...7.    growl  z ........1.-3..-...........4.-.2.
       v 0.....0.-.0...c.0..0..0.-.0.7.c.           A ......2.-.....4.....1..3..-5.3.1
       w 0...............................           B 1.....3...5...-.2...4...1.3.5.4.
       x 0.........-.0.0.0.........0.c.7.
       y 0..0..0.-.0..0..0..0..0.0.-.c.7.
```

Hook: `a` = C4 (MIDI 60), one letter for each half tone, up to `s` = F#5. One line for each chord; C-F are the first round,
G-J the second. Bells: which note of the chord, 4-7 = the same an octave higher.

```
hook   C h..c..h.j...k.j.h..c..f.c.......    G h..c..h.j...k.j.h..c..f.o..m..k.
       D j..a..j.m...o.m.j..f..h.f.......    H j..a..j.m...o.m.j..f..h.m..o..m.
       E h..d..h.j...k.j.h..d..f.d.......    I h..d..h.j...k.j.h..d..f.k..j..h.
       F g..c..g.j...k.m.k..j..g.j.......    J g..c..g.j...k.m.o..m..j.o..p..s.
bells  K 02134253021342530213425302134256
```

Level of everything (digit / 9): `L` 5, `M` 6, `O` 8, `P` 9, each on the first sixteenth; `N` is 6 on sixteenths 0 and 16 and
0 on sixteenth 28: the empty last beat before a drop. Echo and room ring on through it.

### Slow moves

One digit for each slot: where the control stands (digit / 9) **at the end** of the slot. It goes there in a straight line from
the digit before (before the first slot: the last one). When the slot begins with a crash, it is there at once.

```
             0    8    16   24   32   40   48   56   64   72   80
PAD          4566 6678 2222 2222 3333 7778 2222 3333 5567 4444 5554    level of the pad
PADCUT       1122 3457 3333 3333 4444 3457 3333 4444 3357 5555 4321    its low pass
LEADCUT      2222 1247 5555 6667 7788 3457 5555 7788 3468 8899 6543    low pass of the hook
BASSVOL      5555 7775 9999 9999 9999 6664 9999 9999 9999 9999 8765    level of the bass
BASSCUT      1111 1123 4455 4456 5566 1123 5566 6677 3345 6778 4321    low pass of the reese
RISE         0000 0259 0000 0000 0003 0259 0000 0003 0049 0000 0000    wind and climbing snare
```

## 3. Time

Everything runs in blocks of N = 32 frames. Notes begin at the beginning of a block (at most 0.7 ms beside the exact
place), so all places are whole numbers. `/` between whole numbers cuts off.

```
blocks     = (88 * 240 * rate + 174 * 32 / 2) / (174 * 32)        182069 at 48000, 167276 at 44100
start(s)   = s * blocks / 1408                                    first block of sixteenth s (64-bit)
late       = blocks / 11264                                       for odd sixteenths of GHOST, HAT, RIM and ARP: the swing
```

In every block each of the twelve tracks (in the order of the table above) may begin at most one note: the next sixteenth
`s` of the track, when `block >= start(s) + late`. An empty slot ends a note of BASS, GROWL or HOOK. After the last block the
score begins again; oscillators, echo and room go on.

## 4. Arithmetic

- 32-bit floats and only `+ - * /`, from left to right as in the source. No fused multiply-add, no regrouping, no library
  functions. In C#: plain `float` expressions (never `MathF` or `double`; the compiler does not fuse on its own). In C:
  `-ffp-contract=off` and never `-ffast-math`.
- Phases are 32-bit whole numbers that wrap; 2^32 is once round. Conversions float to whole number cut off.
- `step(hz) = (uint)(int)(hz * (4294967296f / rate))`
- `power2(x)`: `i = (int)(x + 1024) - 1024`, `f = x - i`, 2^i from the exponent bits, times
  `1 + f*(.69315163 + f*(.24016018 + f*(.05581549 + f*(.00899546 + f*.00187725))))`
- `sine(p)`: `a = (int)p / 2^31`, folded into -.5...5 (`1 - a`, `-1 - a`), `z = a*a`,
  `a*(3.14158061 - z*(5.16708802 - z*(2.54138533 - z*.55329169)))`
- `pitch(n) = 440 * power2((n - 69) * (1/12))`; `decay(ms) = power2(-1442.695 / (ms * rate))`: the factor per frame that
  leaves 1/e after `ms`
- `clip(x) = x*(27 + x*x) / (27 + 9*x*x)`, -1 or 1 beyond 3. `knee(x)`: straight up to .65, above it
  `.65 + .35*clip((|x| - .65) / .35)`
- `saw(p, d)`: `(int)p / 2^31`, with the edge rounded off (polyBLEP); `d` = step / 2^30
- noise: `seed = seed * 1664525 + 1013904223`, `(int)seed / 2^31`
- filter: state variable, trapezoidal: `g = sine(step/2) / sine(step/2 + 2^30)` (step/2 at most 0x3a000000),
  `k = 1/Q`, `h = 1 / (1 + g*(g + k))`; for every frame `hi = (x - (g + k)*a - b)*h`, `bp = g*hi + a`, `lo = g*bp + b`,
  `a = bp + g*hi`, `b = lo + g*bp`; the sum `lo*l + bp*b + hi*h` picks low (1,0,0), band (0,1,0), high (0,0,1) or notch (1,0,1)
- `glide(v, want, speed)`: `v += (want - v)*speed` once a block; levels go from the old to the new value in a straight line
  within the block

## 5. Sounds

Settings change once a block, oscillators and filters run frame by frame.

### Drums

One voice = tone + noise → drive → soft clip. The tone starts at `hz + sweep` and falls to `hz` (`sweep` dies away
in `ms`), stays at full level for `hold`, then dies away in `ms`. A second tone sounds at `ratio` times the pitch. The
noise is a mix of white noise and *metal* (six square waves of 411, 609, 739, 1045, 1267, 1601 Hz, each ±.3, phase from the
time alone), goes through a high pass and a low pass (both k = 1) and dies away in its own `ms`. `wide` adds a second noise
to the left and subtracts it from the right.

| Voice | hz | sweep, ms | tone | hold, ms | ratio, 2nd | noise, ms | metal | high, low pass | drive | pan | room | wide | volume |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kick: body | 50 | 330, 15 | 1 | 45, 55 | - | 0 | 0 | - | 1.6 | 0 | 0 | 0 | 1 |
| kick: click | 170 | 1400, 3 | .6 | 2, 9 | - | .8, 5 | 0 | 2000, 14000 | 1.2 | 0 | .02 | 0 | .55 |
| snare: body | 196 | 120, 12 | .85 | 8, 58 | 1.71, .35 | .1, 60 | 0 | 300, 5000 | 1.8 | 0 | .1 | 0 | .75 |
| snare: crack | - | - | 0 | - | - | 1, 62 | 0 | 750, 7000 | 2.2 | 0 | .1 | .2 | .95 |
| snare: tail | - | - | 0 | - | - | .5, 140 | .1 | 2200, 12000 | 1.2 | 0 | .35 | .5 | .9 |
| ghost | 220 | 60, 10 | .3 | 2, 30 | 1.6, .3 | .45, 35 | 0 | 1200, 8000 | 1.2 | -.15 | .15 | .3 | .75 |
| hat | - | - | 0 | - | - | .55, 17 | .4 | 7500, 17000 | 1 | .25 | .02 | .3 | 1.1 |
| open hat | - | - | 0 | - | - | .4, 75 | .5 | 6500, 16000 | 1 | -.2 | .05 | .45 | .95 |
| rim | 830 | 200, 4 | .4 | 1, 16 | 1.47, .6 | .12, 10 | 0 | 2000, 9000 | 1 | -.45 | .25 | 0 | .6 |
| crash | - | - | 0 | - | - | .6, 600 | .4 | 3500, 15000 | 1 | .1 | .3 | .55 | .9 |
| boom | 34 | 60, 110 | .8 | 60, 330 | - | .1, 250 | 0 | 100, 1500 | 1.4 | 0 | .2 | 0 | .6 |

KICK starts body and click, SNARE its three voices, CRASH crash and boom. Every hit starts its noise from the same seed,
`77777 * (number of the voice + 1)`. The pitch of the snare body is multiplied by `1 + .8 * RISE`: the roll climbs.

### Side chain

`duck` pushes everything except the drums down: `(1 - .95*(1 - x)²)` over 160 ms after a kick, times `(1 - .6*(1 - x)²)`
over 120 ms after a snare of more than 6.

### Bass

- Glides to a new note with .3 a block; level glides with .15.
- **Sub**: `clip(1.3 * sine)`, in the middle, volume .46.
- **Reese**: saws at 2, 2.017, 1.985 and 4.01 times the pitch (first and last in the middle, second left, third right, the last
  at half level) → high pass 115 Hz → `clip(1.4x)` → notch at `620 * 2^(1.5w)` → `clip(2x)` → notch at `2200 * 2^(-1.2w)` → low
  pass at `240 * 2^(4.4*BASSCUT + 1.6*open)` (k = .8) → `clip(2x)`, volume .24. `w` is a sine that goes round once in a bar, the
  notches (k = 1.3) wander with it; `open` is 1 at every note and dies away in 130 ms.

### Growl

A sine two octaves above the bass note whose phase is pushed by a second sine at half its pitch (by `20000 + 50000 * sine(t/4)`
of 65536 parts of a turn), plus half a saw. It starts 15 % too high and falls into the note. Then `clip(2.2x)` and the
mouth: a quarter of the sound itself plus three band passes with level .25, .30, .60 (k = .22, .18, .3) at the two formants
of a vowel and at 2900 Hz (left) or 3300 Hz (right; its formants are 5 % higher and 6 % lower), `clip(2.2x)`, volume .30.
Vowels: 320/700, 460/900, 780/1250, 480/1900, 300/2500 Hz. In 170 ms (`t` = 0 to 1) each one turns into the vowel two places on.

### Hook, pad, bells, wind

- **Hook**: six saws at 1, 1.0024, .9975, 1.0061, 1.0098, .9907 times the pitch, and six more an octave higher at .8; saws 0, 3, 6, 9
  in the middle, 1, 4, 7, 10 left, 2, 5, 8, 11 right. High pass 360 Hz, low pass `300 * 2^(5*LEADCUT + 1.2*open)`, k = .7,
  `clip(.4x)`. Level `.55 + .45*open`, `open` dies away in 180 ms. Follows the side chain by 70 %. Volume .36, echo .22, room .14.
- **Pad**: the four notes of the chord, three saws each (1, 1.0043, .9958; the first at .6). High pass 180 Hz, low pass
  `200 * 2^(6*PADCUT)`, k = .8. Level PAD². Follows the side chain by 80 %. Volume .12, room .30.
- **Bells**: four voices in turn, note of the chord + 12 (or + 24). A sine pushed by a sine of 2.76 times the pitch (up to 9000 of
  65536), dies away in 150 ms, full level on the beat, .6 beside it, in turn 20 % and 80 % right. Volume .15, echo .40, room .30.
- **Wind**: noise through a band pass (k = .5) at `300 * 2^(5*RISE)`, level RISE². Volume .25, room .20.

### Echo, room, sum

- Level: drums, music and what goes to echo and room are multiplied by LEVEL * .85; it glides with .2 a block.
- **Echo**: three sixteenths, left and right in turn (what comes in goes to the left; each side feeds the other with .48), low pass 3800 Hz and high pass 350 Hz.
- **Room**: eight delay lines of 1129, 1327, 1543, 1777, 1987, 2239, 2521, 2843 frames at 48000 (in proportion elsewhere), fed
  through a high pass of 300 Hz, 60 dB down after 1.5 s; each line loses highs (`v += (x - v) * .42`); they feed each other
  through a Householder matrix (minus a quarter of the sum). A quarter of the echo goes into the room. Lines 0-3 left, 4-7 right.
- **Sum**: `knee(drums) + music` → the constant part out (`v += (x - v) * .0007`) → `knee` → limiter: ceiling .78, sees one
  block ahead (this makes everything 32 frames late, .7 ms), lets go by 1.2 % of the missing part a block.

## 6. Levels for the picture

`music_at(t)` works from the score alone, not from the sound: any thread may ask, for any time, and the same time gives the same
answer. `hit(track, ms)` = strength of the last note of a track within the last 17 sixteenths, dying away in `ms`.

| Field | Formula |
|---|---|
| kick, snare | LEVEL × hit(KICK, 90), LEVEL × hit(SNARE, 110) |
| free | the smaller of `1 - .8*kick` and `1 - .5*snare` (hits before LEVEL) |
| low | LEVEL × (free × BASSVOL while a bass note is on + .6 kick), at most 1 |
| lead | LEVEL × (hook on: .3 + .7 hit(HOOK, 260); otherwise .5 hit(ARP, 120)) |
| mid | LEVEL × (.75 free while a growl is on + .45 lead + .5 PAD × free), at most 1 |
| high | LEVEL × (.6 hit(HAT, 60) + .6 hit(OPEN, 110) + .7 snare + .5 hit(CRASH, 500) + RISE), at most 1 |
| all | .35 low + .25 mid + .2 high + .15 lead + .25 × the larger of kick and snare, at most 1 |

Measured against the sound: hits sit on the right sixteenth everywhere; snare and highs follow the sound closely (correlation
.92 and .80), low, kick and mid roughly (.73, .62, .56), because the sound of the bass has a movement of its own.

## 7. Somebody's own song

`Song.analyse()` gets the samples and finds, in 0.05 to 0.15 s for a normal song:

1. **Attacks.** Five bands (25-120, 160-480, 300-2800, 1800-8000, 8500-16000 Hz), 200 values a second. An attack = how many
   times louder than 10 ms before (logarithm, with a floor of 5 % of the loud places, so that silence does not count).
2. **Tempo.** For 120 to 180 beats a minute: how strongly do the attacks pulse with half notes, beats, eighths and sixteenths?
   First in pieces of 20 s, then in pieces of 5 s laid end to end with the right phase, where a difference of .001 beats a minute
   shows over a whole song. A whole number is taken if it fits at least 98 % as well, or else a half (99 %).
3. **Beat.** All beats laid on top of each other; the middle of the highest peak.
4. **Bar and phrase.** For each of the four possible places of the *one*: attacks of the bass, how much bass there is, snares on
   two and four, an emptier three, and whether the song changes every 32 beats from there. The weights were learned from ten songs.
5. **Drop.** The bars where it gets louder, stays loud and the bass comes in. The show begins eight bars before the first good one,
   and fades in over a third of a second. At the end the file goes on with its beginning.
6. **Kick or snare.** What sounds on the one, on two and four, and on the odd sixteenths teaches the program what kick, snare
   and the rest sound like *in this song*; then each hit is sorted.

Three songs that the films were made for are known by length, tempo and beat, and then get their exact grid.

Tested with eleven finished songs (none of them is in this project), this track, copies of the songs played faster and slower
with silence in front, and six simple made-up tracks with known drops. The tests ran with the assembler + C version; seven of
the songs went through this one, too, with the same bits as result:

| Test | Result |
|---|---|
| tempo of whole songs | 11 of 11; 39 of 39 copies between 122 and 179 beats a minute |
| beat | within 2 ms for most, 4.8 ms at worst |
| bar line | 10 of 11 (for the eleventh even the truth is not certain); 35 of 35 copies of the others |
| drop of the made-up tracks | 6 of 6 |
| excerpts of 20 to 60 s | tempo right in 28 of 32, everything right in 22 of 32: the shorter and calmer the piece, the more it guesses |

What it cannot do: songs that change their tempo, songs played by hand, tempos outside 120-180 (they are read as half or
double if that falls inside), bars that are not four beats.

## 8. Test values

`./build.sh test`, then `out/test/artscii --test track` renders the track at both rates, compares it with the first table, and
prints the values of `music_at`. The assembler + C version, built with GCC and Clang, gives the same bits. The Windows program
writes the same `--wav` file (under Wine, not yet on a real Windows). Check sum: FNV-1a over the 32-bit words of the samples (left, right, left, ...): start with
2166136261; for each word `sum = (sum ^ word) * 16777619`.

**Sections of eight bars, 48000 frames a second.** Section i goes from frame `5826208*i/11` to `5826208*(i+1)/11`.

| Bars | Check sum | 44100 frames a second (5352832 frames) |
|---|---|---|
| 0-7 | 32153be0 | eac9b45d |
| 8-15 | 36905e34 | 64c4da87 |
| 16-23 | f206893e | 0acf7979 |
| 24-31 | 3b147800 | 370bf4bc |
| 32-39 | d4f53ce5 | f21449b6 |
| 40-47 | 64fc825b | 88427b88 |
| 48-55 | edbc3d89 | 4ef3c099 |
| 56-63 | 9a33baf6 | 190ff5d9 |
| 64-71 | 3882afef | 591e0cbe |
| 72-79 | 47ebc5e1 | eeddaaf6 |
| 80-87 | cf853c36 | 1d480559 |
| whole | 9ff90abb | 77471d3c |

From the beginning: 32 frames (silence) dfde6ac5, 64 frames b7f19f07, 96 frames fddc1716, 1 s 0a4b857e, 11 s eb86d7d2.

**Functions**

| | |
|---|---|
| power2(.5), power2(-3.3), power2(.1) | 1.41421366 (3fb504f4), .10153155 (3dcfefc6), 1.07177353 (3f892fe0) |
| sine(0x10000000), sine(0x20000000), sine(0x9abcdef0) | .38268289 (3ec3ef03), .707107425 (3f3504fe), -.610145569 (bf1c3280) |
| clip(.3), clip(1), clip(-2.2) | .29223305 (3e959f92), .777777791 (3f471c72), -.992743731 (bf7e2474) |
| knee(1) | .922222257 (3f6c16c2) |
| pitch(31), pitch(60) | 48.9994278 (step 4384394), 261.625549 (step 23409858) |
| decay(55) | .999621332 |
| low pass 1000 Hz, k = 1 | g = .0655431747, h = .93471998; answer to 1, 0, 0, 0: .00401547085, .0155053753, .0293538589, .0410340205 |
| saw(0x7fffff00, .01), saw(0x12345678, .01) | 2.37226486e-05, .142222226 |
| echo, room (48000) | 12413 frames; 1129 1327 1543 1777 1987 2239 2521 2843 |

**Samples, 48000 frames a second**

| Frame | Left | Right |
|---|---|---|
| 33 | 6.09501694e-05 | 1.52456387e-05 |
| 100 | .00809029955 | .0109141972 |
| 1000 | -.0896206126 | -.0560321286 |
| 10000 | .0495603234 | .119358867 |
| 48000 | -.110824972 | -.0152901933 |
| 530000 | .425167233 | .485422134 |
| 1062500 | .686147928 | .772804618 |
| 2000000 | .109065667 | .2506634 |
| 3000000 | .158046633 | .0864018276 |
| 4500000 | .354761034 | .503754616 |
| 5826207 | -.0350888073 | -.183275893 |

**music_at**

| Second | bar | beat | low | mid | high | kick | snare | lead | all |
|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 0.0000 | 0.0000 | 0.3086 | 0.1929 | 0.0000 | 0.0000 | 0.0000 | 0.2778 | 0.1979 |
| 10.37 | 7.5182 | 0.0730 | 0.3704 | 0.3036 | 0.0050 | 0.0000 | 0.0000 | 0.2714 | 0.2472 |
| 20.74 | 15.0365 | 0.1460 | 0.0000 | 0.2855 | 0.6667 | 0.0000 | 0.2821 | 0.2197 | 0.3082 |
| 31.11 | 22.5547 | 0.2190 | 0.0001 | 0.8889 | 0.3179 | 0.0002 | 0.0194 | 0.7312 | 0.4004 |
| 41.48 | 30.0730 | 0.2920 | 0.8308 | 0.3486 | 0.0899 | 0.2905 | 0.0155 | 0.6891 | 0.5719 |
| 51.85 | 37.5912 | 0.3650 | 0.0010 | 0.4950 | 0.2631 | 0.0016 | 0.0139 | 0.7323 | 0.2900 |
| 62.22 | 45.1095 | 0.4380 | 0.0551 | 0.2834 | 0.2808 | 0.0919 | 0.0780 | 0.3840 | 0.2269 |
| 72.59 | 52.6277 | 0.5110 | 0.7176 | 0.0226 | 0.8790 | 0.8566 | 0.0078 | 0.0000 | 0.6468 |
| 82.96 | 60.1460 | 0.5840 | 0.9786 | 0.4326 | 0.9882 | 0.1068 | 0.0070 | 0.6227 | 0.7684 |
| 93.33 | 67.6642 | 0.6569 | 0.8028 | 0.5597 | 0.2460 | 0.4304 | 0.1132 | 0.0000 | 0.5777 |
| 103.70 | 75.1825 | 0.7299 | 0.9877 | 0.4661 | 0.3571 | 0.0613 | 0.0044 | 0.5662 | 0.6339 |
| 114.07 | 82.7007 | 0.8029 | 0.7333 | 0.3515 | 0.0747 | 0.2778 | 0.0031 | 0.4158 | 0.4913 |

Jumping to a place in the middle runs the machine up over the two bars before it. Drums are then in the same place to the
frame; the slowly beating saws of bass, hook and pad stand at another point of their beating, so the sound is the same
to the ear but not to the bit. For the check sums, render from frame 0 (in pieces of any size).

**Measured** (48000): -8.3 LUFS over the whole, drops -6.7 to -7.9 (finished records in the same measurement: -3 to -8),
intro -18; true peak -.2 dBFS; one round takes 3.3 s of one core of a busy 2.3 GHz server, that is 2.8 % while playing.
