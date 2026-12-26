# jolabass_short5_ascii_vector

One sign that turns in the wind over Tórshavn, and on every bar the other side has a new word. The words are solid plates with polished fronts, and everything, words and town, is printed in characters.

![Four stills: GET, JÓLABASS with the date over the harbour, one name big, all names together](preview.jpg)

## Facts

| | |
|---|---|
| Film | `jolabass_short5_ascii_vector_v1`, 18.3 s (548 pictures, 1080x1920, 30 a second) |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.1 to 1:13.3, bars 30.75 to 40.95 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | letters in two sizes: 180 x 192 characters of 6 x 10 pixels (town, title, list) and 120 x 128 of 9 x 15 (big words) |
| Colours | ice blue, lavender, pink; the town in dark violet |

## What happens when

Seconds of the clip. Everything is in `vector.py`; the function `picture(b)` draws the picture at bar `b`.

| Seconds | What you see | Where |
|---|---|---|
| 0.0 | Only the town in the dark | `town`, `_town` |
| 0.4 / 0.9 / 1.3 | **GET**, **READY**, **FOR**. Half a turn of the sign from one to the next | `SIGNS`, `TURN` |
| 2.2 | The drop: **JÓLABASS** slams towards you, a ring of light runs over the town | `NEAR`, `ring` in `picture` |
| 2.7 | **26 DECEMBER** | `picture` |
| 3.1 | The small lines are typed | `lines` |
| 5.6 | Title and date come again, small, at the top | `picture` |
| 5.8 / 7.6 / 9.4 / 11.2 / 13.0 | One act each | `body` |
| 14.8 | All names together, on the back of the last sign. Then every row sways for itself | `rows` |
| 16.6 | The last hit | |
| 18.3 | End | |

## How it is made

**A word becomes a body.** The letters come from the marker alphabet in `engine/xmas/jola.py`. `vec.field` makes a map of distances from them: how far is it from this pixel to the edge of the letter, negative inside. With this map a flat word can be treated as a solid plate. A point is inside the plate if the distance is negative and the depth is smaller than the thickness. The chamfer is one more term: near the front, the plate gets a little smaller.

**Rays.** `vec.cast` sends one ray for each pixel through the plate. The map of distances says how far the ray can go without missing anything. It finds the front, the chamfer or the wall. There are no triangles anywhere.

**Polished metal without a room.** For the front, the reflected direction is worked out and looked up in an invented room: bright above a horizon, dark below, a few upright strips of light. When the sign turns by a few degrees, these strips run through the letters. This tiny movement sells the metal, and it is why the sign never stands quite still.

**Printing.** `vec.press` cuts the finished light into cells. Inside a surface it takes the character with the right amount of ink (` .:-=+*oxXO#%8&@`). At an edge it takes the character whose shape comes closest to the piece of the edge, so a slanted edge gets `/` or `7`. Between the strokes of a character the cell is not black but a darker tone of the same colour.

**The next word is on the back.** `TURN` is the angle of the sign, a list of (bar, degrees). Word number n faces us at n x 180 degrees. Just before a beat the sign turns fast; on the beat it stands almost straight, overshoots by about 14 degrees and swings back. `track` joins the points smoothly without going past them.

**Always a little depth.** While the sign stands on its edge it moves back, so that its near side does not hit the camera (`NEAR`).

**In time with the drums.** `KICKS` makes the windows brighter, `CLAPS` the fronts of the letters. In the list at the end each of five claps lights up one act (`FILL`).

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending). Length 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture jolabass_short5_ascii_vector_v1 10.2s 16.5s
python render.py film jolabass_short5_ascii_vector_v1
```

## Your own words, names and date

All in `vector.py`.

| What | Where |
|---|---|
| GET, READY, FOR, JÓLABASS, date | the function `body`. JÓLABASS stands there three times: `"DROP"`, `"DATE"`, `"head"`. The date twice: `"DATE"`, `"day"` |
| Names, one at a time | `body`, the lines `who == 0` to `who == 4`. `pair` puts two lines and an x together |
| Names, all together | the function `rows`: name, height, base line, greatest width |
| The small lines | `lines` |
| Signature | `SIGNATURE` |

- **A name has to be changed in `body` and in `rows`.** Example: `line_("DAGMAR", 520, ...)` → `line_("THIRD DJ", 520, ...)` and `line_("DAGMAR", 122, 1000, 560, ...)` → `line_("THIRD DJ", 122, 1000, 640, ...)`.
- If the letters of a long name stick together, make `gap` bigger and `weight` smaller (thinner strokes).
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. Small letters become capitals. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`. The small lines use a normal font and can do everything.

## What you can change

| What | Where | Try |
|---|---|---|
| Colour of each act | `HUE`: `ICE`, `LAV` or `PINK` for act 0 to 4 | `2: PINK` (that is Dagmar). Look at 9.5 s |
| The colours themselves | `INK` (characters) and `BODY` (between them): for each colour front, chamfer and wall in five steps from dark to light. `FAR`: the town | |
| How thick a plate is | `MADE`: thickness and chamfer in pixels, for each act. Without an entry: `(85., 16.)` | add `2: (200., 16.)`: more than twice as thick |
| How far the sign swings | the numbers in `_k`: `_o + 14`, `_o - 14` | `_o + 30`, `_o - 30` |
| Size of the characters | `BOLD = vec.Print(9, 15, 15, 1)`, width, height, size of the type | the width has to divide 1080, the height 1920 |
| Camera | `eye`: bar, where, looks at, width of the lens, height of the horizon | |

## Files

| | |
|---|---|
| `vector.py` | The film: town, words, times, colours |
| `vec.py` | The tools: map of distances, rays through a plate, printing in characters |
| `film.json` | Name, song, number of pictures, fade |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/jola.py` (the alphabet).

## Known limits

- The film length is written in two places: `B0`, `B1` in `vector.py` and `"pictures"` in `film.json`. A bar has 53.73 pictures.
- Another number of acts means changes in three places: `SIGNS`, the loop that fills `_k`, and `rows`.
- `python tools/dry.py` does not work for this film. It paints its pictures itself, there is no list of scenes to check.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
