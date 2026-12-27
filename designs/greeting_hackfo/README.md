# greeting_hackfo

A computer draws itself and a town, the town folds up, and lamps write "Happy new year from hack.fo", one letter on each drum hit.

![Four stills: the green computer with the voice line on its screen, the pink computer with the town folded up behind it, the town as a golden ring, the finished sign over the harbour](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `greeting_happy_new_year_from_hackfo` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Computer, town, sign |
| `greeting_happy_new_year_from_hackfo_first_version` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Older version |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`sheet`; first version: `plain`). `setup_engine.py` makes both |
| Look | `cyber`: green on black, from the drop pink, night blue, gold |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

### greeting_happy_new_year_from_hackfo

In `hackfo.py`: `computer_hackfo` until 15.8 s, then `drop`. The last column names functions inside them or in other files.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Five ticks draw the computer. 1.0: the voice line | `Machine.drawing` (`machine.py`), `voice` (`react.py`) |
| 1.8 | Green wire town, houses jump on chords. 3.6: screen in screen | `away`, `ring` (`react.py`) |
| 5.1 | The streets close into a ball | `s_world` (`engine/xmas/wire.py`) |
| 8.2 | Close to the screen. Low drums throw the computer about | `close`, `hop` |
| 10.6 | Into the screen, twelve times. 15.0: only the voice line | `Deep` (`react.py`), `voice` |
| 15.9 | First drop: the pink computer lands on every beat | `stomp`, `shots` |
| 19.4 | The town folds up behind and over it | `folded`, `under`, `lifts` |
| 22.9 | Flight through the town as a tube, computer ahead | `tube`, `rider`, `pilot`, `wake` |
| 28.1 | Four stabs, four pictures | `blink` |
| 29.9 | A piece of town curls to a pipe, then a ring | `dough` |
| 31.6 | Low over the ring. 35.1: through its hole. 36.9: low again | `dive`, `skim`, `through` |
| 38.6 | Drums send waves of houses round the ring | `whirl`, `lifted` |
| 40.4 | The ring flies apart. 42.1: the green computer, alone | `away_`, `lifted` |
| 43.9 | Second drop: the computer dances, a crowd at the harbour | `dance`, `party` |
| 47.4 | Lamps from the screen write the sign. 57.9: one firework | `hack_sign` (`sign.py`), `salvo` |

### greeting_happy_new_year_from_hackfo_first_version

| Seconds | Scene | Function (`engine/xmas/`: `air.py`, `demo.py`, `flights.py`; `sign.py`) |
|---|---|---|
| 0.0 | Green wire: the church, houses from below, the town as a ball | `orbit`, `well`, `planet` |
| 7.1 | A doughnut, a twisted tower, waves, a pipe | `dough`, `tower`, `waves`, `pipe` |
| 15.9 | First drop: a mirror ball over the harbour, fireworks | `chase`, `storm`, `plunge` |
| 28.1 | Four stabs, four places | `orbit` |
| 29.9 | Pipe, a cube with the town, turning map, flames | `pipe`, `cube`, `map_roto`, `flames` |
| 40.4 | Crash screen, a globe of wire | `crashed`, `globe` |
| 43.9 | Second drop: a crowd at the harbour | `quay` |
| 47.4 | The same sign, more fireworks | `hack_sign`, `salvo` |

## Technique

| What | Where | How |
|---|---|---|
| Town as tube and ring | `react.py`: `sheet` | Moves every point, 0 to 1. `roll`: flat to pipe. `ring`: pipe to ring. |
| Landing on the beat | `react.py`: `pound` | Puts the arc between two hits. Long gaps give high jumps. |
| Endless zoom | `react.py`: `Deep` | Each level starts as the picture on the screen. Four levels at a time. |
| Voice line | `react.py`: `voice` | Three sine waves: loudness is height, pitch is density. Measured values: `engine/heard/`. |
| Sign | `sign.py`: `OLD`, `Sign` | 8 rows, two lamps for each dot. A letter is complete on its hit. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture greeting_happy_new_year_from_hackfo 57s
python render.py film greeting_happy_new_year_from_hackfo
python render.py picture greeting_happy_new_year_from_hackfo_first_version 57s
python render.py film greeting_happy_new_year_from_hackfo_first_version
python tools/dry.py greeting_happy_new_year_from_hackfo      # finds mistakes, draws nothing
```

## Change

Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| **Text of the sign** | `sign.py`, `hack_sign`: `rows` (text, size, height, colours) | `"hack.fo"` → `"my.crew"`. Look at 57 s |
| Colour of one letter | `sign.py`: `lines[3].tints = {4: ...}` | Row and letter, both from 0. `{2: ...}`: the dot in "my.crew" |
| Size of the sign | `sign.py`: `U = 2.52` (metres between lamps) | `2.0` |
| Height of the jumps | `hackfo.py`: `def stomp(... high=34. ...)` (metres) | `70.` Look at 17.2 s |
| Colour of the computer | `hackfo.py`, in `drop`: `pink = dict(... edge=...)` | `(1.25, .80, .20)`: gold |
| Voice line, keys, light | `hackfo.py`: `PINK` | |
| Crowd | `hackfo.py`: `CROWD=1.` (two places) | `0.` |

Rules for your own text:

- 23 letters: the dot counts, spaces do not. For another number change the hits `H` in `hackfo.py`: `at(85, 0, 2, 4)` is bar 85, sixteenths 0, 2, 4. If the numbers differ, it stops with an `AssertionError`.
- Letters: `H a p y n e w r f o m h c k .` Add others to `OLD` in `sign.py`, 8 rows, `1` is a lamp. An i: `i=".11. .... .11. .11. .11. .11. .11. ....",`
- For a longer line, make its size in `rows` smaller.

## Files

| | |
|---|---|
| `hackfo.py` | The film: scenes, camera, greeting |
| `machine.py` | The computer |
| `react.py` | Jumps, ground ring, voice line, zoom, folded town |
| `sign.py` | Words made of lamps |
| `older/greeting_hackfo_first_version/hackfo_first.py` | The first version |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: hits are typed in. `engine/heard/` has curves only for `computer` and `comedown`.
- The scenes with `sheet` need `"engine": "sheet"` in `film.json`, also in another design.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
