# jolabass_short2_nfo_purple

A short promo in violet and pink. The letters look like the head of an NFO file, the small text files that came with cracked games in the nineties. Behind them lies Tórshavn in blocks, under northern lights.

![Four stills: FOR in pink letters, JÓLABASS with the date over the town, one name big, all names together](preview.jpg)

## Facts

| | |
|---|---|
| Films | `jolabass_short2_nfo_purple_v2_23s`, 23.2 s (695 pictures): two bars for each act<br>`jolabass_short2_nfo_purple_v2_loop`, 21.9 s (658 pictures): the same as a loop without a seam<br>`jolabass_short2_nfo_purple_v1`, 14.7 s (442 pictures): the first cut, one bar for each act |
| Picture | 1080x1920, 30 a second |
| Song | Bare Up - And You Thought. 23 s: from 1:25.4 to 1:48.5, bars 62.25 to 79.15. Loop: from 1:25.0 to 1:47.0, bars 62 to 78. First cut: from 1:25.4 to 1:40.1, bars 62.25 to 73 |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | blocks of 8 x 8 pixels, 4 x 4 for the list of all names |
| Colours | night violet, violet, lilac, pink, white. Seven rows of five colours |

## What happens when

Seconds of the clip. `purple.py` draws the 23 s film and the loop, `purple_v1.py` the first cut. The function `picture(b)` draws the picture at bar `b`.

| 23 s | Loop | First cut | What you see | Where |
|---|---|---|---|---|
| 0.0 | 0.0 | 0.0 | **GET**: letters from the front | `slam` |
| 0.7 | 1.0 | 0.7 | **READY**: letters from both sides | in `picture`, below `if before:` |
| 1.4 | 1.7 | 1.4 | **FOR**: falls in and wobbles | the same |
| 2.4 | 2.7 | 2.4 | The drop: **JÓLABASS**, a ring of light runs through the town | `picture` |
| 2.7 | 3.1 | 2.7 | **26 DECEMBER** | `dates` in `picture` |
| 3.1 | 3.4 | 3.1 | The small lines. First cut: a dark band across the picture | `small`; in the first cut at the end of `picture` |
| 4.9 | 5.2 | 4.9 | Title and date move up and get smaller | `u` in `picture` |
| 5.1 / 7.9 / 10.6 / 13.4 / 16.1 | 5.5 / 8.2 / 11.0 / 13.7 / 16.5 | 5.1 / 6.5 / 7.9 / 9.3 / 10.6 | One act each. The page fills row by row; at the end it tears | `SHOW`, `put`, `crumbs`, `torn` |
| 18.9 | 19.2 | 12.0 | All names together | `ALL` |
| 23.2 | 21.9 | 14.7 | End. In the loop the last bar melts into the beginning | `seam` |

## How it is made

**Every picture is two tables.** `R` says for each block which row of colours it belongs to (town, red houses, letters, side of the letters, outline, rim). `V` says how bright it is, from 0 to 4. `_press` turns both into pixels. Between two colours nothing is mixed; it is dotted with the patterns `░ ▒ ▓` of old text screens (`DOTS`). That is the whole secret of the look: few colours, big blocks, and everything goes through the same press.

**The letters** come from an alphabet of marker strokes in `engine/xmas/jola.py`, no font file. `put` turns a word into masks (inside, outline, side, rim, distance from the edge) and averages them into blocks.

**Five ways to fill a letter** (`STYLE`). All are one short formula for the brightness `v`:

| Style | Looks like | Formula in words |
|---|---|---|
| `chrome` | sky, horizon, ground | brighter down to the middle, jump to dark, brighter again |
| `bands` | contour lines | cosine of the distance from the edge |
| `slant` | slanting light | sine of x + y, moving with time |
| `fade` | white to violet | bright above, dark below |
| `split` | light rim, dark core | bright at the edge, falls inwards |

**Wings.** `wings` adds long bent blades: under the word, out of the first or the last letter. They turn a word into a logo.

**Loading like an old modem.** `load` counts blocks from the top left. What is above the count is drawn, the newest blocks are white. So a name builds up in 0.2 bars.

**In time with the drums.** `KICKS` and `SNARES` are the bars of the hits. `dying(b, hits, fall)` is 1 on a hit and falls off after it. It makes the windows brighter, stretches the letters and drives the northern lights.

**The camera** goes over the water towards the old houses, slowly, one line (`eye`).

**The loop.** 16 bars that have to end as they begin. The camera flies back out over the water while all names are on the page. In the last bar the lights, the waves and the sky are drawn twice, once with the time of now and once with the time 16 bars earlier, and one melts into the other. The sound: `"sound": "ring"` in `film.json` lets the last beat of the piece melt into the beat before the first one.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/bareup.flac` (or another ending). Length 5:09.50:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/bareup.flac
  ```

  This should say about `309.497`. The first drop is at 1:27.77. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

One picture each:

```bash
python render.py picture jolabass_short2_nfo_purple_v2_23s 11.5s
python render.py picture jolabass_short2_nfo_purple_v2_loop 11.5s
python render.py picture jolabass_short2_nfo_purple_v1 8.6s
```

The films:

```bash
python render.py film jolabass_short2_nfo_purple_v2_23s
python render.py film jolabass_short2_nfo_purple_v2_loop
python render.py film jolabass_short2_nfo_purple_v1
```

## Your own words, names and date

In `purple.py` (23 s and loop). The first cut has the same places in `purple_v1.py`.

| What | Where |
|---|---|
| Names, one at a time | `SHOW`: one row for each act: text, height, base line, kind of wings (0, 1, 2 or `None`), then the style |
| Names, all together | `ALL`: name and row of colours (2 violet, 4 pink) |
| GET, READY, FOR | in `picture`, the list below `if before:` |
| JÓLABASS | in `picture`: `put(R, V, "JÓLABASS", ...)` |
| Date | in `picture`: `dates = [("26 DECEMBER", ...)]` |
| Town, location, host | `small`. First cut: the lines with `write(...)` at the end of `picture` |
| Signature | `sign` |

- **A name has to be changed in `SHOW` and in `ALL`.** Example: `("DAGMAR", 430, 1178, 1)` → `("THIRD DJ", 430, 1178, 1)` and `("DAGMAR", 2)` → `("THIRD DJ", 2)`.
- Words that are too wide get narrower by themselves.
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. Small letters become capitals. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`. The small lines use a normal font and can do everything.
- **Not used:** `DJS`, `LINES`, `window` and `names` are left over from an earlier try. Changing names there does nothing.

## What you can change

| What | Where | Try |
|---|---|---|
| All colours | `RAMPS`: seven rows of five colours from dark to light, red green blue, 0 to 255 | row 4 (pink) in green: `(4, 60, 50), (0, 140, 110), (20, 220, 160), (130, 255, 210), (240, 255, 250)`. Look at 11.5 s |
| How a name is filled | last word of its row in `SHOW` | `"split"` → `"bands"` |
| Wings | fourth value in `SHOW` | `0` two blades, `1` from the left, `2` from the right, `None` none |
| Loose blocks round a name | `crumbs(..., n=60, ...)` in `picture` | `n=0` |
| Strength of the northern lights | `power` in `picture` | |
| Camera | `eye`, the list `K`: bar, where, looks at, width of the lens, height of the horizon | |

`purple_v1.py` is also used by [jolabass_short1_arcade_red](../jolabass_short1_arcade_red/README.md). If you change `_town`, `_sky` or `_press` there, both films change. The colours and names do not touch the other film.

## Files

| | |
|---|---|
| `purple.py` | The 23 s film; with `LOOP=1` in the environment the loop (`film.json` sets it) |
| `purple_v1.py` | The first cut, and the tools that the arcade film borrows |
| `film.json` | The three films: song, number of pictures, fade |
| `preview.jpg` | The picture above |

## Known limits

- The film length is written in two places: `B0`, `B1` in the Python file and `"pictures"` in `film.json`. A bar has 41.14 pictures.
- The loop only closes if it has 16 bars (`ROUND`).
- The first cut signs with "generated by hack.fo", the others with "artscii by hack.fo".
- `python tools/dry.py` does not work for these films. They paint their pictures themselves, there is no list of scenes to check.
- The films flash. See [Flashing light](../../README.md#flashing-light).
