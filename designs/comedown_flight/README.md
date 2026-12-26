# comedown_flight

One flight without a cut, and everything is drawn in light. Down the tunnel under the sea between Streymoy and Eysturoy, round its hall where people of steel dance hand in hand, straight up through the water on the second drop, along the wild west coast, and up until all the Faroe Islands lie below.

![Four stills: the tunnel with a ring of light, the ring of steel people in the hall, the waterfall at Gásadalur, the islands from above](preview.jpg)

## Facts

| | |
|---|---|
| Film | `comedown_flight_v1_undersea_to_space`, 59.9 s (1797 pictures, 1080x1920, 30 a second) |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.5 to 1:55.4, bars 31 to 64.45 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`), for the islands |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `machine`: green lines, with cyan and pink on the drums |

## What happens when

Seconds of the clip. `undersea.py` holds the whole film. The painters are in the other files.

| Seconds | What you see | Drawn by |
|---|---|---|
| 0.0 | In the dark tunnel. Five knocks, and each lights a ring, deeper and deeper | `k_tunnel` in `tunnel.py` |
| 1.8 | First drop: down we go. On every kick we fly through a ring of light. We overtake cars, others come towards us | `k_tunnel`, `cars` in `undersea.py` |
| 3.9 | The lens goes once round the pipe, up the wall and over the roof. From 8.8 to 12.7 the pipe is a corkscrew | `seat` in `undersea.py`, `lay` in `tunnel.py` |
| 16.1 | The pipe opens into a round hall. Round a lit pillar of rock 46 people of steel dance hand in hand | `k_tunnel` |
| 23.8 | From above, then down between the people and the rock, and out under their arms | `round_` in `undersea.py` |
| 28.7 | The lights go out. Cracks in the rock light up on every hit | `shine` in `undersea.py` |
| 30.4 | Second drop: straight up through the water | `k_rush` in `tunnel.py`, `k_break` in `shelf.py` |
| 32.2 | Through the sea gate of Drangarnir, along the teeth of Tindhólmur, one slow screw over the ridge | flight engine, `gate_lines` in `wild.py` |
| 37.6 | Low over the sea. On the kicks the water jumps up beside us | `skip`, `k_sea` |
| 41.2 | The waterfall at Gásadalur, and up over its edge | `k_falls` in `shelf.py` |
| 43.9 | A long deep note: the water stands still in the air | `water` in `undersea.py` |
| 44.8 | It comes down, and all the cliffs pour | `k_pour` in `shelf.py` |
| 50.1 | Up over the mountains | flight engine |
| 53.7 | We climb from 10 to 72 km, until the whole country is in the picture, with northern lights round it. Every kick is a ring over land and sea | `curtains` in `undersea.py` |

## How it is made

**A pipe in a table.** `lay` in `tunnel.py` walks along the tunnel metre by metre. At each metre it turns the direction a little (how much is in the list `_bend`) and stores place, direction, right and up. A ray from the lens asks this table where the wall is, goes that far, and asks again. If you also turn "up" a little at each metre, you have a corkscrew, and the road goes with it.

**The rings wait for you.** A ring that comes exactly with the kick is easy if the way depends only on the time. `far_along(b)` says how many metres we have gone at bar `b`. For every kick a ring is put at `far_along(kick)`. We then fly through it on the kick, whatever the speed. The cars work the same way: each of them has a bar on which we pass it.

**The people are one formula.** There is only one person. `_figure` says how far a point is from their outline: head, arms, dress or trousers. The ring is divided into 46 pieces, and in each piece the same person stands again, sometimes in a skirt, with a cap or with long hair. Their arms go up on the beat, their feet hop, and the whole ring turns. This is how one drawing makes a crowd.

**Contour lines instead of light.** The coast is only lines of the same height, one every 12, 25 or 50 metres. They climb with the beat: the height at which a line is drawn is moved a little all the time (`CONTPH`). The land stands still, but it seems to breathe. Higher up the lines have to be farther apart, or they would run together. The distance doubles again and again while we climb.

**The water that stands still.** The falling water is a texture that is moved by a clock of its own. `water(b)` is that clock. Normally it runs like the song. On the long note it stops and even goes back a little, and on the drop it runs three times as fast for a moment.

**The camera.** The way over the islands is the list `AIR`: bar, place, the point it looks at, angle of view, roll. `Track` draws a curve through it that never overshoots, and `Steady` smooths the result like a heavy camera. Between the two halves there is no cut: in the last moments under the sea the picture is only streaks of light (`k_rush`), and the first pictures above show how the water tears open. Nobody can see where one part ends.

**The music.** Kicks and claps are lists of bars at the top of `undersea.py`. The brightness of the rock follows the bass, the northern lights follow the melody (`ears(s)`). From space the northern lights are a spectrum: low notes in the south, high ones in the north.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending), the version with 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture comedown_flight_v1_undersea_to_space 20s
python render.py film comedown_flight_v1_undersea_to_space
```

## What you can change

Colours are red, green, blue. 1 is full.

| What | Where | Try |
|---|---|---|
| The bright green lines | `undersea.py`, `GREEN, ICE, WHITE, ROCK = ...` | `GREEN` as `(1., .45, .05)`: orange lines along the tunnel and round the hall. The rock itself stays green, its colour is `ROCK` in the same line. Look at 6.2 s |
| The other colours of tunnel and hall | `undersea.py`, `PALS`: wall lines, light, ... | |
| How many people dance | `tunnel.py`, `FOLK, NFOLK = 12.4, 46`: how far from the middle, how many | `24`: fewer, with longer arms. Look at 22.5 s |
| How the tunnel bends | `undersea.py`, `_bend` (sideways) and `_dip` (up and down), a value for each bar of the list above it | Small steps: .012 is already a sharp bend |
| How fast we go down | `undersea.py`, `_v`: metres to a bar | Rings and cars follow by themselves |
| The cars | `undersea.py`, `CARS`: bar, and 1 (we overtake) or -1 (it comes towards us) | |
| The flight over the islands | `undersea.py`, `AIR` | Places are metres on the map: east, height, south |
| How far apart the contour lines are | `undersea.py`, `apart` in `island_look` | Metres |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

## Files

| | |
|---|---|
| `undersea.py` | The film: way of the lens, rings, cars, light, water, northern lights, everything in order |
| `tunnel.py` | The painter for tunnel and hall: rock, road, people of steel |
| `shelf.py` | The coast at Gásadalur: finer land, waterfall, sea, mirror, breaking through the surface |
| `wild.py` | Drangarnir, Tindhólmur and tools for them. Also holds scenes of earlier tries that this film does not use |
| `film.json` | Name, song, bars, look and settings |
| `preview.jpg` | The picture above |

## Known limits

- The tunnel is not a survey of the real one. Bends, corkscrew and speed are made for the music.
- The coast at Gásadalur stands a little higher and steeper than on the map, or the waterfall would be too small.
- The bars of kicks and claps are typed in for this song.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
- If you publish a picture of the islands, name the sources of the map, see the end of the main README.
