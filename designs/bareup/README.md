# bareup

New Year's Eve over an invented city: a rocket with a long fuse, and the party on the roofs.

![Four stills: the fuse runs round the rocket, drones draw a rocket over the harbour, the crowd under a ball full of light, the ball comes down](preview.jpg)

*Left two: `bareup_solo`. Right two: `bareup_rave`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `bareup_solo` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | A rocket with a long fuse |
| `bareup_rave` | 59.9 s, 1798 pictures | 1:13.7 to 2:13.6, bars 53.75 to 97.45 | The party on the roofs |

| | |
|---|---|
| Song | Bare Up - And You Thought |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | Solo: `rose` (warm white, gold, red). Rave: `neon` (cyan, pink, violet) |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts |

## Scenes

Seconds of the film. In `engine/xmas/`: `M` is `midnight.py`, `Z` is `showtime.py`, `party` is `party.py`, no prefix: `score.py`, `scenes.py`.

### bareup_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | A cork flies into the lens | `M.cork` |
| 1.7 | A clock before twelve | `Z.clock` |
| 3.1 | A spark runs along the fuse of a rocket | `Z.fuse` |
| 5.8 | Clock, a shaken bottle | `Z.clock`, `M.cork` |
| 8.6 | Fuse from above, clock, fuse close up | `Z.fuse`, `Z.clock` |
| 12.7 | The rocket coughs and droops | `Z.dud` |
| 14.1 | First drop: it goes off after all | `party.drop`, `Z.battery` |
| 16.8 | A rocket flies through the streets | `M.street` |
| 19.5 | Small mirror balls circle the big one | `party.play` |
| 22.3 | A burst runs backwards, the ball jumps | `party.drop`, `hush`, `punch` |
| 25.0 | Two glasses, the ball sinks in one | `M.toast`, `Z.sunk` |
| 30.5 | A bottle dances over the harbour | `M.jive` |
| 33.3 | Cloud of balls, a clock strikes three times | `party.play`, `Z.clock` |
| 36.0 | Second drop, out of the clock | `party.drop` |
| 38.7 | Up on a rocket, it bursts, ball from above | `party.play`, `M.burst` |
| 44.2 | A shell on every drum | `Z.fusillade` |
| 47.0 | 300 drones: rocket, bottle, glasses, clock | `Z.drones` |
| 52.5 | Clock, tunnel of wheels, the ball comes down | `Z.clock`, `party.play`, `M.descend` |
| 57.9 | Last burst; two glasses meet at 59.3 | `party.drop`, `cheers` |

### bareup_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Ball over the crowd, lasers, confetti cannons | `punch`, `lasers`, `M.cannons` |
| 3.1 | The ball fills with light on every eighth | `Z.charge` |
| 12.7 | It shakes, in big letters | `stutter` |
| 14.1 | First drop, dancing bottle, twisting ball | `party.drop`, `party.play` |
| 22.3 | Second burst, ball as an accordion | `party.drop`, `accordion` |
| 25.0 | Paper hats, tunnel of rings, ball as an equaliser | `party.play` |
| 36.0 | Second drop, a bottle pops, many balls | `party.drop`, `party.play` |
| 44.2 | The ball dances on its cable | `party.play` |
| 47.0 | Sparkler star, lights in the crowd | `M.sparkler`, `Z.torches` |
| 52.5 | The ball comes down in 15 steps | `M.descend` |
| 57.9 | Last burst, all lasers and shells | `party.drop`, `lasers`, `bouquet` |

## Technique

| What | Where | How |
|---|---|---|
| One spark, four scenes | `bareup.py`: `run = (55.6, 63.)` | Every `Z.fuse` gets the same start and end bar. |
| Gaps in the song | `engine/xmas/scenes.py`: `hush`, `QUIET` | The picture freezes, runs back, switches off, drains, is cut or wiped. |
| Drones | `Z.drones`, `Z.dots` | One drone for each grid square that the shape covers. A new figure on each chord. |
| Drums | `engine/xmas/songs.py`: `bareup_drums` | Kicks and snares, typed in. |

Bars, scenes and camera keys: [Making a film](../../docs/MAKING_A_FILM.md).

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/bareup.flac` (or another ending): 5:09.50, first drop at 1:27.77. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture bareup_solo 3.5s 48.5s
python render.py picture bareup_rave 10.5s
python render.py film bareup_solo
python render.py film bareup_rave
python render.py film bareup_solo --part 48-49    # one second
python tools/dry.py bareup_solo                   # finds mistakes, draws nothing
```

## Change

| What | Where | Values |
|---|---|---|
| Drone figures | `bareup.py`: `Z.drones(s, 88, 92, [...])` | `"star"` or `"hat"` for `"bottle"` (49.8 s). Names: `extra` of the look in `engine/xmas/looks.py` |
| Colours and ball | `film.json`: `"look"` | `rose`, `midnight`, `prism`: mirror ball. `neon`: crystal ball. `gold`: tower of glasses |
| Fuse | `bareup.py`: `run = (55.6, 63.)` | Lit on this bar, arrives on that bar (keep 63) |
| Gaps | `bareup.py`: `hush(s, bar, "...")` | `freeze`, `rewind`, `crt`, `hole`, `slash`, `cls` |
| Lasers | `bareup.py`: `lasers(s, a, b, "star")` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage` |
| Size of a burst | `bareup.py`: `size=` in `party.drop` | 3 to 5 |
| Size of the letters | `film.json`: add `"letters": 9` | 120 x 128 small characters |
| Part of the song | `film.json`: `"bars"` | `[53.75, 72]`. Scenes exist only for bars 53.75 to 97.45 |

`gold` prints the warning `Mean of empty slice`: ignore it.

## Files

| | |
|---|---|
| `bareup.py` | Both choreographies |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). After changes, count again: `python tools/flash.py films/bareup_solo.mp4`
- Strong video compression blurs the blocks at the bursts.
- Timed to this song only.
