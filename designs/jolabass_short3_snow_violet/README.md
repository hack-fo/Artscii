# jolabass_short3_snow_violet

Rave promo: slow glide over the harbour of Tórshavn in the snow; words of ice, laser, lightning and neon.

![Four stills: GET in cracking ice, JÓLABASS with snow and icicles, one name as a neon sign, all names together](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short3_snow_violet_v1` | 16.3 s, 489 pictures | 1:24.0 to 1:40.3, bars 46.9 to 56 | A glide in the snow |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `violet` in `snow.py`: violet, ice blue, warm windows |
| Letters | Town: 90 x 96 characters of 12 x 20 pixels. Words: smooth graffiti. Snow: `*`, `+`, `.` |

## Scenes

The words are in the class `Say` in `say.py`, the world is in `snow.py`.

| Seconds | Scene | Function in `say.py` |
|---|---|---|
| 0.0 | **GET** grows as frost; cracks at 0.2, flies apart at 0.5 | `before`, `cracks` |
| 0.6 | **READY**: cut out by lasers, then cut through | `before` |
| 1.5 | **FOR**: four strokes of lightning | `before`, `bolt` |
| 2.0 | Drop: **JÓLABASS** with snow and icicles, date, town | `evening`, `snow` |
| 3.4 | Title and date move up, the town name crumbles | `moved`, `evening` |
| 3.6 | Small lines and signature | `small_print` |
| 3.8 / 5.6 / 7.3 / 9.1 / 10.9 | One act each: neon sign, then it falls to snow | `evening`, `power`, `sparks` |
| 12.7 | All names | `evening`, `self.all` |
| 16.3 | End | |

## Technique

| What | Where | How |
|---|---|---|
| Camera | `snow.py`: `KEYS`, `_turned` | One glide, turned so that the tree moves to the left edge, beside the names. |
| Words | `Piece` | Painted once with snow and icicles, then only copied: moved, scaled, brighter, with holes. |
| Crumbling, frost | `Piece.noise`, `thr` | Every pixel has a number 0 to 1. All below `thr` disappear. |
| Breaking ice | `K.nearest`, `K.shards` | 70 random points; each pixel belongs to the nearest one. Each shard flies alone. |
| Neon | `K.field`, `K.neon` | Stored for each pixel: distance to the middle of the stroke, and when the pen passes. |
| Snow | `snow`, `self.wind` | 1150 flakes with depth. Bass and kicks make the wind faster. |
| Water | `cells`, `tree`, `SHORE` | Words (not the last list) and tree again, upside down, moved by waves. |

`K` is `snow_ink.py`.

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short3_snow_violet_v1 8.5s 15s
python render.py film jolabass_short3_snow_violet_v1
python tools/dry.py jolabass_short3_snow_violet_v1    # finds mistakes, draws nothing
```

## Change

In `say.py`, if no other file is named. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `rows`: text, height, base line, stretch upwards | `("DAGMAR", 300, 951, 1.52)` → `("THIRD DJ", 300, 951, 1.52)` |
| Name, in the list | `acts`: the same four | `("DAGMAR", 84, 955, 1.02)` → `("THIRD DJ", 84, 955, 1.02)` |
| GET, READY, FOR | `self.get`, `self.ready`, `self.for_` | Text |
| JÓLABASS, date, town | `self.jola`, `self.date`, `self.place` | Text |
| Small lines, signature | `small_print` | Any text |
| Letter colours | `top`, `bottom`, `block`, `wide` of each `Piece` | |
| Neon colours | `self.tubes`, one for each act | Red, green, blue, 0 to 1 |
| Snow | `n = 1150` | `4000`: snowstorm. Look at 8.5 s |
| Tree | `tree(..., high=9.6, wide=3.0, n=190)`: metres, lamps | `high=14., wide=4.4, n=300` |
| Place of the tree | `snow.py`: `SPOT` | |
| Northern lights, strength | `AUR=1.05 + ...` in `comedown_snow`, `snow.py` | `AUR=.3` |
| Northern lights, colour | `AU1R` to `AU2B` in `VIOLET`, `snow.py` | |

- Change a name in `rows` **and** `acts`. Wide words get smaller by themselves; then give them more stretch.
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. Small letters become capitals (`ó`: shorter accent), other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.

## Files

| | |
|---|---|
| `snow.py` | Camera, light, look, bars on which the windows light up |
| `say.py` | Words, snow, tree; not the `say.py` of `engine/xmas/` |
| `snow_ink.py` | Pixel work for `say.py` |
| `film.json` | Name, song, bars, cut, look, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only.
- Calculated from bar 46 to 57, shown from 46.9 to 56 (`bars`, `cut` in `film.json`).
- The times are fixed for five acts: the first name on bar 49, then one a bar.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
