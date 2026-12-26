# comedown_flight

One flight without a cut, drawn in lines of light: down a tunnel under the sea, up through the water, along the west coast, and up over the Faroe Islands.

![Four stills: the tunnel with a ring of light, the ring of steel people in the hall, the waterfall at Gásadalur, the islands from above](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `comedown_flight_v1_undersea_to_space` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Tunnel, sea, coast, islands |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `machine`: green lines, cyan and pink on the drums |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

Functions without a file are in `undersea.py`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Dark tunnel. Each of five knocks lights a ring | `rings`, `k_tunnel` in `tunnel.py` |
| 1.8 | First drop: a ring of light on every kick, cars | `rings`, `cars` |
| 3.9 | Once round the pipe. 8.8 to 12.7: the pipe is a corkscrew | `seat`, `lay` in `tunnel.py` |
| 16.1 | A round hall: 46 people of steel dance round a rock | `round_`, `dance` |
| 23.8 | From above, down to the rock, out under their arms | `round_` |
| 28.7 | The lights go out. Hits light cracks in the rock | `shine` |
| 30.4 | Second drop: straight up through the water | `k_rush` in `tunnel.py`, `k_break` in `shelf.py` |
| 32.2 | Sea gate of Drangarnir, Tindhólmur, a screw over the ridge | `gate`, `SCREW`, `wild.py` |
| 37.6 | Low over the sea, water jumps up on the kicks | `skip`, `k_sea` in `shelf.py` |
| 41.2 | The waterfall at Gásadalur, up over its edge | `k_falls` in `shelf.py` |
| 43.9 | Long deep note: the water stands still in the air | `water` |
| 44.8 | It comes down, all cliffs pour | `k_pour` in `shelf.py` |
| 50.1 | Up over the mountains | `AIR` |
| 53.7 | From 10 to 72 km: the whole country, northern lights round it | `AIR`, `curtains` |

## Technique

| What | Where | How |
|---|---|---|
| Tunnel | `tunnel.py`: `lay` | Place and directions for every metre. "Up" turned a little at each metre: corkscrew. |
| Rings and cars on time | `far_along(b)` | Metres gone at bar `b`. A ring stands at `far_along(kick)`, a car passes on its bar. |
| People | `tunnel.py`: `_figure` | One outline as a formula, 46 times, with skirt, cap or long hair. |
| Contour lines | `island_look` | Every 12, 25 or 50 m, more from high up. They climb with the beat (`CONTPH`). |
| Standing water | `water(b)` | A clock for the water: stops on the long note, then runs faster than before. |
| Camera | `AIR`, `Track`, `Steady` | Curves without overshoot, then smoothed. |
| Northern lights | `curtains` | From space a spectrum: low notes in the south, high ones in the north. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture comedown_flight_v1_undersea_to_space 20s
python render.py film comedown_flight_v1_undersea_to_space
```

## Change

In `undersea.py`, if no other file is named. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Green lines | `GREEN, ICE, WHITE, ROCK = ...` | `GREEN` `(1., .45, .05)`: orange lines; the rock stays green (`ROCK`). Look at 6.2 s |
| Other colours of tunnel and hall | `PALS` | Nine colours |
| Dancers | `tunnel.py`: `FOLK, NFOLK = 12.4, 46` | Radius, number. `24`: fewer, longer arms. Look at 22.5 s |
| Bends of the tunnel | `_bend` (sideways), `_dip` (up, down) | One value for each bar in the list above it. Sharpest now: .013 |
| Speed in the tunnel | `_v` | Metres to a bar. Rings and cars follow |
| Cars | `CARS` | Bar, 1 (we overtake) or -1 (it comes towards us) |
| Flight over the islands | `AIR` | Bar, place (metres east, up, south), target, angle of view, roll, horizon |
| Contour lines | `apart` in `island_look` | Metres |

## Files

| | |
|---|---|
| `undersea.py` | The film: camera, rings, cars, light, water |
| `tunnel.py` | Draws tunnel, hall, people |
| `shelf.py` | Coast at Gásadalur: land, waterfall, sea, mirror, surface |
| `wild.py` | Drangarnir, Tindhólmur, contour lines on the gate |
| `film.json` | Name, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- The tunnel is invented; it is not a survey of the real one between Streymoy and Eysturoy.
- The coast at Gásadalur is higher and steeper than on the map.
- Timed to this song only: kicks and claps are typed in.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
