# greeting_happy_2027

A golden cliff, a town, a liquid drop, the eighteen Faroe Islands, a mirror ball: each turns into the next. The ball throws out the letters "Happy 2027!" and lands as the 0.

![Four stills: a golden mountain cut into slices over the water, the town rolled into a small green and gold planet, a liquid golden ball over a ring in the water, the sign Happy 2027 with the mirror ball as its zero](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `greeting_happy_2027` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Cliff, town, drop, islands, sign |
| `greeting_happy_2027_second_version` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Older version, more fireworks and scenes |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `nordic`: gold on violet and black, green streets, a violet ball |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

### greeting_happy_2027

The first four functions are in `melt.py`, `finale` and the order (`comedown_happy2027`) in `happy2027.py`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Five hits push a cliff of Kalsoy out of the sea | `mountain` |
| 1.8 | First drop: its plates fly up, together again at 3.6 | |
| 5.4 | They fly apart as a screw, at 9.0 as a stair | |
| 11.1 | The cliff melts. 15.6: four snares push it into the sea | |
| 16.1 | Tórshavn in green lines, roofs jump on the kicks | `city` |
| 21.6 | The town closes to a planet. 30.0: pressed to a drop | |
| 30.4 | Second drop: a liquid ball. 32.2: small balls. 35.8: a ring | `drop` |
| 37.6 | Eighteen drops become the islands. They fly apart twice, then melt | `country` |
| 48.4 | The mirror ball comes down in five steps | `finale` |
| 50.2 | Lamps from the ball write "Happy" | |
| 51.9 | The ball lands as the 0. Then "2" and "27!" | |
| 55.5, 57.3, 59.1 | One firework each | |

### greeting_happy_2027_second_version

| Seconds | Scene | Function in `happy2027_second.py` |
|---|---|---|
| 0.0 | From space down to the green town. 1.8: over the roofs | `arrival`, `through_town` |
| 9.0 | Along the cliffs. 15.6: over the edge | `along_the_wall`, `over_the_edge` |
| 16.1 | The town as a planet. 23.3: it folds up | `little_planet`, `fold_up` |
| 28.7 | The church clock. 30.4: a party at the harbour | `clock`, `party` |
| 37.6 | The town is a dome over the party | `dome`, `again` |
| 48.4 | The sign, with more fireworks | `finale` |

## Technique

| What | Where | How |
|---|---|---|
| Mountain | `strata.py`: `Rock` | Terrain cut at equal heights. Scenes change height, thickness, turn, place, light of each plate. |
| Burst on the bar | `melt.py`: `out_and_in(b, a, z)` | Opens after bar `a`, closed again exactly on bar `z`. |
| Liquid | `strata.py`: `liquid` | Sphere tracing. The distances to near drops are blended, so bridges grow between them. |
| Roofs that jump | `strata.py`: `Town`; `melt.py`: `city` | A map of the houses, one height for each roof. Kicks, bass, melody change it. |
| Sign | `happy2027.py`: `cast`, `Lights` | Font letters as lamps. Each lamp lands on the hit of its letter. |
| Camera | `melt.py`: `keyed` | Glides between keys, moves back when something flies apart. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture greeting_happy_2027 57.5s
python render.py film greeting_happy_2027
python render.py picture greeting_happy_2027_second_version 57.5s
python render.py film greeting_happy_2027_second_version
python tools/dry.py greeting_happy_2027      # finds mistakes, draws nothing
```

## Change

Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Colour of cliff, drop, islands | `strata.py`: `GOLD` | `(1., .30, .62)`: rose. Look at 3.7 s |
| When the cliff bursts | `melt.py`, `mountain`: `burst = [(32., 33.), ...]` | From bar to bar. `X[0]`, `X[1]`, `X[2]` in the code: how |
| How far it bursts | `melt.py`, `mountain`: `gap = ...` | |
| Camera | `melt.py`: `keyed([...])` in each scene | Bar, angle, distance, height, target height, angle of view (`country`: bar, angle, height, angle of view) |
| Fireworks | `happy2027.py`, `finale`: `bangs=[...]` | Bar, across, up, size, colours |
| Crowd | `happy2027.py`, `finale`: `CROWD=...` | `0.` |
| First word | `happy2027.py`, `finale`: `cast("Happy", ...)` | Five letters; each has a hit in `H` |

### Another year

The 7 is drawn by the line `seven = ...` in `finale` (`happy2027.py`). For **2028** replace this line with:

```python
    oval = lambda y, a, b: ((ux - .5) / a) ** 2 + ((uy - y) / b) ** 2 < 1
    seven = oval(.75, .46, .27) & ~oval(.75, .17, .10) | oval(.26, .52, .30) & ~oval(.27, .20, .12)
```

Look at 57.5 s. Only the 8 was tried; the 8 of the font does not work, its holes close up. Other digits: `ux` runs from 0 (left) to 1 (right), `uy` from 0 (bottom) to 1 (top).

## Files

| | |
|---|---|
| `happy2027.py` | Order, finale, sign; also unused scenes of the older version |
| `melt.py` | Mountain, town, drop, islands: what they do |
| `strata.py` | Draws plates, liquid, town |
| `older/greeting_happy_2027_second_version/happy2027_second.py` | The second version |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: hits are typed in. `engine/heard/` has curves only for `computer` and `comedown`.
- The 0 must be the second digit of the year: the ball lands there.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
