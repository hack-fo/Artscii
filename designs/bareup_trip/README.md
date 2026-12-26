# bareup_trip

Solid shapes in a dark room, moved by the drums: cube, knot, tunnel, tower, whirlpool of columns.

![Four stills: the cube of 27 cubes, the yellow and violet knot, the tower, the flower over the columns](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `bareup_trip` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | Solid shapes in a dark room |
| `bareup_trip_third_version` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | [Older version](#older-versions) |
| `bareup_trip_second_version` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | [Older version](#older-versions) |
| `bareup_trip_first_version` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | [Older version](#older-versions) |

| | |
|---|---|
| Song | Bare Up - And You Thought |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`), not for `bareup_trip_first_version` |
| Look | `spectrum`; first version: `prism` |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

Seconds of the film. Functions are in `living.py`, `old` is in `bareup_trip.py`, `Z` is `engine/xmas/showtime.py`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | 27 cubes whirl, every stroke pulls them closer | `first_cube` |
| 3.1 | One cube, every drum turns a layer | `first_cube` |
| 8.6 | Its layers spin apart; black at 13.6 | `first_cube` |
| 14.1 | First drop: a knot, kicks send lumps through it | `knot_alive` |
| 19.5 | Inside a square tunnel, snares turn the walls | `tunnel_alive` |
| 25.0 | A tower of 48 slabs, snares wring it | `tower_alive` |
| 30.5 | Three towers; from 33.9 a fall between them | `tower_alive` |
| 36.0 | Second drop: columns, every kick sends a ring | `whirl_alive` |
| 41.5 | The tops fly up and become a flower | `whirl_alive` |
| 47.0 | Mirrors: burst, ring, cube, knot, ball | `old`, `Z.tiles` |
| 52.5 | Mixed-up cubes, drums put the layers right | `last_cube` |
| 57.9 | Whole. Opens at 59.0, shuts at 59.3 | `last_cube` |

## Technique

`solid.py` renders solid faces, compiled by Numba, into the page of the flight engine: 540 x 960 dots, 6 x 10 for each letter.

| What | Where | How |
|---|---|---|
| Faces | `_raster` | The nearer face wins; 1/distance is stored for each dot. |
| Shadow | `_shadow` | A second view, from the lamp. |
| Black rim | `_soften` | Blurs the distances. `_shade` then darkens the background round near edges, so that shapes stay apart. |
| Light | `_shade` | Colour x light, gloss, rim light, darker with distance. |
| Movement | `E_`, `over`, `went`, `hit` | Soft stop; too far and back; number of hits; 1 on a hit, then fading. |
| The solved cube | `Cubes(..., solve=True)` | Undoes a list of turns first. Played forward, it ends whole. |
| Camera | `Drums` | Kicks push it closer, snares swing it to the other side. |
| Tower | `tower_alive`, `s.spec` | A slab is as wide as its part of the spectrum. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/bareup.flac` (or another ending): 5:09.50, first drop at 1:27.77. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture bareup_trip 4.2s 48s
python render.py film bareup_trip
python render.py picture bareup_trip_third_version 4.8s
python render.py picture bareup_trip_second_version 25.1s
python render.py picture bareup_trip_first_version 20.6s
```

## Change

Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Colours of the cube | `solid.py`: `FACES` | Right, left, top, bottom, front, back. White to red: `(1.30, .06, .06)` |
| Other colours | `living.py`: `ICE, GOLD, PINK, VIOLET, MINT, FIRE = ...` | The knot uses `GOLD` and `VIOLET` |
| Tower splits, fall begins | `living.py`: `tower_alive(..., split=76., fall=78.5)` | Bars |
| Swing of the camera | `living.py`: `Drums(..., swing=, push=, lean=)` in each scene | `swing=0` holds it still |
| Figures at 47 s | `bareup_trip.py`: list in `Z.tiles` | `"ball"`, `"ring"`, `"knot"`, `"burst"`, `"cube"`, `"spiral"` |
| Picture jumps with the drums | `bareup_trip.py`: `PUNCH` | `power=.8, angles=.3`. 0 is off |

A changed `solid.py` is compiled again: a minute or two.

## Older versions

| Film | What it shows |
|---|---|
| `bareup_trip_third_version` | Figures of lights: cube, knot, four-dimensional cube, loudspeaker, equaliser, pipes, clock in a rain of characters |
| `bareup_trip_second_version` | Green zooms into letters. Midnight at 12.7 s, then colours, kaleidoscopes, wrung houses, clocks |
| `bareup_trip_first_version` | Similar, black and white until midnight |

## Files

| | |
|---|---|
| `bareup_trip.py` | Start, scene at 47 s |
| `living.py` | All other scenes; `trip` lists them in order |
| `solid.py` | Renderer, shapes, the cube, the camera |
| `older/*/` | One file for each older version |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, `bareup_trip_first_version` without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). After changes to it, count again: `python tools/flash.py films/bareup_trip_first_version.mp4`
- Faces with a corner behind the lens are left out: close to a wall a hole can appear.
- The shadow map has 360 x 360 dots: shadows have steps at the edge.
- Timed to this song only.
