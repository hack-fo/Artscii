# midnight

New Year's Eve over a city at the water. Midnight is the first drop, at 11.25 s.

![Four stills: two glasses, the mirror ball over the crowd, a town made of golden streets, a cube with a clock on every side](preview.jpg)

*From the left: `midnight_solo`, `midnight_rave`, `midnight_trip`, `midnight_trip`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `midnight_solo` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | The city |
| `midnight_rave` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | The crowd |
| `midnight_trip` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | Figures of light |
| `midnight_trip_first_version` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | Older version |

| | |
|---|---|
| Song | Shere Kahnn - Guv Lang Syne |
| Tempo | 176 beats a minute, a bar lasts 1.364 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) only for `midnight_trip` |
| Look | `midnight`: dark blue, gold, champagne, some magenta |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts |

## Scenes

Seconds of the film. In `engine/xmas/`: `M` is `midnight.py`, `Z` is `showtime.py`, `F` is `figs.py`, no prefix: `score.py`.

### midnight_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | A rocket, a clock close to twelve | `M.climb_out`, `M.strike` |
| 3.1 | Mirror ball over the town | `M.belts` |
| 5.8 | Two glasses, a shaken bottle | `M.toast`, `M.cork` |
| 9.9 | The last ticks | `M.strike` |
| 11.25 | Midnight: the clock bursts | `M.burst`, `M.barrage` |
| 14.0 | A rocket through the streets | `M.street` |
| 16.7 | The cork flies into the lens | `M.cork` |
| 19.4 | A ball for every roof | `M.swarm` |
| 22.2 | Up from the streets, through clockwork | `M.climb_out`, `M.tube` |
| 28.0 | Ball shrinks; 29.0 second drop | `implode`, `M.burst` |
| 31.7 | The town is an equaliser | `M.equaliser` |
| 34.4 | Inside the ball, small balls | `M.tube`, `M.moons` |
| 39.9 | Two bursts, kaleidoscope | `M.burst`, `M.rosette` |
| 45.3 | Glasses, street, twisting ball | `M.toast`, `M.street`, `twister` |
| 50.8 | Four hits in big letters; 52.2 last burst | `stutter`, `M.burst` |

### midnight_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Ball comes down in 32 steps; from 3.1 crowd, lasers | `M.descend`, `lasers` |
| 11.25 | Midnight | `M.burst` |
| 14.0 | The ball pops on snares | `gulp` |
| 16.7 | A bottle dances | `M.jive` |
| 19.4 | Twisting ball, paper hats | `twister`, `M.hats` |
| 24.9 | A star from a sparkler | `M.sparkler` |
| 29.0 | Second drop, ball as an accordion | `M.burst`, `accordion` |
| 34.4 | A ball for every roof, glasses | `M.swarm`, `M.toast` |
| 39.9 | Bursts, equaliser, bottle | `M.burst`, `M.equaliser`, `M.jive` |
| 48.1 | Twisting ball, end as in solo | `twister`, `stutter`, `M.burst` |

### midnight_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | A tunnel of lamps | `F.tunnel` |
| 3.1 | The drums build a cube | `F.Build` |
| 5.8 | Streets of Tórshavn from above | `Z.streets` |
| 9.9 | Five hits, five figures | `F.show` |
| 11.25 | Midnight: a loudspeaker | `F.Speaker` |
| 14.0 | Equaliser of lamps | `F.Equaliser` |
| 16.7 | Cube of 27 cubes, drums turn it | `F.Rubik` |
| 19.4 | Through balls, then coloured waves | `dive`, `Z.plasma` |
| 24.9 | A sea of lamps | `F.sea` |
| 26.9 | Four-dimensional cube, other figures | `F.Tesseract` |
| 29.0 | Second drop: the cube flies apart | `F.Rubik`, `F.show` |
| 34.4 | Tunnel, square chequered pipe | `F.tunnel`, `Z.pipe` |
| 39.9 | Cube with clocks, rain of characters | `Z.clock_cube` |
| 42.6 | Loudspeaker, four dimensions, fire | `F.Speaker`, `F.Tesseract`, `Z.fire` |
| 50.8 | Four hits in big letters; 52.2 last burst | `stutter`, `M.burst` |

## Technique

| What | Where | How |
|---|---|---|
| Crowd and lamps | `CROWD=1`, `RIG=1` | Rave: people in front, lamps above. City, ball, bottle and clock are those of solo. |
| Clock | `M.strike(..., hits)` | The hand jumps on each hit and is at twelve on the last. |
| Figures | `F.show(s, b0, b1, [(bar, "ring"), ...])` | 900 lamps fly from figure to figure; each is complete on its bar. |
| Four dimensions | `F.Tesseract` | 16 corners, turned in the fourth direction, divided by the distance there. |
| Sea | `F.sea` | Front row: the spectrum now. Rows behind: older. |
| Jumps | `PUNCH`, `engine/xmas/punch.py` | Trip only: kicks push the finished picture closer, snares turn it. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py` (only for `midnight_trip`).
- `songs/guvlangsyne.mp3` (or another ending): 1:46.37, drop at 1:04.09. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture midnight_solo 12.6s
python render.py picture midnight_rave 22.2s
python render.py picture midnight_trip 26.9s
python render.py picture midnight_trip_first_version 21.5s
python render.py film midnight_solo
python render.py film midnight_rave
python render.py film midnight_trip
python tools/dry.py midnight_trip      # finds mistakes, draws nothing
```

## Change

| What | Where | Values |
|---|---|---|
| Colours of the lamps | `midnight_trip.py`: `dye=(GOLD, ROSE)` | `(ICE, MINT)`, `FIRE`, `PINK`, `VIOLET`, or three numbers |
| Size of the lamps | `midnight_trip.py`: `size=.038` | `.070` closes the gaps of the 27-cube |
| Mix of the cube | `midnight_trip.py`: `seed=12` in `F.Rubik` | Any number |
| Figures | `midnight_trip.py`: names in `F.show` | `ball`, `ring`, `knot`, `knot5`, `burst`, `cube`, `spiral`, `gem`, `helix` |
| Jumps of the picture | `midnight_trip.py`: `PUNCH`, `power=1.` | 0 is off |
| Steps of the ball | `midnight_solo_rave.py`: `M.descend(..., 32)` | 8 or 16 are calmer |
| Colours and ball | `film.json`: `"look"` | `rose`, `prism`: mirror ball. `neon`: crystal ball. `gold`: tower of glasses |

Another look changes `midnight_trip` only in part. `gold` prints the warning `Mean of empty slice`: ignore it.

## Files

| | |
|---|---|
| `midnight_solo_rave.py` | `midnight_solo` and `midnight_rave` |
| `midnight_trip.py` | `midnight_trip` |
| `older/midnight_trip_first_version/` | First trip: clock wheels, folded dial, kaleidoscopes, town upside down |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, all but `midnight_trip` without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). After changes, count again: `python tools/flash.py films/midnight_solo.mp4`
- The same three films need `"pure": false` and `XMAS_FIRST=1` in `film.json`. Do not change them.
- The city in solo and rave is invented. `midnight_trip` shows the real map at 5.8 s.
- Timed to this song only.
- Published films and pictures of `midnight_trip` need the [map credit](../../README.md#credits-and-licences).
