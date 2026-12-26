# comedown_trip

You are the needle. One ride without a stop through the groove of a record as big as a country. The walls of the groove are the song itself: the left wall is the left channel, the right wall the right one.

![Four stills: the groove with a blue and a pink wall, the needle overhead, the record stopped in green, the spindle in the middle](preview.jpg)

## Facts

| | |
|---|---|
| Films | `comedown_trip_v2_record_ride` (the ride) and the older `comedown_trip_v1` (the town falls asleep and dreams), 59.9 s each (1797 pictures, 1080x1920, 30 a second) |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.5 to 1:55.4, bars 31 to 64.45 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`). The ride uses only its page, the older film flies over the town |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `night_`, a look of its own in `record_ride.py`: cyan and pink, then gold and violet, green when the record stops |

The design [jolabass_comedown](../jolabass_comedown/README.md) has its own copy of this ride as its background.

## What happens when

### comedown_trip_v2_record_ride

Seconds of the clip. There are no scenes, only one ride. Its way is in the tracks `UP`, `SIDE`, `ROLL`, `LOOP`, `WHIP`, `TILT`, `FOV`, `HOP` in `record_ride.py`.

| Seconds | What you see |
|---|---|
| 0.0 | Green. The needle hangs over the record and drops a little on every hit |
| 1.8 | First drop: we are in the groove, one wall cyan, one pink |
| 3.6 | The left wall is the floor, then the right one. At 5.4 up over the ridge into the next groove, twice, on the claps |
| 9.0 | Along the top of a ridge, then up, and head first down again |
| 12.5 | The needle comes after us and throws sparks |
| 14.3 | Along the wall. On the drum fill the horizon turns in four snaps |
| 16.1 | Gold and violet. At 17.9 straight across the ridges |
| 21.5 | A loop, with the needle overhead. From 25.1 it chases us |
| 28.7 | Green: the record stops, and a hand scratches it |
| 30.4 | Second drop: the walls close to a tube over us. At 34.0 it bursts open, at 37.6 one wall breaks over us like a wave |
| 43.9 | Thrown out. Back at the rim, every ridge is one band of the song |
| 50.5 | Round the spindle in the middle, past the golden label |
| 57.1 | Up and up, until the whole record is seen from above, with the arm. At 59.1 the needle lifts |

### comedown_trip_v1, the older film

| Seconds | What you see | Function in `dreaming_town.py` |
|---|---|---|
| 0.0 | The machine draws a moon behind the town | `moonrise` |
| 1.8 | The town stands up, comes over us and closes to a tube | `fold`, `tube` |
| 9.0 | The town as a planet, as a doughnut, as a record | `world`, `dough_hole`, `vinyl` |
| 16.1 | The houses dance, through a window into the next window | `houses_dance`, `windows` |
| 21.5 | In the harbour lies the town, and in its harbour the town | `deeper` |
| 24.2 | The lamps leave the streets and form figures | `swarm` |
| 28.7 | The town is wrung out | `wrung` |
| 30.4 | A second town upside down over the first, a race up the street, a kaleidoscope, a cube | `mirrored`, `race`, `mandala`, `cubes` |
| 41.2 | The ball hangs over the harbour like a moon. The church is drawn, and becomes real | `moon_party`, `church` |
| 44.8 | The town folds and rises over itself, a wrung tower of houses, dancing houses | `fold`, `town_rise`, `wrung_tower` |
| 53.7 | The dream runs backwards, and the town wakes up | `rewind`, `awake` |

## How it is made

**The song is cut into the walls.** At the first start `heard` in `groove.py` reads your song with ffmpeg and splits left and right into three bands: bass, middle, high. Then `cut` makes a table: for every small piece of the way, how far each wall leans out there. The bass swells at the foot, the middle makes waves half way up, the high notes are ripples under the ridge. A kick is a bulge that leans in, a clap is a hoop of light.

**How do you make a wave visible?** A real groove would show nothing but noise, because a sound swings hundreds of times a second. `under_glass` works like slow motion: it takes the beginning of each quarter (or eighth, or sixteenth) of a bar and stretches it 9, 44 or 330 times. So you see single swings, and they still belong to the sound you hear at that moment.

**The right moment.** Where you are on the record and when you are there belong together. The table is made backwards from the journey: at this angle the lens comes by on this bar, so here the sound of this bar has to be. This is why every kick is under you exactly when you hear it, even though the speed changes all the time.

**The picture** is made by walking along rays (ray marching). From each of 270 x 480 points a ray starts into the scene. A function says how far it is at least to the next wall. The ray goes just that far, asks again, and stops when it touches. The groove needs no triangles for that. It is a formula with a table in it, and it can close to a tube by changing one number.

**The camera** is a set of tracks, each for one thing: height, side, roll, angle of view. A track goes through its points without overshooting and without stopping (monotone cubic curve, class `Track`). That is what makes the ride feel heavy and smooth. `clear(...)` pushes the lens away when a wall comes too near.

**The speed** is a push on every kick (`_speed`). The scratch at 29.5 s is only a small table of positions for a hand that pulls the record back and forth. Because the way of the camera is computed from the angle of the record, everything runs backwards with it.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending), the version with 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).
- **The groove is not in this repository.** It is made from your copy of the song at the first start and kept in the `cache/` folder as `groove_comedown_....npz`, about 12 MB. The song can be heard again from this file. Do not publish it.

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture comedown_trip_v2_record_ride 21.9s
python render.py picture comedown_trip_v1 10s
```

```bash
python render.py film comedown_trip_v2_record_ride
python render.py film comedown_trip_v1
```

## What you can change

| What | Where | Try |
|---|---|---|
| All colours | `record_ride.py`, the line `CYAN, PINK, VIOLET, GOLD, WHITE, GREEN = ...` | `CYAN` and `PINK` are the walls at the start. Green and orange: `(.10, 1., .25), (1., .42, .04)`. Look at 7.6 s |
| How high the walls are | `groove.py`, `TOP = 40.` (metres) | `25.` gives low walls and much more sky. Below that the lens sticks out |
| How strong the song is in the walls | `record_ride.py`, `force(b)` | The 2nd to 5th number: kick, bass, middle, high. What the others do is told in `_field` in `groove.py` |
| How fast the ride is | `record_ride.py`, the second list in `_speed` (turns to a bar) | A little at a time. The table of the groove follows by itself |
| Where the lens goes | `record_ride.py`, `UP`, `SIDE`, `ROLL`, ... as pairs of bar and value | Change one value, draw one picture at that moment |
| How much slower the waves are | `groove.py`, in `cut`: `((.25, 9.), (.125, 44.), (.0625, 330.))` | Smaller numbers make finer waves |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

## Files

| | |
|---|---|
| `record_ride.py` | The ride: way of the lens, speed, colours, needle, what happens on which bar |
| `groove.py` | The record: cutting the song into the walls, and the painter that walks along the rays |
| `older/comedown_trip_v1/dreaming_town.py` | The older film |
| `film.json` | Names, song, bars, look and settings of both films |
| `preview.jpg` | The picture above |

## Known limits

- `groove.py` begins to cut at bar 30 and stops at bar 66 of the song. The tempo and the lists of kicks and claps are written for this song.
- In the ride a wall can come very close. Then the page shows few, large shapes for a moment.
- The films flash. See [Flashing light](../../README.md#flashing-light).
