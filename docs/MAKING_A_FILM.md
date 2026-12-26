# Making a film of your own

A film is a folder in `designs/` with two files: the settings (`film.json`) and the choreography (a Python file). `render.py` finds it by itself.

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
python tools/dry.py my_first                             # goes through it without drawing: finds mistakes in seconds
python tools/contact.py my_first sheet.jpg --n 24        # 24 small pictures on one sheet
python render.py picture my_first 20 5s                  # single pictures in full size
python render.py film my_first                           # the film, with the song
```

## How a choreography is written

- All times are **bars of the song**. Bar 0 begins at 0.00 s of the file, a bar has four beats, so `64.25` is the second beat of bar 64. Which bar is where: [SONGS.md](SONGS.md) and the bar tables ([bareup](bars_bareup.txt), [computer](bars_computer.txt), [comedown](bars_comedown.txt)).
- A **scene** is a function with the score and two bars: `twister(s, 66, 68)`. It changes the settings of the picture for these bars. Several scenes can work at the same time: `lasers` with `stomp`, for example. All of them are in the [reference](REFERENCE.md).
- The **camera** is a list of keys: `k(bar, yaw, pitch, dist, ty, roll, ease)`. `yaw` and `pitch` are angles in radians, `dist` is how far away it is, `ty` the height it looks at. `ease="cut"` jumps to the place, `"out"` arrives slowly, `"in"` starts slowly.
- A **stretch of your own**: `q = Span(s, 64, 66)` gives you these bars. `q.set(SAT=.5)` sets a value, `q.mul(...)` multiplies it, `q.add(...)` adds to it. `q.b` counts beats from the beginning of the stretch, `q.k` and `q.sn` are 1 on every kick and snare and die away, `q.lead` is how loud the melody is. All names of settings, with a comment for each, are in `engine/xmas/ctl.py`.
- The **look** (colours, shapes, sky, floor) is a function in `engine/xmas/looks.py`. A design can have its own: write the function into your file and put its name behind `"look"`. Give it a name that is not in `looks.py` yet, otherwise the one from `looks.py` is used.

## Kinds of films

| | How | An example |
|---|---|---|
| Choreography | `"code": "file:function"`, no `"engine"` | `designs/bareup`, `designs/santadan` |
| The same with flights over the town | `"engine": "plain"` as well | `designs/computer_trip`, `designs/comedown_flight` |
| A film that paints its pictures itself | `"code": "file"`, `"pictures": 526`. The file has `picture(bar)`, `B0`, `B1`, `BPM`, `FPS` and `score()` | `designs/jolabass_short4_copper` |

All settings of `film.json` are listed at the beginning of `engine/films.py`.

## A song of your own

1. `python tools/newsong.py /path/to/song.mp3 --save mysong` measures the tempo and writes `songs/mysong.flac`, cut so that bar 0 is at 0.00 s. Check the first beat with your ears.
2. Put the tempo into `BPM` in `engine/films.py`.
3. Write the drums into `engine/xmas/songs.py`: a function `mysong_drums(s)` that says on which sixteenths the kick and the snare are, and a line in `DRUMS`. `bareup_drums` shows how.

## Before you show it to people

`python tools/flash.py films/my_first.mp4` counts flashes. More than three in a second can hurt people with photosensitive epilepsy. `render.py` evens the light out by itself, unless `film.json` says `"even_out": false`.
