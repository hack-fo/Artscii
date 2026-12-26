# Making a film of your own

A film is a folder in `designs/` with `film.json` (settings) and a Python file (choreography). `render.py` finds it.

## The smallest film

`designs/my_first/film.json`:

```json
{
  "title": "My first film",
  "films": [
    {
      "name": "my_first",
      "about": "eight bars to try things out",
      "song": "bareup",
      "bars": [64, 72],
      "code": "my_first:my_first",
      "look": "neon"
    }
  ]
}
```

`designs/my_first/my_first.py`:

```python
"""My first film: eight bars of "And You Thought"."""
from .scenes import *


def my_first(s):
    punch(s, 64, 66); lasers(s, 64, 66, "star")                    # the mirror ball jumps with the drums
    boom(s, 64, 3, 2.5, 1.7)                                       # on bar 64 it bursts, and comes back together
    fly(s, thrown(64, .3) + [k(66, 1.2, .10, 3.6)])                # the camera is thrown back, then goes round
    twister(s, 66, 68); lasers(s, 66, 68, "cross")
    fly(s, [k(66, 1.2, .10, 3.6), k(68, 2.4, .05, 3.2)])
    stomp(s, 68, 72)
    fly(s, [k(68, .2, .05, 4.2, ease="cut"), k(72, -.5, .02, 3.5)])
```

Then:

```bash
python tools/dry.py my_first                             # finds mistakes in seconds, draws nothing
python tools/contact.py my_first sheet.jpg --n 24        # 24 small pictures on one sheet
python render.py picture my_first 20 5s                  # single pictures in full size
python render.py film my_first                           # the film, with the song
```

## How a choreography is written

| | |
|---|---|
| Time | Bars of the song. Bar 0 begins at 0.00 s. |
| Beat | A bar has four: `64.25` is the second beat of bar 64. |
| Which bar is where | [SONGS.md](SONGS.md#where-the-bars-are), bar tables: [bareup](bars_bareup.txt), [computer](bars_computer.txt), [comedown](bars_comedown.txt) |
| Scene | A function with the score and two bars: `twister(s, 66, 68)`. All: [reference](REFERENCE.md). |
| Several scenes | Can work at the same time. A later line overwrites an earlier one. |
| Camera | `fly(s, [keys])`. A key: `k(bar, yaw, pitch, dist, ty, roll, ease)` |
| `yaw`, `pitch`, `roll` | Angles in radians |
| `dist`, `ty` | Distance, height it looks at |
| `ease` | `"cut"` jumps, `"out"` arrives slowly, `"in"` starts slowly. Without it: smooth. |
| Stretch of bars | `q = Span(s, 64, 66)`. `q.b`: beats since its beginning |
| Own settings | `q.set(SAT=.5)` sets, `q.mul(...)` multiplies, `q.add(...)` adds. All names: `engine/xmas/ctl.py` |

### Hits

Drums: written by hand, bar by bar, in `engine/xmas/songs.py`. Loudness: measured from the song file.

| Name | What it is |
|---|---|
| `s.kicks`, `s.snares`, `s.hats` | All hits, in beats (bar x 4) |
| `q.K`, `q.S`, `q.H` | 1 on a kick, snare, hi-hat. About a third after 0.10, 0.12, 0.06 s |
| `q.k`, `q.sn` | The same for kick and snare, slower: 0.26, 0.30 s |
| `q.dir` | 1 or -1, changes on every snare |
| `q.sub`, `q.mid`, `q.lead`, `q.high`, `q.loud` | Loudness: deep bass, middle, melody, treble, all |
| `q.spec` | 32 parts of the sound, low to high |
| `ears(s)` in `engine/xmas/ears.py` | Loudness of voice, melody, bass and drums. Only for `computer` and `comedown` |

Example, from the scene `punch`: `q.set(TWIST=.55 * q.dir * q.sn)` twists the shape on every snare, each time the other way.

`PUNCH = dict(my_first=dict(power=.85, angles=.28, space=0.))` in the Python file: the whole picture jumps with the drums. The key is the name of the function, `power=0` is off.

### Looks

`"look"` in `film.json` is a function in `engine/xmas/looks.py`: colours, light, sky, floor, and the figures a shape can turn into (`extra`). [All looks](REFERENCE.md#looks).

A look of your own: write the function into your Python file and put its name behind `"look"`. The name must not be in `looks.py`, otherwise that one is used.

### Words

| Words | Where |
|---|---|
| Big words of `jolabass_computer` and `jolabass_comedown` | `engine/xmas/say.py`, switched on with `XMAS_SAY` in `film.json` |
| Graffiti letters of `jolabass_short1` to `short6` | `engine/xmas/jola.py`, table `G`. The words: in the files of each design, see its README |
| Letters made of points | `shapes.lettering`, used in `christmas_greeting` |

`"env": {"XMAS_SAY": "a"}` in `film.json`: `a` words and signature, `b` also the line-up, `loop` the loop.

Letters in `G`: A to Z, Ó, 0 to 9, `.`, `-` and a small `x`. Other small letters become capitals. Any other sign stops the program with a `KeyError`; add it to `G`.

## How a picture is drawn

### Two moments in one picture

The world is computed 60 times a second. A film has 30 pictures a second, so each holds the light of two moments. With `"fps": 60` it is one moment.

### Run-up

Trails of light need the moments before. `"run_up"` says how many (60 a second) are drawn before a single picture and before every stretch of a film: 64, in `computer_flight` 100. `tools/contact.py` always takes 6, so its trails are shorter.

Films that paint their pictures themselves (below) use neither.

## Kinds of films

| | How | An example |
|---|---|---|
| Choreography | `"code": "file:function"`, no `"engine"` | `designs/bareup`, `designs/santadan` |
| The same with flights over the town | also `"engine": "plain"` | `designs/computer_trip`, `designs/comedown_flight` |
| Paints its pictures itself | `"code": "file"`, `"pictures": 513`. The file has `picture(bar)`, `B0`, `BPM`, `FPS`, `score()` | `designs/jolabass_short4_copper` |

All settings of `film.json`: beginning of `engine/films.py`.

## A song of your own

1. `python tools/newsong.py /path/to/song.mp3 --save mysong` measures the tempo and writes `songs/mysong.flac`, cut so that bar 0 is at 0.00 s. It looks for 160 to 186 beats a minute; for others add for example `--tempo 120 140`. Check the first beat with your ears; if it is wrong: `--bar0 <seconds>`.
2. Put the tempo into `BPM` in `engine/films.py`.
3. Write the drums into `engine/xmas/songs.py`: a function `mysong_drums(s)` and a line in `DRUMS`. Example: `bareup_drums`. `s.pattern(64, 72, (0, 2.5), (1, 3))`: kicks and snares of bars 64 to 72, in beats. `s.hits(71, (0, 10), (4, 12))`: extra kicks and snares of bar 71, in sixteenths.

## Before you show it to people

`python tools/flash.py films/my_first.mp4` counts flashes. More than three in a second can be dangerous for people with photosensitive epilepsy. `render.py` holds them back, unless `film.json` says `"even_out": false`, but measures less exactly: four are possible.
