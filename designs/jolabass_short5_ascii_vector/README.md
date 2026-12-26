# jolabass_short5_ascii_vector

Rave promo: a sign turns over Tórshavn, each side has a new word. Words are solid plates, printed in characters like the town.

![Four stills: GET, JÓLABASS with the date over the harbour, one name big, all names together](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short5_ascii_vector_v1` | 18.3 s, 548 pictures | 0:55.1 to 1:13.3, bars 30.75 to 40.95 | A sign that turns |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | Ice blue, lavender, pink; dark violet town |
| Letters | 180 x 192 characters of 6 x 10 pixels; big words 120 x 128 of 9 x 15 |

## Scenes

All in `vector.py`; `picture(b)` draws bar `b`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Only the dark town | `town`, `_town` |
| 0.4 / 0.9 / 1.3 | **GET**, **READY**, **FOR**, half a turn between them | `SIGNS`, `TURN` |
| 2.2 | Drop: **JÓLABASS** slams forward, ring of light over the town | `NEAR`, `ring` in `picture` |
| 2.7 | **26 DECEMBER** | `picture` |
| 3.1 | Small lines are typed | `lines` |
| 5.6 | Title and date again, small, at the top | `picture` |
| 5.8 / 7.6 / 9.4 / 11.2 / 13.0 | One act each | `body` |
| 14.8 | All names on the back of the last sign; then each row sways | `rows` |
| 16.6 | Last hit | `picture` |
| 18.3 | End | |

## Technique

| What | Where | How |
|---|---|---|
| Word as a plate | `body`, `vec.field` | Map of the distance to the edge of the letter, plus thickness and chamfer. |
| Rays | `vec.cast` | One ray for each pixel; the map gives the step length. No triangles. |
| Polished front | `vec.cast` | It mirrors an invented room: a horizon and upright strips of light. |
| Characters | `vec.press` | Inside by brightness (` .:-=+*oxXO#%8&@`), at edges by shape. A darker tone between the strokes. |
| Turning | `TURN`, `track` | Word n at n x 180 degrees. Fast turn, 14 degrees too far, swing back. |
| Depth | `NEAR` | Forward on the drop. From the acts on: back while it stands on edge. |
| Drums | `KICKS`, `CLAPS`, `FILL` | Both light the windows, claps also the letters. `FILL`: five claps, one act each. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short5_ascii_vector_v1 10.2s 16.5s
python render.py film jolabass_short5_ascii_vector_v1
```

## Change

All in `vector.py`. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `body`, `who == 0` to `who == 4`; `pair` sets two lines and an x | `line_("DAGMAR", 520, ...)` → `line_("THIRD DJ", 520, ...)` |
| Name, in the list | `rows`: text, height, base line (no effect, `below` stacks the rows), greatest width | `line_("DAGMAR", 122, 1000, 560, ...)` → `line_("THIRD DJ", 122, 1000, 640, ...)` |
| GET, READY, FOR | `body` | Text |
| JÓLABASS, date | `body`: JÓLABASS in `"DROP"`, `"DATE"`, `"head"`; date in `"DATE"`, `"day"` | Text |
| Small lines, signature | `lines`, `SIGNATURE` | Any text |
| Colour of an act | `HUE`: `ICE`, `LAV`, `PINK` for act 0 to 4 | `2: PINK`. Look at 9.5 s |
| All colours | `INK` (characters), `BODY` (between them), `FAR` (town) | 5 steps, dark to light |
| Thickness | `MADE`: thickness, chamfer in pixels; without an entry `(85., 16.)` | Add `2: (200., 16.)`: more than twice as thick |
| Swing | `_o + 14`, `_o - 14` in `_k` | `_o + 30`, `_o - 30` |
| Size of big characters | `BOLD = vec.Print(9, 15, 15, 1)`: width, height, type size | Width divides 1080, height 1920 |
| Camera | `eye` | Bar, place, target, lens, height of the target in the picture |

- Change a name in `body` **and** `rows`. If letters stick together: bigger `gap`, smaller `weight`.
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. Small letters become capitals, other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.

## Files

| | |
|---|---|
| `vector.py` | Town, words, times, colours |
| `vec.py` | Distance map, rays, printing in characters |
| `film.json` | Name, song, number of pictures, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only.
- The length is written twice: `B0`, `B1` in `vector.py`, `"pictures"` in `film.json` (53.73 a bar).
- Another number of acts changes `SIGNS`, `body`, `HUE`, `rows`, `_k`, `FILL` and the numbers for five acts in `picture`.
- `python tools/dry.py` does not check this film: no list of scenes.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
