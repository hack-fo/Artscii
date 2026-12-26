# santadan

A green and gold Christmas tree: alone in the dark, at a rave, and coming apart.

![Four stills: the tree hanging crooked, Santa in sunglasses over the crowd, a flower with six arms made of the tree, the tree from close by](preview.jpg)

*From the left: `santadan_solo`, `santadan_rave`, `santadan_trip`, `santadan_solo`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `santadan_solo` | 50.4 s, 1512 pictures | 1:04.1 to 1:54.5, bars 46.75 to 83.5 | The tree alone |
| `santadan_rave` | 48.3 s, 1450 pictures | 2:53.8 to 3:42.2, bars 126.75 to 162 | Lasers, crowd |
| `santadan_trip` | 50.4 s, 1512 pictures | 1:04.1 to 1:54.5, bars 46.75 to 83.5 | The tree comes apart |

| | |
|---|---|
| Song | Dream Scheme - Santadan (Extended Mix) |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | `santadan`: green needles, gold tinsel, red, gold and white baubles |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts |

## Scenes

Seconds of the film. Called in `santadan.py`; the functions are in `engine/xmas/score.py` ([reference](../../docs/REFERENCE.md#score)), `climb` in `scenes.py`.

### santadan_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Pieces fly together, zoom steps on the drums | `slam`, `stutter` |
| 3.4 | Sucked into one point | `implode` |
| 4.5 | Full beat: burst, and back together | `boom`, `punch` |
| 7.2 | Wrung like a cloth, the horizon turns once round | `twister`, `barrel` |
| 9.9 | Second burst | `punch`, `boom` |
| 12.7 | Tiers slide like drawers, crooked horizon | `slicer`, `tilts` |
| 15.4 | Breathes in before every snare and pops | `gulp` |
| 18.2 | A burst stands still, the camera goes round | `bullet` |
| 20.9 | Jumps on every beat | `stomp` |
| 23.7 | Circling baubles, then from above | `orbitals`, `overhead` |
| 29.1 | Tiers fly up and stack, the camera climbs | `accordion`, `climb` |
| 31.9 | Only rings of light | `hologram` |
| 34.6 | All letters fall and jump back | `shed` |
| 37.4 | A red present | `pose("gift")` |
| 40.1 | Dive into the letters `*` and `&` | `inside` |
| 44.2 | Burst, zoom steps, sucked into a point | `boom`, `stutter`, `implode` |
| 48.3 | Last burst | `boom` |

### santadan_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | As solo, with lasers and crowd | `slam`, `stutter`, `implode` |
| 4.5 | Burst, dance, second burst at 9.9 | `boom`, `punch`, `dance` |
| 12.7 | Drawers, a burst on every bar, flying tiers | `slicer`, `bombs`, `accordion` |
| 20.9 | Wrung, jumping, breathing | `twister`, `stomp`, `gulp` |
| 29.1 | Letters fall, dive into the letter `&` | `shed`, `inside` |
| 34.6 | The room hangs upside down | `slicer`, `upside` |
| 37.4 | Santa in sunglasses over the crowd | `pose("santa")` |
| 42.9 | Santa bursts and is the tree again | `boom(frm="santa", to="tree")` |

### santadan_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Tunnel of wreaths, faster and faster | `tunnel` |
| 4.5 | Burst | `core`, `boom` |
| 7.2 | Flower with six arms | `kaleido` |
| 11.3 | The room turns a quarter on every beat | `twister`, `clockwork` |
| 12.7 | Through one tree after the other | `dive` |
| 18.2 | From above, tiers turn against each other | `mandala` |
| 23.7 | Santa in sunglasses, the camera flies into him | `pose("santa")` |
| 29.1 | Tunnel, dive into letters | `tunnel`, `inside` |
| 40.1 | A candy cane | `pose("cane")` |
| 44.2 | Flower with ten arms, sucked in, last burst | `kaleido`, `implode`, `boom` |

## Technique

The same for all six Christmas designs. Files are in `engine/xmas/`. Bars, scenes and camera keys: [Making a film](../../docs/MAKING_A_FILM.md).

| What | Where | How |
|---|---|---|
| Tree | `shapes.py`: `tree` | 148,900 points: 23,000 needles on 7 tiers, trunk, tinsel, star, presents. 360 bulbs, 60 baubles |
| Change of figure | `score.py`: `morph` | All figures have the same number of points; each moves to its new place |
| Burst | `ctl.py`: `CHUNK` | How far the pieces are out |
| Dance | `ctl.py`: `PUMP` | How far each point is moved to a second place, for example arms up |
| Settings | `ctl.py` | 180 numbers for each moment. Any picture can be drawn alone, after a [run-up](../../docs/MAKING_A_FILM.md#run-up) |
| Drums | `songs.py`: `santadan_drums` | Kicks and snares, typed in on sixteenths. A hit is 1 and dies away |
| Letters on a surface | `glyphs.py`: `RAMPS` | One letter for 3 x 5 light values, by brightness. Each material has its own row |
| Letters at an edge | `glyphs.py`: `shape_lut` | The 15 values become on or off; a table gives the most similar letter |
| No flicker | `kernels.py`: `typeset` | The old letter stays until a new one fits clearly better |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/santadan.wav` (or another ending): **Extended Mix**, 4:15.09, full beat and bass at 1:08.57. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture santadan_solo 22.7s 42.7s
python render.py picture santadan_rave 40.6s
python render.py picture santadan_trip 8.9s
python render.py film santadan_solo
python render.py film santadan_rave
python render.py film santadan_trip
python render.py film santadan_rave --part 40-41    # one second
python tools/dry.py santadan_solo                   # finds mistakes, draws nothing
```

## Change

| What | Where | Values |
|---|---|---|
| Colours | `film.json`: `"look"` | `"lastchristmas"`: violet tree, pink present. Only for solo: this look has no `santa` |
| A scene | `santadan.py`: `gulp(s, 58, 60)` in solo | `forest(s, 58, 60)`: many jumping trees, see 16.2 s |
| The figure at 37.4 s | `santadan.py`: both `"gift"` in the line `pose(s, 74, 76, "gift", ...)` | `"santa"`, `"cane"` |
| Arms of the flower | Last number in `kaleido(s, 52, 55, 6)` | 8, 10, 12 |
| Letters of the dive | `inside(s, 76, [2, 1], "*&")` | Dense ones, for example `"8@"` |
| Lasers | List `plan` in `santadan_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Part of the song | `film.json`: `"bars"` | `[50, 58]`: 11 s. Only the bars above have scenes |
| Size of the letters | `film.json`: add `"letters": 9` | 120 x 128 small characters on black |

## Files

| | |
|---|---|
| `santadan.py` | The three choreographies |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). After changes, count again: `python tools/flash.py films/santadan_solo.mp4`
- Strong video compression blurs the blocks at the bursts.
- Timed to this song only.
