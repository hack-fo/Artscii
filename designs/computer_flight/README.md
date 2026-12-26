# computer_flight

One flight over Tórshavn without a cut: green lines, a light from the lighthouse that makes the town real, a town that closes like a book.

![Four stills: the lighthouse in a green wire world, the harbour with real houses, the town folded overhead, the church with a spark in the first cut](preview.jpg)

*The first three: `computer_flight_v2_steady`. The last: `computer_flight`, the first cut.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `computer_flight_v2_steady` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Finished version, calm camera |
| `computer_flight` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | First cut, the camera swings after a spark |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`fold`) |
| Look | `machine`: green lines; real town violet, pink, blue, golden lamps |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

Seconds of the film.

### computer_flight_v2_steady

No scenes: `flight_steady.py` draws one flight. `reach` is the light, `bend` the ground.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | The lighthouse, its light grows with every tick | `reach` |
| 1.8 | The light runs ahead, a step on every chord | `reach` |
| 8.8 | At the church, low drums pull the light back | `reach` |
| 10.6 | Every call of the voice wakes more houses | `reach` |
| 15.0 | Only the voice: a small circle of light | `reach` |
| 15.9 | First drop: all real, waves in the ground | `reach`, `bend` |
| 21.8 | A siren pulls the light in; 22.9 out again | `reach` |
| 23.9 | Over the water, rings run through the town | `rings` |
| 29.9 | A ring for every bass note | `rings` |
| 33.4 | Green lines again; 36.9 real again | `reach` |
| 40.4 | No drums: green lines, a rain of characters | `draw` |
| 43.9 | Second drop: the far land rises, closed at 50.0 | `bend` |
| 50.0 | Inside the book, golden streets overhead | `bend` |
| 56.1 | The light goes out in steps, then green fades | `reach` |

### computer_flight (first cut)

In `flight.py`.

| Seconds | Scene | Function |
|---|---|---|
| 1.8 | A spark with three ribbons leaves the lighthouse | `spark`, `tail` |
| 10.1 | Round the church | `seat` |
| 15.9 | First drop: the light runs through the town | `reach` |
| 29.9 | Over the water, the town curls into a roll | `seat`, `curl` |
| 47.4 | The roll opens, flat at 51.0 | `curl` |
| 56.1 | From above, in a circle of light | `seat`, `reach` |

## Technique

| What | Where | How |
|---|---|---|
| Two worlds | `draw`, `k_wave` | Wire and real town are both computed. The real one shows inside `reach`. |
| Radius of the light | `reach(b, E)` | Centre and metres for each bar. |
| Steps on hits | `climbed(b, hits, values)` | Goes to the next value on each hit, softly, in about 1/20 bar. |
| Book | `bend(b)` | 14 numbers: land beyond a line turns by 0 to 180 degrees round a back. |
| Calm camera | `flight_steady.npz` | Place, direction, roll and angle of view, worked out once, 256 for each bar. |
| Music | `CHORDS`, `TOMS`, `CALLS`; `ears(s)` | Bars, typed in; loudness of voice and bass from `engine/heard/`. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture computer_flight_v2_steady 12s 49.8s
python render.py picture computer_flight 9.8s
python render.py film computer_flight_v2_steady
python render.py film computer_flight
```

A single picture takes long: 100 moments (50 pictures) before it are drawn first, for the trails of light. Other films: 64. See [run-up](../../docs/MAKING_A_FILM.md#run-up).

## Change

| What | Where | Values |
|---|---|---|
| Fold | `flight_steady.py`: `SHUT, BIG = (80., 83.5), 130.` | Start bar, end bar, radius in metres. `(80., 82.), 300.`: faster, wider. Look at 47 s |
| Lights in the town | `flight_steady.py`: `PLACES` | Place in metres, colour (`VIO`, `ROSE`, `BLUE`), strength, reach |
| Reach of the light | `flight_steady.py`: `GOING`, `CALLED` | Metres, one value for each hit |
| Fade | `film.json`: `"fade": [0.35, 1.4]` | Seconds at the start and the end |
| Camera of the first cut | `flight.py`: `BACK`, `HIGH`, `WIDE` | Bars behind the spark, height in the picture, angle of view. Lists: bars, values |

## Files

| | |
|---|---|
| `flight_steady.py` | The finished version |
| `flight_steady.npz` | Its camera, heights of the ground along the fold |
| `flight.py` | The first cut |
| `flight_computer.npz` | The way of its spark |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- The first cut swings and rolls a lot. It can make people dizzy.
- The program that made the `.npz` files is not included. For another way, make a `.npz` with the same names, or use camera keys as in [comedown_flight](../comedown_flight/README.md).
- Timed to this song only.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
