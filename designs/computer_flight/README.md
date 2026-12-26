# computer_flight

One flight over Tórshavn without a cut. At first the town is only green lines, as a machine would see it. From the lighthouse a light goes out, and what it touches becomes real. In the second drop the town closes over us like a book.

![Four stills: the lighthouse in a green wire world, the harbour with real houses, the town folded overhead, the church with a spark in the first cut](preview.jpg)

*The first three: `computer_flight_v2_steady`. The last: the first cut, `computer_flight`.*

## Facts

| | |
|---|---|
| Films | `computer_flight_v2_steady` (the finished version, calm camera) and `computer_flight` (the first cut: a spark flies ahead and the camera swings after it), 59.8 s each (1794 pictures, 1080x1920, 30 a second) |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:36.3 to 2:36.1, bars 54.95 to 89.1 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed, in the kind `fold`. `setup_engine.py` makes it together with the others |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `machine`: green lines; in the real town violet, pink, blue and golden lamps |

## What happens when

Seconds of the clip.

### computer_flight_v2_steady

There are no scenes, only one flight. The parts of the light are in `reach`, the folding in `bend`, both in `flight_steady.py`.

| Seconds | What you see |
|---|---|
| 0.0 | The lighthouse on Skansin. Its light grows with every tick |
| 1.8 | The light runs ahead of us over the town, a step on every chord |
| 8.9 | We are at the church. The light comes back to it on the low drums. Then every call of the voice wakes another ring of houses |
| 15.2 | Only the voice: the light shrinks to a small circle round the church |
| 15.9 | First drop: the whole town is real, and a wave runs through the ground on every bar |
| 21.8 | A siren pulls the light together over the harbour, and at 22.8 it breaks out again |
| 25 to 30 | Over the water, rings run through the town |
| 29.9 | The bass line sends a ring for every note. At 33.4 the machine sees the town again, at 36.8 it is real |
| 41.0 | No drums: green lines, and it rains characters |
| 43.9 | Second drop: the far half of the land rises and closes over us, finished at 50.0 |
| 50.0 | Inside the closed book. Golden streets hang overhead |
| 56.1 | Four strokes: the light goes out step by step, and only green is left |

### computer_flight, the first cut

The same story, but a spark with three coloured ribbons shows the way. The camera swings, the horizon rolls, and from about 30 s the town curls up into a roll instead of a book. At the end it is seen from above, in a circle of light.

## How it is made

**The town is real.** The land, all buildings, the streets and the lamps come from open map data, packed in `data/` (see [credits](../../README.md#credits-and-licences)). The C++ part in `engine/drone/` draws it for a camera at any place and gives back three pages: light, material and distance.

**Two worlds, one circle.** While the light is on its way, every picture is computed twice: once as wire, once as a real town. `reach(b, E)` answers one question: where does the light come from at bar `b`, and how many metres does it reach? For each point of the picture the distance to that place is worked out. Inside the circle the real town is used, outside the wire, and on the edge there is a seam of light (`k_wave`). The whole story of the first half is told with this one number that grows and shrinks with the music.

**Steps that belong to the music.** `climbed(b, hits, values)` jumps to the next value on every hit and stays there. The step is not hard, it takes about a twentieth of a bar. You see this often in this repository: a list of hits, a list of values, a soft step.

**The book.** `bend(b)` gives the engine fourteen numbers that say how space is bent. Here there is a line across the land, and everything beyond it is turned round this line by an angle from 0 to 180 degrees. So that there is no sharp crease, the line is a round back, `BIG` metres wide.

**The calm camera.** In the first cut the camera was computed from the spark, and it swung a lot. For the second version its way was worked out once with a lot of smoothing and stored in `flight_steady.npz`: place, direction, roll and angle of view, 256 times per bar. The program only reads it. The lens glides, and what dances is the town: the houses rise with the bass, rings run over the land, the lamps flash.

**The music.** Drums, chords, low drums and calls are lists of bars at the top of the file (`CHORDS`, `TOMS`, `CALLS`, ...). How loud voice and bass are comes from the measured curves in `engine/heard/`.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`. It compiles three kinds of the engine. This design uses `fold`, the one that can bend the land with a round back.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture computer_flight_v2_steady 12s 49.8s
python render.py picture computer_flight 9.8s
```

Before a single picture is drawn, 100 earlier ones are gone through, so that trails of light are right (`"run_up": 100` in `film.json`, other films: 64). That is why one picture takes much longer than one picture of a whole film.

```bash
python render.py film computer_flight_v2_steady
python render.py film computer_flight
```

## What you can change

In `flight_steady.py`, unless something else is said.

| What | Where | Try |
|---|---|---|
| When the town folds, and how round | `SHUT, BIG = (80., 83.5), 130.` | `(80., 82.), 300.` closes faster with a wider back. Look at 47 s |
| Coloured lights in the town | `PLACES`: place in metres, colour, strength, how far it reaches | Another colour for `VIO`, `ROSE` or `BLUE` in the line above |
| How far the light goes at the start | `GOING`, `CALLED` | Metres, one value for each hit |
| Fade at the start and end | `film.json`, `"fade": [0.35, 1.4]` | Seconds |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters. More of the town, less of the letters |

The way of the camera is in the `.npz` files. It cannot be edited like text. In the first cut you can change how the camera follows the spark: `BACK` (how far behind), `HIGH`, `WIDE` (angle of view) in `flight.py`, as pairs of bar and value.

## Files

| | |
|---|---|
| `flight_steady.py` | The finished version |
| `flight_steady.npz` | The way of its camera, and heights of the ground along the fold |
| `flight.py` | The first cut |
| `flight_computer.npz` | The way of the spark in the first cut |
| `film.json` | Names, song, bars, look and settings of both films |
| `preview.jpg` | The picture above |

## Known limits

- The program that worked out the camera ways is not part of this repository, only its result. For a new way you need a `.npz` with the same names, or a camera from keys like in [comedown_flight](../comedown_flight/README.md).
- The first cut swings and rolls a lot. Some people get dizzy from it.
- The films flash. See [Flashing light](../../README.md#flashing-light).
- If you publish a picture of the town, name the sources of the map, see the end of the main README.
