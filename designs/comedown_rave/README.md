# comedown_rave

A ship as big as the harbour over Tórshavn, a crowd dances under it. Outside its light the town is green lines, inside it is real.

![Four stills: the ship over the crowd, the ship from above in the green world, it lifts people and houses, the crowd from close by](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `comedown_rave_v1_mothership` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | A ship over the harbour, a crowd |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `night_` in `mothership_rave.py`: pink and cyan on dark violet |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

In `mothership_rave.py`: `inside` draws the tunnel, `outside` everything else. The last column says what makes the scene.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Green lines: a crowd on a raft. Hits light the ship's rings | `hull_of` |
| 1.8 | First drop: the clouds open, the ship in colour | `clouds_of` |
| 3.6 | Beams find Tinganes, the old houses | `beams_of` |
| 7.2 | Under the rim, round the ship, above it | `ONE`, `real_of` |
| 14.3 | Drum fill: the ship rocks | `ship` |
| 16.1 | On the raft, eight beams. 23.3: all land is real | `crowd_of`, `real_of` |
| 28.7 | Break: a wide beam lifts people, boats, small houses | `RISE`, `things_of` |
| 30.4 | Second drop: a tunnel, round, then with six corners | `inside` |
| 34.0 | Above the ship. 37.8: melody notes run over the water | `TWO`, `NOTES` |
| 43.9 | Deep note: the ship sinks, the crowd ducks | `ship`, `crowd_of` |
| 44.8 | It lifts, the crowd jumps | `crowd_of` |
| 50.3 | Round Tinganes, back to the raft | `TWO` |
| 56.2 | Straight up into the loudspeaker | `TWO` |
| 59.1 | Last hit: the ship is gone, a streak of light stays | `ship`, `beams_of` |

## Technique

| What | Where | How |
|---|---|---|
| Shape of the ship | `saucer.py`: `_below`, `_above` | One curve, turned round once. The bass is added to it. |
| Loudspeaker | `ages` | Each of the last four kicks is a ring from the middle to the rim. |
| Wire or real | `real_of`; `saucer.py`: `mix` | The town is drawn twice. Real: in beams, from 8 s in a growing circle. |
| Beams | `saucer.py`: `shafts`; `airy` | Cones of light. `airy` dims a beam that passes over the lens. |
| Crowd | `_people`, `crowd_of` | Raft of 92 x 42 m. Arms, hats, delay: random numbers. In the break 15 rise. |
| Camera | `Flight`, `eye` | Smoothed over half a bar. It does not react to the music. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture comedown_rave_v1_mothership 7.6s
python render.py film comedown_rave_v1_mothership
```

## Change

In `mothership_rave.py`, if no other file is named. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Main colours | `PINK, CYAN, ... =` | `PINK` `(1., .45, .05)`: belly, beams, some hats orange. Look at 3.8 s |
| Size of the ship | `R0 = 130.` metres | `80.`: more sky. Look at 11.6 s |
| Hats | `HATS` | Five colours |
| Space between people | `_people`: `1.36`, `1.52` | Metres |
| Circle of light | `real_of(b)` | Radius in metres |
| Shape of the ship | `saucer.py`: `_below`, `_above` | One number at a time |
| Camera | `ONE`, `LIFT`, `TWO` | Bar, place, target, angle of view, roll |

## Files

| | |
|---|---|
| `mothership_rave.py` | The film: ship, camera, beams, people |
| `saucer.py` | Draws ship, beams, clouds, crowd, raft, tunnel |
| `film.json` | Name, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- The camera way fits a ship of 130 m. With another size it passes less close to the rim.
- Timed to this song only: `KICKS`, `CLAPS`, `NOTES` are lists of bars.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
