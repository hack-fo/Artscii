# midnight

The last eleven seconds of a year and the first minute of the next one, over a city at the water. Three films with the same music: `midnight_solo` shows the city, `midnight_rave` stands in the crowd, `midnight_trip` is made of figures of light. In all three it turns midnight at 11.25 s, on the first drop.

![Four stills: two glasses, the mirror ball over the crowd, a town made of golden streets, a cube with a clock on every side](preview.jpg)

*From the left: `midnight_solo`, `midnight_rave`, `midnight_trip`, `midnight_trip`.*

## Facts

| | |
|---|---|
| Films | `midnight_solo`, `midnight_rave`, `midnight_trip` and the older `midnight_trip_first_version`, 53.5 s each (1606 pictures, 1080x1920, 30 a second) |
| Song | Shere Kahnn - Guv Lang Syne, from 0:52.8 to 1:46.4 (its end), bars 38.75 to 78 |
| Tempo | 176 beats a minute, a bar lasts 1.364 s |
| Flight engine | only `midnight_trip` needs it (`plain`) |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Blocks for a moment at the bursts |
| Colours | `midnight`: dark blue, gold, champagne, some magenta |

## What happens when

Seconds of the clip. `M` is `engine/xmas/midnight.py`, `Z` is `engine/xmas/showtime.py`, `F` is `engine/xmas/figs.py`.

### midnight_solo (`midnight_solo_rave.py`)

| Seconds | Scene | Drawn by |
|---|---|---|
| 0.0 | A rocket climbs, opens, and there is a clock: one minute to twelve | `M.climb_out`, `M.strike` |
| 3.1 | The mirror ball over the town, its belts turn against each other | `M.belts` |
| 5.8 | Two glasses, then a bottle that somebody shakes | `M.toast`, `M.cork` |
| 9.9 | The last ticks, each from another side | `M.strike` |
| 11.25 | Midnight: the clock bursts, shells over the water | `M.burst`, `M.barrage` |
| 14.0 | After a rocket through the streets | `M.street` |
| 16.7 | The cork flies into the lens | `M.cork` |
| 19.4 | A ball for every roof | `M.swarm` |
| 22.2 | Up out of the streets and through the wheels of a clock | `M.climb_out`, `M.tube` |
| 28.0 | Everything is pulled together, and at 29.0 the second drop | `implode`, `M.burst` |
| 31.7 | The town is an equaliser, the water shows it again | `M.equaliser` |
| 34.4 | Inside the mirror ball, then small balls around the big one | `M.tube`, `M.moons` |
| 39.9 | It bursts twice, then a kaleidoscope | `M.burst`, `M.rosette` |
| 45.3 | Glasses, a street, the ball twists, shells | `M.toast`, `M.street`, `twister` |
| 50.8 | Four hits in big letters, and at 52.2 the last burst | `stutter`, `M.burst` |

### midnight_rave (`midnight_solo_rave.py`)

| Seconds | Scene | Drawn by |
|---|---|---|
| 0.0 | The ball comes down its cable in 32 steps, over the crowd, with lasers | `M.descend`, `lasers` |
| 11.25 | Midnight | `M.burst` |
| 14.0 | The ball breathes in before every snare and pops | `gulp` |
| 16.7 | A bottle dances | `M.jive` |
| 19.4 | The ball twists, then everybody wears a paper hat | `twister`, `party.play` |
| 24.9 | Somebody draws a star with a sparkler | `M.sparkler` |
| 29.0 | Second drop, then the ball as an accordion | `M.burst`, `accordion` |
| 34.4 | A ball for every roof, glasses | `M.swarm`, `M.toast` |
| 39.9 | More bursts, the town as an equaliser, the bottle again | `M.burst`, `M.equaliser`, `M.jive` |
| 48.1 | The ball twists between shells, then the end as in solo | `twister`, `stutter`, `M.burst` |

### midnight_trip (`midnight_trip.py`)

| Seconds | Scene | Drawn by |
|---|---|---|
| 0.0 | Through a tunnel of lamps | `F.tunnel` |
| 3.1 | The drums build a cube, one corner on each hit | `F.Build` |
| 5.8 | The streets of Tórshavn from above, turned and zoomed on the beat | `Z.streets` |
| 9.9 | Five hits, five figures | `F.show` |
| 11.25 | Midnight: a loudspeaker | `F.Speaker` |
| 14.0 | Columns of lamps round the ball, as high as the music is loud there | `F.Equaliser` |
| 16.7 | A cube of 27 cubes, every drum turns a slice | `F.Rubik` |
| 19.4 | Through one ball after the other, then slow coloured waves | `dive`, `Z.plasma` |
| 24.9 | A sea of lamps that shows what the song sounds like | `F.sea` |
| 26.9 | A cube in four dimensions and other figures | `F.Tesseract` |
| 29.0 | Second drop: the cube flies apart on every clap, more figures | `F.Rubik`, `F.show` |
| 34.4 | The tunnel in blue and pink, then a square chequered pipe | `F.tunnel`, `Z.pipe` |
| 39.9 | A cube with a clock on every side, in a rain of characters | `Z.clock_cube` |
| 42.6 | Loudspeaker, four dimensions, the ball in flames | `F.Speaker`, `F.Tesseract`, `Z.fire` |
| 50.8 | Four hits in big letters, and at 52.2 the last burst | `stutter`, `M.burst` |

## How it is made

**One world, three films.** Solo and rave use the same ball, bottle, clock and city. Two settings make most of the difference: `CROWD=1` puts people in front, `RIG=1` hangs lamps and lasers above. The camera does the rest: far away over the water, or low between raised arms.

**The clock knows when it is midnight.** `M.strike(s, 46, 46.86, .083, hits)` gets the bar on which it has to be twelve. For every hit before that, the hand is one step behind. It jumps onto the next step and swings a little, like a real station clock. So the clock is right by itself, and the drop is midnight.

**Figures of light (`figs.py`).** A figure is a function that says where some hundred lamps are. Between two figures the lamps fly, and the new figure is complete exactly on its bar. This is all it takes for "five hits, five figures":

```python
F.show(s, 46, 46.875, [(46, "ring"), (46.25, "cube"), (46.5, "knot"), (46.625, "gem"), (46.75, "burst")], ...)
```

**A cube in four dimensions** has 16 corners. Each corner is four numbers, +1 or -1. The cube is turned in the fourth direction, then divided by the distance there, exactly like a camera does it with three. What you see is the shadow of that.

**The sea is a history.** `F.sea` keeps the spectrum of the last moments. The front row is what you hear now. Every row behind it is a bit older. A kick lifts the front row, and you can watch it roll away.

**The music.** The drums are a table (`guvlangsyne_drums` in `engine/xmas/songs.py`). In `midnight_trip` the finished picture is also moved: `engine/xmas/punch.py` pushes it closer with every kick and throws it to another angle with every snare. The strength for each part of the song is in `PUNCH` at the top of `midnight_trip.py`.

**The camera** is a list of keys `k(bar, yaw, pitch, distance, height, roll)`. `"cut"` jumps. `"in"` starts slowly and gets faster, and is used right before a hit. `thrown(...)` is a camera that a burst has pushed away.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. `python setup_engine.py` is only needed for `midnight_trip`.
- The song as `songs/guvlangsyne.mp3` (or another ending). It has to be the short version with 1:46.37:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/guvlangsyne.mp3
  ```

  This should say about `106.42`. The drop (midnight) is at 1:04.09. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture midnight_solo 12.6s
python render.py picture midnight_rave 22.2s
python render.py picture midnight_trip 26.9s
python render.py picture midnight_trip_first_version 21.5s
```

```bash
python render.py film midnight_solo
python render.py film midnight_rave
python render.py film midnight_trip
```

## What you can change

| What | Where | Try |
|---|---|---|
| Colours of the lamps | `midnight_trip.py`, `dye=(GOLD, ROSE)` in `F.tunnel` or `F.show` | `(ICE, MINT)`. Also there: `FIRE`, `PINK`, `VIOLET`, or three numbers of your own |
| Size of the lamps | `midnight_trip.py`, `size=.038` | `.070` closes the gaps of the 27-cube |
| How the cube is mixed up | `midnight_trip.py`, `seed=12` in `F.Rubik` | any number |
| Which figures come | `midnight_trip.py`, the names in `F.show(...)` | `ball`, `ring`, `knot`, `knot5`, `burst`, `cube`, `spiral`, `gem`, `helix` |
| How hard the picture jumps | `midnight_trip.py`, `PUNCH`, `power=1.` | 0 is off |
| In how many steps the ball comes down | `midnight_solo_rave.py`, `M.descend(s, 38.75, 46.86, 5.2, 32)` | The 32. Eight or sixteen are calmer |
| All colours, and what the ball is | `film.json`, `"look"` | `rose`, `prism`: a mirror ball. `neon`: a ball of crystal. `gold`: a tower of champagne glasses. With `gold` Python may print the warning `Mean of empty slice`. The picture is fine |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

`python tools/dry.py midnight_trip` goes through the film without drawing and finds typing mistakes in seconds.

## Files

| | |
|---|---|
| `midnight_solo_rave.py` | The choreographies of `midnight_solo` and `midnight_rave` |
| `midnight_trip.py` | The choreography of `midnight_trip` |
| `older/midnight_trip_first_version/midnight_trip_first.py` | The trip as it was at first: wheels of a clock, a folded dial, kaleidoscopes, a town upside down |
| `film.json` | Names, song, bars, look and settings of the four films |
| `preview.jpg` | The picture above |

## Known limits

- `midnight_solo`, `midnight_rave` and the first version of the trip are drawn without the automatic limit for flashes (`"even_out": false`). See [Flashing light](../../README.md#flashing-light) before you change bursts.
- They also use an older way of zooming (`"pure": false`, `XMAS_FIRST=1` in `film.json`). Leave these settings as they are, or the pictures come out differently.
- The city in solo and rave is made up. The streets at 5.8 s in the trip are the real map of Tórshavn.
