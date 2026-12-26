# bareup_trip

A handful of solid things in a dark room: a cube made of 27 cubes, a knot, a twisted tunnel, a tower that wrings itself out, a whirlpool of columns. Each of them stays for five to fourteen seconds and moves with the drums.

![Four stills: the cube of 27 cubes, the yellow and violet knot, the tower, the flower over the columns](preview.jpg)

## Facts

| | |
|---|---|
| Films | `bareup_trip`, 59.9 s (1798 pictures, 1080x1920, 30 a second), and three older versions of the same length |
| Song | Bare Up - And You Thought, from 1:13.7 to 2:13.6, bars 53.75 to 97.45 |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | needed (`plain`). Only `bareup_trip_first_version` runs without |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `spectrum`, first version: `prism` |

## What happens when

Seconds of the clip. All scenes are in `living.py`, except the one marked with a star.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | 27 small cubes whirl in the dark. Every stroke pulls them closer | `first_cube` |
| 3.1 | They are one cube, and every drum turns a layer of it | `first_cube` |
| 8.6 | The three layers spin apart. At 12.7 it is wound up to nothing, and the picture is black for a moment | `first_cube` |
| 14.1 | First drop: a knot like a twisted rope. Lumps run through it with every kick. At the end it swallows us | `knot_alive` |
| 19.5 | Inside a square tunnel. Every snare turns the walls the other way, every drum sends a ring of light ahead | `tunnel_alive` |
| 25.0 | A tower of 48 slabs, each as wide as its part of the sound. Snares wring it | `tower_alive` |
| 30.5 | It is three towers, and they plait. At 33.9 we go over the top and fall down between them | `tower_alive` |
| 36.0 | Second drop: a whirlpool of columns, every kick sends a ring through it | `whirl_alive` |
| 41.5 | The tops of the columns fly up and become a flower that opens and shuts | `whirl_alive` |
| 47.0 | The mirrors of a ball stand over a harbour as a burst, a ring, a cube, a knot, a ball | `old` in `bareup_trip.py` * |
| 52.5 | The 27 cubes come back mixed up. Every drum puts one layer right | `last_cube` |
| 57.9 | The cube is whole. At 59.0 it opens once more, at 59.3 it shuts for good | `last_cube` |

\* This scene comes from the version before and is drawn by `Z.tiles` in `engine/xmas/showtime.py`.

## How it is made

**Real solid shapes in a page of letters.** Most scenes of this repository are clouds of points. This film has faces. `solid.py` is a small 3D renderer, written in Python and compiled by Numba. It paints into a page of 540 x 960 dots, 6 x 10 for every letter. After that the page goes through the same press as every other film, which picks a character for every 12 x 20 pixels.

What the renderer does, in this order:

1. `_raster`: draw every face, and keep the nearer one. It stores 1/distance for each dot, because that value can be interpolated in a straight line across a face.
2. `_shadow`: look at the scene once more, from the lamp, and note how far each beam gets. What lies behind that is in shadow.
3. `_shade`: colour x light, plus a glossy spot, plus a thin light on the rim. What is farther away gets darker.
4. `_soften`: blur the distances and compare them with the sharp ones. Where a thing stands clearly in front of something, the background around it goes black.

**Why the black rim matters.** A page has only 90 x 96 characters. Two coloured shapes on top of each other turn into mud. A dark line around the near one, a dark distance and a hard shadow bring back the depth. This is the main lesson of this film.

**Movement: arrive a little too far, then come back.** Nearly everything uses one of four helpers in `solid.py`: `E_` (fast away, softly there), `over` (a bit too far and back), `went` (how many hits there have been, every one takes its time) and `hit` (1 on the hit, then dying away). A layer of the cube turns by `went(...)` quarter turns. So it always stands straight between two drums, however fast they are.

**The cube solves itself by cheating.** `Cubes(..., solve=True)` starts with the finished cube and undoes a list of turns, the last one first. What comes out is the mixed-up beginning. Played forward, every drum puts one layer right, and it is whole on the last hit.

**The camera** is the class `Drums`: a kick pushes it closer, a snare swings it to the other side. It is one movement and never a cut. Inside the tunnel and the knot it follows the curve.

**The music.** Kicks and snares come from the table `bareup_drums` in `engine/xmas/songs.py`. The width of the tower comes from the measured spectrum of the song (`s.spec`): every slab has its own part of the sound, from low to high. A slower pulse that follows each kick (`s.Kslow`) makes shapes swell.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`. The film borrows the page and the harbour of the flight engine.
- The song as `songs/bareup.flac` (or another ending), the version with 5:09.50:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/bareup.flac
  ```

  This should say about `309.497`. The first drop is at 1:27.77. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture bareup_trip 4.2s 48s
python render.py film bareup_trip
```

The older versions:

```bash
python render.py picture bareup_trip_third_version 4.8s
python render.py picture bareup_trip_second_version 25.1s
python render.py picture bareup_trip_first_version 20.6s
```

`film` instead of `picture` (and no time) draws the whole film.

## What you can change

| What | Where | Try |
|---|---|---|
| Colours of the cube | `solid.py`, `FACES`: right, left, top, bottom, front, back as red, green, blue. 1 is full, more glows | White to red: `(1.30, .06, .06)` |
| Colours of the other shapes | `living.py`, the line `ICE, GOLD, PINK, VIOLET, MINT, FIRE = ...` | The knot uses `GOLD` and `VIOLET` |
| When the tower splits, when we fall | `living.py`, `tower_alive(..., split=76., fall=78.5)` | Bars |
| How far the camera swings | `living.py`, `Drums(s, b0, b1, swing=..., push=..., lean=...)` in each scene | `swing=0` holds it still |
| The figures at 47 s | `bareup_trip.py`, the list in `Z.tiles(...)` | `"ball"`, `"ring"`, `"knot"`, `"burst"`, `"cube"`, `"spiral"` |
| A camera that shakes with the drums | `bareup_trip.py`, `PUNCH`: `power` and `angles` | `power=.8, angles=.3`. 0 is off |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

After a change in `solid.py` the renderer is compiled again. That takes a minute or two.

## The older versions

| Film | What it is |
|---|---|
| `bareup_trip_third_version` | Figures made of small lights: cube, knot, a cube in four dimensions, loudspeaker, equaliser, pipes, a clock in a rain of characters |
| `bareup_trip_second_version` | Everything in one green, with zooms into letters made of clocks, until midnight at 12.7 s. Then all colours: kaleidoscopes, wrung houses, sheets of clocks |
| `bareup_trip_first_version` | The same idea in black and white until midnight. Does not need the flight engine |

## Files

| | |
|---|---|
| `bareup_trip.py` | Start of the film and the scene at 47 s |
| `living.py` | All other scenes, and their order (`trip`, at the end of the file) |
| `solid.py` | The renderer for solid shapes: faces, light, shadow, floor, tubes, the cube, the camera |
| `film.json` | Names, song, bars, look and settings of the four films |
| `older/*/` | One file for each older version |
| `preview.jpg` | The picture above |

## Known limits

- The renderer leaves out a face as soon as one of its corners is behind the lens. Very close to a wall a hole can appear.
- There is one lamp and one shadow map of 360 x 360 dots, so shadows have steps at their edge. On a page of letters nobody sees them.
- `bareup_trip_first_version` is drawn without the automatic limit for flashes. See [Flashing light](../../README.md#flashing-light).
