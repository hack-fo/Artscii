# lastchristmas

A violet tree in neon light turns into a pink heart that beats with the drums.

![Four stills: the violet tree, the pink heart, three trees over a crowd with lasers, a snowflake](preview.jpg)

*From the left: two of `lastchristmas_solo`, `lastchristmas_rave`, `lastchristmas_trip`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `lastchristmas_solo` | 47.6 s, 1429 pictures | 0:31.2 to 1:18.9, bars 22.75 to 57.5 | The tree alone |
| `lastchristmas_rave` | 47.6 s, 1429 pictures | 0:31.2 to 1:18.9, bars 22.75 to 57.5 | Lasers, crowd |
| `lastchristmas_trip` | 47.6 s, 1429 pictures | 0:31.2 to 1:18.9, bars 22.75 to 57.5 | The tree comes apart |

| | |
|---|---|
| Song | BLVCK CROWZ - Last Christmas |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | `lastchristmas`: blue needles, pink tinsel, cyan and violet lights |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts and in `voxel` |

## Scenes

Seconds of the film. Called in `lastchristmas.py`; the functions are in `engine/xmas/score.py` ([reference](../../docs/REFERENCE.md#score)), `climb` in `scenes.py`.

### lastchristmas_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Drum roll: on every hit the pieces jump closer | `roll_in` |
| 1.7 | Sucked into a point, burst | `implode`, `boom` |
| 4.5 | Breathing, sliding tiers, camera moves on drums | `gulp`, `slicer`, `ratchet` |
| 9.9 | Leans and spins like a top | `top` |
| 12.7 | Second burst, camera spirals up, tiers fly up | `boom`, `climb`, `accordion` |
| 18.2 | Only rings of light | `hologram` |
| 20.9 | The tree becomes the heart and beats | `morph`, `beatheart` |
| 23.7 | The heart opens and is the tree again | `bloom` |
| 26.4 | A burst stands still, the camera goes round | `bullet` |
| 29.1 | Dance, camera flies an eight, circling baubles from above | `dance`, `eight`, `orbitals`, `overhead` |
| 34.6 | All letters fall and jump back | `shed` |
| 37.4 | Wrung, the room stretches away, dive into letters | `twister`, `vertigo`, `inside` |
| 44.2 | The music stops, lights out, only the star shines | in `lastchristmas.py` |
| 45.6 | Last burst | `boom` |

### lastchristmas_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Drum roll and first burst, with lasers | `roll_in`, `implode`, `boom`, `lasers` |
| 4.5 | Breathing, drawers, flying tiers | `gulp`, `slicer`, `accordion` |
| 12.7 | The heart over the crowd, four bars | `beatheart` |
| 18.2 | The heart opens and is the tree again | `bloom` |
| 20.9 | Every tier follows one band of the music | `equal`, `pendulum` |
| 23.7 | Jumping, wrung with a turning horizon | `stomp`, `twister`, `barrel` |
| 29.1 | A tree of coloured blocks | `voxel` |
| 31.9 | Many trees | `forest` |
| 34.6 | Long zoom, letters fall, dive into the `8` | `punch`, `vertigo`, `shed`, `inside` |
| 44.2 | Sucked into a point, last burst at 45.6 | `implode`, `boom` |

### lastchristmas_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Tunnel of wreaths, burst at 1.7 | `tunnel`, `core`, `boom` |
| 4.5 | Flower with eight arms | `kaleido` |
| 9.9 | Through one tree after the other | `dive` |
| 15.4 | The heart, the camera flies into it | `beatheart`, `fly` |
| 20.9 | Faster tunnel, burst at 23.7 | `tunnel`, `boom` |
| 26.4 | From above, tiers turn against each other | `mandala` |
| 30.5 | The room turns on every beat, dive into letters | `clockwork`, `inside` |
| 37.4 | Letters fall and jump back | `shed` |
| 40.1 | The tree becomes a snowflake | `pose("flake")` |
| 44.2 | The music stops, a present shakes | `rattle` |
| 45.6 | Last burst | `boom` |

## Technique

Tree, letters, drums: [santadan](../santadan/README.md#technique). Special here:

| What | Where | How |
|---|---|---|
| Heartbeat | `score.py`: `beatheart` | `SCALE=1 + .10 * q.K + .13 * q.S`: `q.K` kick, `q.S` snare |
| Drum roll | `engine/xmas/songs.py`: `ROLL` | The sixteenths of the roll in bar 23: one step of `roll_in` each |
| Silence in bar 55 | `dark` in `lastchristmas_solo` | Lights out within a beat, the star pulses. Trip: a present jumps on four hits |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/lastchristmas.flac` (or another ending): 3:31.20, deep bass from 0:32.91. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture lastchristmas_solo 22s 25.3s
python render.py picture lastchristmas_rave 33.5s
python render.py picture lastchristmas_trip 41.9s
python render.py film lastchristmas_solo
python render.py film lastchristmas_rave
python render.py film lastchristmas_trip
python render.py film lastchristmas_solo --part 22-23    # one second
python tools/dry.py lastchristmas_solo                   # finds mistakes, draws nothing
```

## Change

| What | Where | Values |
|---|---|---|
| Heartbeat | `lastchristmas.py`: new line after `beatheart` in `lastchristmas_rave` | `q.set(SCALE=1 + .2 * q.K + .25 * q.S)`: twice as strong. Look at 15.5 s and 15.8 s |
| Arms of the flower | Last number in `kaleido(s, 26, 30, 8)` | 6, 12 |
| Letters of the dive | `inside(s, 52, [2, 1], "*@")` | `"W@"` |
| Lasers | List `plan` in `lastchristmas_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Part of the song | `film.json`: `"bars"` | `[38, 42]`: five seconds with the heart |

### Your own colours

Example: a golden heart. Below the `import` lines of `lastchristmas.py`:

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

In `film.json`, for `lastchristmas_solo`: `"look": "my_colours"`. Look at 22 s and 25.3 s. The name must not exist in `engine/xmas/looks.py`. Colours: red, green, blue; 1 is full, more glows.

## Files

| | |
|---|---|
| `lastchristmas.py` | The three choreographies |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). After changes, count again: `python tools/flash.py films/lastchristmas_rave.mp4`
- A much stronger heartbeat: the picture cuts off the sides of the heart.
- Timed to this song only.
