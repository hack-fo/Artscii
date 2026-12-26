# jolabass_short2_nfo_purple

Rave promo: violet and pink letters like the head of an NFO file, Tórshavn in blocks and northern lights behind them.

![Four stills: FOR in pink letters, JÓLABASS with the date over the town, one name big, all names together](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short2_nfo_purple_v2_23s` | 23.2 s, 695 pictures | 1:25.4 to 1:48.5, bars 62.25 to 79.15 | Two bars for each act |
| `jolabass_short2_nfo_purple_v2_loop` | 21.9 s, 658 pictures | 1:25.0 to 1:47.0, bars 62 to 78 | A loop without a seam |
| `jolabass_short2_nfo_purple_v1` | 14.7 s, 442 pictures | 1:25.4 to 1:40.1, bars 62.25 to 73 | First cut, one bar for each act |

| | |
|---|---|
| Song | Bare Up - And You Thought |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | Night violet, violet, lilac, pink, white |
| Letters | No characters: blocks of 8 x 8 pixels, 4 x 4 in the list of names |

## Scenes

23 s and loop: `purple.py`. First cut: `purple_v1.py`. `picture(b)` draws bar `b`.

| 23 s | Loop | First cut | Scene | Function |
|---|---|---|---|---|
| 0.0 | 0.0 | 0.0 | **GET**: letters from the front | `slam` |
| 0.7 | 1.0 | 0.7 | **READY**: letters from both sides | `picture`, `if before:` |
| 1.4 | 1.7 | 1.4 | **FOR**: falls in and wobbles | `picture`, `if before:` |
| 2.4 | 2.7 | 2.4 | Drop: **JÓLABASS**, ring of light over the town | `picture` |
| 2.7 | 3.1 | 2.7 | **26 DECEMBER** | `dates` in `picture` |
| 3.1 | 3.4 | 3.1 | Small lines; first cut: on a dark band | `small`; first cut: `picture` |
| 4.9 | 5.2 | 4.9 | Title and date move up | `u` in `picture` |
| 5.1 / 7.9 / 10.6 / 13.4 / 16.1 | 5.5 / 8.2 / 11.0 / 13.7 / 16.5 | 5.1 / 6.5 / 7.9 / 9.3 / 10.6 | One act each, then it tears | `SHOW`, `put`, `crumbs`, `torn` |
| 18.9 | 19.2 | 12.0 | All names | `ALL` |
| 23.2 | 21.9 | 14.7 | End; the loop melts into its beginning | `seam` |

## Technique

| What | Where | How |
|---|---|---|
| Two tables | `_press` | For each block `R`: colour row, `V`: brightness 0 to 4. Dotted steps (`DOTS`). |
| Letters | `put`, `engine/xmas/jola.py` | Marker strokes, no font file; averaged into blocks. |
| Loading | `load` in `_letters` | Blocks appear from the top left in 0.2 bars; the newest are white. |
| Drums | `KICKS`, `SNARES`, `dying` | 1 on a hit, then it falls. Drives windows, letter height, northern lights. |
| Loop | `eye`, `seam`, `"sound": "ring"` | The camera flies back. The last bar blends light and sky with 16 bars earlier. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/bareup.flac` (or another ending): 5:09.50, first drop at 1:27.77. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short2_nfo_purple_v2_23s 11.5s
python render.py picture jolabass_short2_nfo_purple_v2_loop 11.5s
python render.py picture jolabass_short2_nfo_purple_v1 8.6s
python render.py film jolabass_short2_nfo_purple_v2_23s
python render.py film jolabass_short2_nfo_purple_v2_loop
python render.py film jolabass_short2_nfo_purple_v1
```

## Change

In `purple.py`; first cut: the same places in `purple_v1.py`. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `SHOW`: text, height, base line, wings | `("DAGMAR", 430, 1178, 1)` → `("THIRD DJ", 430, 1178, 1)` |
| Name, in the list | `ALL`: text, colour row (2 violet, 4 pink) | `("DAGMAR", 2)` → `("THIRD DJ", 2)` |
| GET, READY, FOR | `picture`, list below `if before:` | Text, bars, height |
| JÓLABASS, date | `put(R, V, "JÓLABASS", ...)`, `dates` in `picture` | Text |
| Small lines | `small`; first cut: `write` in `picture` | Any text |
| Signature | `sign` | Any text |
| Fill of a name | Last word of its row in `SHOW` | `chrome` (sky, horizon, ground), `bands` (contour lines), `slant` (slanting light), `fade` (light to dark), `split` (light rim, dark core) |
| Wings | Fourth value in `SHOW` | `0` both sides, `1` from the left, `2` from the right, `None` |
| Colours | `RAMPS`: 7 rows, dark to light | Row 4 (from 0) in green: `(4, 60, 50), (0, 140, 110), (20, 220, 160), (130, 255, 210), (240, 255, 250)`. Look at 11.5 s |
| Loose blocks | `crumbs(..., n=60, ...)` in `picture` | `n=0`: none |
| Northern lights | `power` in `picture` | |
| Camera | `eye` | Bar, place, target, lens, height of the target in the picture |

- Change a name in `SHOW` **and** `ALL`. Wide words get narrower by themselves.
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. Small letters become capitals, other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.
- `DJS`, `LINES`, `window`, `names` and `gone` are not used.
- [jolabass_short1_arcade_red](../jolabass_short1_arcade_red/README.md) borrows from `purple_v1.py`: `_town`, `_sky`, `_down`, `_press`, `DOTS`, `mono`, `write`, `dying`, `sm`. Changes there change that film too; colours and names do not.

## Files

| | |
|---|---|
| `purple.py` | 23 s film; loop with `LOOP=1` (set by `film.json`) |
| `purple_v1.py` | First cut |
| `film.json` | Names, song, number of pictures, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only.
- The length is written twice: `B0`, `B1` in the Python file, `"pictures"` in `film.json` (41.14 a bar).
- The loop only closes with 16 bars (`ROUND`).
- The first cut is signed "generated by hack.fo", the others "artscii by hack.fo".
- `python tools/dry.py` does not check these films: no list of scenes.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
