# jolabass_short3_snow_violet

The quiet one. A slow glide over the harbour of Tórshavn in the snow, violet northern lights, a tree of light on the quay. In front of it words of ice, laser, lightning and neon.

![Four stills: GET in cracking ice, JÓLABASS with snow and icicles, one name as a neon sign, all names together](preview.jpg)

## Facts

| | |
|---|---|
| Film | `jolabass_short3_snow_violet_v1`, 16.3 s (489 pictures, 1080x1920, 30 a second) |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 1:24.0 to 1:40.3, bars 46.9 to 56 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | the town: letters, 90 x 96 characters of 12 x 20 pixels. The words: smooth graffiti with small characters on their surface. The snow: `*`, `+` and dots |
| Colours | a look of its own, `violet`, in `snow.py`: violet, ice blue, warm windows |

## What happens when

Seconds of the clip. The world is in `snow.py`, everything written is in the class `Say` in `say.py`.

| Seconds | What you see | Where in `say.py` |
|---|---|---|
| 0.0 | **GET** grows as frost. At 0.2 it cracks, at 0.5 it flies apart | `before`, `cracks` |
| 0.6 | **READY** is cut out of the night by lasers, then cut through | `before` |
| 1.5 | **FOR**: four strokes of lightning | `before`, `bolt` |
| 2.0 | The drop: **JÓLABASS** with snow on top and icicles below, date, town. A ring pushes the snow away | `evening`, `snow` |
| 3.4 | Title and date move up, the town name crumbles | `moved`, `worn` |
| 3.6 | The two small lines and the signature | `small_print` |
| 3.8 / 5.6 / 7.3 / 9.1 / 10.9 | One act each: a spark writes the name as a neon tube, it flickers on, burns with the drums, falls to snow. The snow flies to the next name | `evening`, `power`, `sparks` |
| 12.7 | All names together | `evening`, `self.all` |
| 16.3 | End | |

## How it is made

**One movement for the whole film.** The camera makes one glide (`KEYS` in `snow.py`, seven positions). Only its direction is found by the computer: the tree has to start in the middle of the picture and slide to the left edge, so that it stands beside the names at the end. `_turned` finds for each moment where the camera has to look for that: it tries the middle of an interval, keeps the better half, and does this 26 times.

**A piece of graffiti once, then only light.** `Piece` paints a word one time: letters from the marker alphabet (`engine/xmas/jola.py`), colours from top to bottom, dark block, light rim. Snow on it: go up each column, and where a letter begins, put a cap about a tenth as thick as the letter is high. Icicles: thin triangles from the lowest pixel of a column. While the film runs, the piece is only copied: bigger, shifted, brighter, or with holes.

**Holes make it crumble.** Every piece has a cloud of noise, a number between 0 and 1 for each pixel. `thr` rises from 0 to 1, and all pixels below it are gone. The same trick lets the frost grow, backwards.

**Breaking ice.** 70 random points. Every pixel belongs to its nearest point; that gives 70 shards. The border between two shards is the crack. Then every shard gets its own flight and turn.

**Neon.** For each pixel two things are stored: how far it is from the middle line of the letter, and when the pen passes there. The first makes tube and glow, the second lets the spark write.

**Snow that hears the bass.** 1150 flakes with a depth. Near ones are bigger, brighter and faster. The wind is a sum: the louder the bass and the kicks, the faster it grows. So the snow never jumps, it only hurries.

**Mirror.** The names, the tree and the lights appear once more in the water: upside down, flatter, pushed to the side by waves (`SHORE` is the line of the water).

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending). Length 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture jolabass_short3_snow_violet_v1 8.5s 15s
python render.py film jolabass_short3_snow_violet_v1
```

Without drawing, only to look for mistakes:

```bash
python tools/dry.py jolabass_short3_snow_violet_v1
```

## Your own words, names and date

All in `say.py`, in `Say.__init__`.

| What | Where |
|---|---|
| GET, READY, FOR | `self.get`, `self.ready`, `self.for_` |
| JÓLABASS, date, town | `self.jola`, `self.date`, `self.place` |
| Names, one at a time | the list `rows`: one row for each act; for each line: text, height, base line, how much it is stretched upwards |
| Names, all together | the list `acts`: text, height, base line, stretch |
| Small lines, signature | the function `small_print` |

- **A name has to be changed in `rows` and in `acts`.** Example: `("DAGMAR", 300, 951, 1.52)` → `("THIRD DJ", 300, 951, 1.52)` and `("DAGMAR", 84, 955, 1.02)` → `("THIRD DJ", 84, 955, 1.02)`.
- Words that are too wide get smaller by themselves. Then give them more stretch, so that they are not too flat.
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. Small letters become capitals; ó is an Ó with a shorter accent. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`. The small lines use a normal font and can do everything.

## What you can change

| What | Where | Try |
|---|---|---|
| How much snow | `say.py`: `n = 1150` | `4000`: a snowstorm. Look at 8.5 s |
| The tree | `say.py`: `def tree(..., high=9.6, wide=3.0, n=190)`: height and width in metres, number of lamps | `high=14., wide=4.4, n=300` |
| Colours of the neon tubes | `say.py`: `self.tubes`, one for each act | |
| Colours of the letters | `top`, `bottom`, `block`, `wide` of each `Piece`, red green blue, 0 to 255 | |
| Strength of the northern lights | `snow.py`: `AUR=1.05 + ...` in `comedown_snow` | `AUR=.3` |
| Colour of the northern lights | `snow.py`: `AU1R, AU1G, AU1B` and `AU2R, AU2G, AU2B` in `VIOLET` | |
| Where the tree stands | `snow.py`: `SPOT` | |

## Files

| | |
|---|---|
| `snow.py` | The world: camera, light, look, on which bars the windows light up |
| `say.py` | The words, the snow, the tree |
| `snow_ink.py` | The fast pixel work for `say.py`: copying pieces, neon, shards, flakes |
| `film.json` | Name, song, bars, cut, look, fade |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/jola.py` (the alphabet).

## Known limits

- This folder has its own `say.py`. It is not the one in `engine/xmas/` that the two long promos use.
- The film is worked out from bar 46 to 57, but only 46.9 to 56 is shown (`bars` and `cut` in `film.json`).
- With five acts the times are fixed: the first name stands on bar 49, the next ones a bar later each.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
