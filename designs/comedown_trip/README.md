# comedown_trip

One ride through the groove of a giant record. The song is cut into its walls: left channel left, right channel right.

![Four stills: the groove with a blue and a pink wall, the needle overhead, the record stopped in green, the spindle in the middle](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `comedown_trip_v2_record_ride` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | The ride through the record |
| `comedown_trip_v1` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Older version: the town dreams |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `night_` in `record_ride.py`; `comedown_trip_v1`: `dream` |
| Letters | 90 x 96 characters of 12 x 20 pixels |
| Used by | [jolabass_comedown](../jolabass_comedown/README.md) has its own copy of the ride |

## Scenes

### comedown_trip_v2_record_ride

One take, `needle_ride` in `record_ride.py`. The last column: camera tracks and functions there.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Green. The needle drops on every hit | `tip` |
| 1.8 | First drop: in the groove, walls cyan and pink | `UP`, `look_` |
| 3.6 | The left wall is the floor, then the right one | `SIDE`, `ROLL` |
| 5.4 | Over the ridge into the next groove, twice | `HOP`, `UP` |
| 9.0 | Along a ridge, up, head first down | `RAIL`, `TILT` |
| 12.5 | The needle follows and throws sparks | `tip`, `sparks` |
| 14.3 | Along the wall. 15.6: the horizon turns in four snaps | `SIDE`, `SNAP` |
| 16.1 | Gold and violet. 17.9: across the ridges | `look_`, `BACK` |
| 21.5 | A loop, needle overhead. 25.1: it chases the lens | `LOOP`, `tip` |
| 28.7 | Green: the record stops. 29.5: a scratch | `scratch` |
| 30.4 | Second drop: a closed tube. 34.0: it opens | `ROOF` |
| 37.6 | One wall breaks over the lens like a wave | `ROOF` |
| 43.9 | Thrown out. Every ridge is one band of the song | `UP`, `lifts` |
| 50.5 | Round the spindle, past the golden label | `ROUND` |
| 57.1 | Up, the whole record. 59.1: the needle lifts | `OUT`, `tip` |

### comedown_trip_v1

| Seconds | Scene | Function in `dreaming_town.py` |
|---|---|---|
| 0.0 | A moon behind the town | `moonrise` |
| 1.8 | The town closes to a tube | `fold`, `tube` |
| 9.0 | The town as planet, doughnut, record | `world`, `dough_hole`, `vinyl` |
| 16.1 | Houses dance; through window after window | `houses_dance`, `windows` |
| 21.5 | In the harbour lies the town, again and again | `deeper` |
| 24.2 | The street lamps form figures | `swarm` |
| 28.7 | The town is wrung out | `wrung` |
| 30.4 | A second town overhead, a race, kaleidoscope, cube | `mirrored`, `race`, `mandala`, `cubes` |
| 41.2 | The ball over the harbour. 43.0: the church | `moon_party`, `church` |
| 44.8 | The town folds and rises, houses dance | `fold`, `town_rise`, `wrung_tower` |
| 53.7 | Backwards, then the town wakes up | `rewind`, `awake` |

## Technique

| What | Where | How |
|---|---|---|
| Song in the walls | `groove.py`: `heard`, `cut` | Bass, middle, high of each channel shape the walls. Kick: bulge. Clap: hoop of light. |
| Visible waves | `groove.py`: `under_glass` | The start of every 1/4, 1/8, 1/16 bar, stretched 9, 44, 330 times. |
| Timing | `groove.py`: `cut` | Each angle of the record holds the bar at which the lens passes it. |
| Picture | `groove.py`: `_field`, `ride` | Ray marching with 270 x 480 rays, no triangles. |
| Camera | `Track`, `_speed`, `scratch` | Cubic curves without overshoot, a push on every kick. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).
- The first picture writes `cache/groove_comedown_....npz` (12 MB). The song can be heard from it: do not publish it.

## Draw

From the main folder:

```bash
python render.py picture comedown_trip_v2_record_ride 21.9s
python render.py picture comedown_trip_v1 10s
python render.py film comedown_trip_v2_record_ride
python render.py film comedown_trip_v1
```

## Change

Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Colours | `record_ride.py`: `CYAN, PINK, ... =` | `(.10, 1., .25), (1., .42, .04)`: green and orange walls. Look at 7.6 s |
| Height of the walls | `groove.py`: `TOP = 40.` metres | `25.`: more sky. Lower: the lens sticks out |
| Strength of the song | `record_ride.py`: `force(b)` | 2nd to 5th number: kick, bass, middle, high. Others: `_field` in `groove.py` |
| Speed | `record_ride.py`: second list in `_speed` | Turns to a bar, small steps. The groove follows |
| Way of the lens | `record_ride.py`: `UP`, `SIDE`, `ROLL`, ... | Pairs of bar and value |
| Stretch of the waves | `groove.py`: `((.25, 9.), (.125, 44.), ...)` in `cut` | Smaller second number: finer waves |

## Files

| | |
|---|---|
| `record_ride.py` | Camera, speed, colours, needle |
| `groove.py` | Cuts the song into the walls, draws them |
| `older/comedown_trip_v1/dreaming_town.py` | The older film |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: tempo, kicks and claps are typed in. Only bars 30 to 66 are cut.
- Close to a wall the page shows few, large shapes.
- Published films and pictures of `comedown_trip_v1` need the [map credit](../../README.md#credits-and-licences).
