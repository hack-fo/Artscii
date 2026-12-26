# lastchristmas

A violet tree in neon light. In all three films it turns into a big pink heart that beats with the drums. `lastchristmas_solo` is the tree alone, `lastchristmas_rave` has lasers and a crowd, in `lastchristmas_trip` the tree comes apart.

![Four stills: the violet tree, the pink heart, three trees over a crowd with lasers, a snowflake](preview.jpg)

*From the left: two of `lastchristmas_solo`, `lastchristmas_rave`, `lastchristmas_trip`.*

## Facts

| | |
|---|---|
| Films | `lastchristmas_solo`, `lastchristmas_rave`, `lastchristmas_trip`, 47.6 s each (1429 pictures, 1080x1920, 30 a second) |
| Song | BLVCK CROWZ - Last Christmas, from 0:31.2 to 1:18.9, bars 22.75 to 57.5. All three use the same part |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Coloured blocks for a moment when something bursts, and in one scene of the rave |
| Colours | the look `lastchristmas` in `engine/xmas/looks.py`: blue needles, pink tinsel, cyan and violet lights |

## What happens when

Seconds of the clip. All scenes are called in `lastchristmas.py`. The names in the last column are functions in `engine/xmas/score.py` (`climb`: `scenes.py`).

### lastchristmas_solo

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A drum roll. On every hit the pieces of the tree jump closer together | `roll_in` |
| 1.7 | The tree is sucked into a point and bursts | `implode`, `boom` |
| 4.5 | It breathes in and pops. The tiers slide apart, the camera only moves when a drum does | `gulp`, `slicer`, `ratchet` |
| 9.9 | It spins and leans like a top | `top` |
| 12.7 | Second burst, the camera climbs up in a spiral, the tiers fly up | `boom`, `climb`, `accordion` |
| 18.2 | Only rings of light | `hologram` |
| 20.9 | The tree becomes the heart. It beats with the kick and the snare | `morph`, `beatheart` |
| 23.7 | The heart opens and is the tree again | `bloom` |
| 26.4 | A burst that stands still while the camera goes round | `bullet` |
| 29.1 | It dances, the camera flies a figure of eight. Baubles circle, seen from above | `dance`, `eight`, `orbitals`, `overhead` |
| 34.6 | All letters fall down and jump back | `shed` |
| 37.4 | Wrung, while the room stretches away behind it. Then the dive into a letter | `twister`, `vertigo`, `inside` |
| 44.2 | The music stops, the lights go out. Only the star still shines | written out in `lastchristmas.py` |
| 45.6 | The last hit, the last burst | `boom` |

### lastchristmas_rave

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Drum roll and first burst, with lasers | `roll_in`, `implode`, `boom`, `lasers` |
| 4.5 | Breathing, drawers, flying tiers | `gulp`, `slicer`, `accordion` |
| 12.7 | The heart over the crowd, four bars long | `beatheart` |
| 18.2 | The heart opens and is the tree again | `bloom` |
| 20.9 | Every tier follows one band of the music, like an equaliser | `equal`, `pendulum` |
| 23.7 | Jumping, wrung with a turning horizon | `stomp`, `twister`, `barrel` |
| 29.1 | The tree is built of coloured blocks | `voxel` |
| 31.9 | Everybody gets a tree | `forest` |
| 34.6 | A long zoom. The letters fall. The dive into the letter `8` | `punch`, `vertigo`, `shed`, `inside` |
| 44.2 | Sucked into a point, last burst at 45.6 | `implode`, `boom` |

### lastchristmas_trip

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A tunnel of wreaths, faster and faster, then the burst | `tunnel`, `core`, `boom` |
| 4.5 | A flower with eight arms | `kaleido` |
| 9.9 | Through one tree after the other | `dive` |
| 15.4 | The heart. At the end the camera flies into it | `beatheart`, `fly` |
| 20.9 | A faster tunnel, and a burst at 23.7 | `tunnel`, `boom` |
| 26.4 | From above, tiers that turn against each other | `mandala` |
| 30.5 | The room clicks round on every beat, then the dive into letters | `clockwork`, `inside` |
| 37.4 | The letters fall and jump back. At 40.1 the tree turns into a snowflake | `shed`, `pose("flake")` |
| 44.2 | The music stops. A present that will not stay shut | `rattle` |
| 45.6 | Last burst | `boom` |

## How it is made

The tree, the letters, the drums and the camera work as described in [santadan](../santadan/README.md#how-it-is-made). Special here:

**From tree to heart.** Tree and heart are made of the same number of points. `morph(q, "tree", "heart", 1.)` moves every point from its place in the tree to its place in the heart, within one beat. On the way the points swirl a little, and they do not all leave at the same moment. That is all that is needed to make it look alive.

**The heartbeat** is one line in `beatheart`: `SCALE=1 + .10 * q.K + .13 * q.S`. `q.K` is 1 on every kick and dies away fast, `q.S` is the same for the snare. A heart goes "lub, dub". In this song the kick is the lub and the snare is the dub.

**The way back.** `bloom(s, 40, "heart", "tree")` uses the same trick with more swirl and no bang: the points fly wide and land as the tree.

**The drum roll.** `ROLL` in `engine/xmas/songs.py` lists the sixteenths of the drum roll in bar 23. `roll_in` starts with the pieces far away and brings them one step closer on every hit. The last hit brings them home.

**The silence.** In bar 55 the song stops. The solo answers with darkness: `dark = .06 + .9 * np.exp(-q.b / .22)` lets all lights die within a quarter of a beat, and only the star gets a slow pulse. The trip answers with the present: four hits, and each time the lid jumps.

**Where the camera is** for the heart in the rave: `YAW=.4 * np.sin(q.b * PI / 8)`. It swings slowly from side to side, once in four bars, so that you can see that the heart is round.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/lastchristmas.flac` (or another ending). It has to be the version with 3:31.20:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/lastchristmas.flac
  ```

  This should say about `211.20`. A mark for the ear: at 0:32.91 the deep bass comes in; the drum roll before it starts at 0:31.54. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture lastchristmas_solo 22s 25.3s
python render.py picture lastchristmas_rave 33.5s
python render.py picture lastchristmas_trip 41.9s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film lastchristmas_solo
python render.py film lastchristmas_rave
python render.py film lastchristmas_trip
```

The films go to `films/`. A piece only, for example one second: `python render.py film lastchristmas_solo --part 22-23`.

## What you can change

**A golden heart.** Put your own colours into `lastchristmas.py`, below the two `import` lines:

```python
from functools import partial

from . import looks, shapes


def my_colours():
    """The colours of this film, but the heart and the tinsel are golden."""
    colours, palette, figures, *rest = looks.lastchristmas()
    figures["heart"] = partial(shapes.heart, col=(1., .55, .10), col2=(1., .88, .50))
    palette["tinsel"] = (1., .72, .25)
    return colours, palette, figures, *rest
```

Then write `"look": "my_colours"` for `lastchristmas_solo` in `film.json`, and draw the pictures at 22 s and 25.3 s again. The name must not be one that `engine/xmas/looks.py` has already. A colour is red, green, blue; 1 is full light, a little more than 1 glows.

| What | Where | Try |
|---|---|---|
| How hard the heart beats | `lastchristmas.py`, a new line after `beatheart` in `lastchristmas_rave` | `q.set(SCALE=1 + .2 * q.K + .25 * q.S)`, about twice as hard. Look at 15.5 s and 15.8 s |
| Arms of the flower | last number in `kaleido(s, 26, 30, 8)` | 6 or 12 |
| The letters you dive into | `inside(s, 52, [2, 1], "*@")` | `"W@"` |
| Lasers | the list `plan` in `lastchristmas_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Which part of the song | `film.json`, `"bars"` | `[38, 42]`: five seconds with the heart |

`python tools/dry.py lastchristmas_solo` goes through the film without drawing and finds typing mistakes in seconds. All scenes: [docs/REFERENCE.md](../../docs/REFERENCE.md#score).

## Files

| | |
|---|---|
| `lastchristmas.py` | The three choreographies: `lastchristmas_solo`, `lastchristmas_rave`, `lastchristmas_trip` |
| `film.json` | Names, song, bars, look and settings of the three films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). If you change bursts, cuts or the heartbeat, count again: `python tools/flash.py films/lastchristmas_rave.mp4`
- The heart nearly fills the picture. If it beats much harder, its sides are cut off.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
