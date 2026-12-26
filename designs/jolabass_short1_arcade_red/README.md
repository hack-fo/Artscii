# jolabass_short1_arcade_red

A short promo in red. Rough street letters in square blocks, behind them Tórshavn in the same blocks, round everything the running bulbs of an arcade machine. One act a bar.

![Four stills: GET in orange letters, JÓLABASS with date and town, one name big, all names together](preview.jpg)

## Facts

| | |
|---|---|
| Film | `jolabass_short1_arcade_red_v1`, 17.5 s (526 pictures, 1080x1920, 30 a second) |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:49.3 to 2:06.8, bars 62.4 to 72.4 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | blocks: 8 x 8 pixels for the town, 6 x 6 for the big words, 4 x 4 for the small ones |
| Colours | black, blood red, orange, pale yellow. Seven rows of five colours |

## What happens when

Seconds of the clip. Everything is in `arcade_red.py`; the function `picture(b)` draws the picture at bar `b`.

| Seconds | What you see | Where |
|---|---|---|
| 0.2 | **GET**: the letters come from the front, one after the other | `WORDS`, `slam` |
| 1.1 | **READY**: from above and below by turns | `dropped` |
| 1.9 | **FOR**: in one piece from the left | `aside` |
| 2.8 | The drop: **JÓLABASS**, every window of the town lights up | `picture` |
| 3.0, 3.2 | **26 DECEMBER**, **TÓRSHAVN** | `picture` |
| 3.5, 3.8 | Two small lines, written from the left | `facts` |
| 4.4 | Title, date and place move up and get smaller | `at(...)` in `picture` |
| 4.6 / 6.3 / 8.1 / 9.8 / 11.6 | One act each. Twice a bar a light runs through the letters. At the end the name bursts into blocks | `SHOW`, `put`, `burst` |
| 5.4 | The signature in the corner | `N.write` |
| 13.3 | All names together, they shoot in from both sides | `ALL` |
| 15.1 / 15.5 / 15.9 / 16.4 | Four stabs: all bulbs light up, title and names flash | `STABS`, `bulbs` |
| 17.5 | End | |

## How it is made

**Every picture is two tables.** `R` says for each block which row of colours it belongs to (town, red houses, letter, side of the letter, outline, rim). `V` says how bright it is, from 0 to 4. Everything draws into these two tables only. At the end `_press` turns them into pixels. So the whole film can only have 7 x 5 colours, and it looks like one piece. Change the table of colours, and the whole film changes.

**Steps between two colours** are not mixed. They are dotted, with the patterns `░ ▒ ▓` of old text screens (`DOTS`).

**The town** is the real one: a picture from the flight engine, taken apart into blocks. In each block, the near windows count more than the average, so they stay bright points. Then only the brightness is kept.

**The letters are written, not printed.** There is no font file. `engine/xmas/jola.py` holds an alphabet of strokes for a broad, slanted marker. `piece` makes a street piece of it: letters lean on one another, every second one sits a bit higher, an arrow runs along under the word, paint drips down. Then the whole thing is stretched into a box. That is why a word of any length fills its place.

**Rough on purpose.** `_letters` takes chips out of the edge, draws dry streaks along the slant and throws crumbs of paint round the rim. All of it comes from a random number that depends only on the place, so it stands still and does not flicker.

**Bulbs that run** do not move. Every bulb asks: is my number minus the step dividable by 3? The step grows four times a bar, after the drop eight times.

**In time with the song.** The clock is the bar. A word starts a little before its beat (`b0 - .035`), so that it stands on the beat. The windows of the town get brighter with every beat.

**The camera** flies one quiet line over the water towards the red houses (`KEYS`). All the speed is in the letters.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The folder `designs/jolabass_short2_nfo_purple`: this design borrows its blocks and colours (`purple_v1.py`). `film.json` names it in `borrows`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97, not the original song:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture jolabass_short1_arcade_red_v1 9s 15s
python render.py film jolabass_short1_arcade_red_v1
```

## Your own words, names and date

All in `arcade_red.py`.

| What | Where |
|---|---|
| Names, one at a time | `SHOW`: one row for each act. A pair has two lines and an x |
| Names, all together | `ALL`: name, row of colours, width, upper edge, height |
| GET, READY, FOR | `WORDS`, with the bar of each |
| JÓLABASS, date, town | in `picture`, below `if b >= DROP:` (JÓLABASS stands there twice: big, then small) |
| The two small lines | `facts` |
| Signature | the line `N.write(out, "artscii by hack.fo", ...)` in `picture` |

- **A name has to be changed in `SHOW` and in `ALL`.** Example: `("DAGMAR", (P_, 630, Q_, 1540), ...)` → `("THIRD DJ", ...)` and `("DAGMAR", 4, 540, 956, ...)` → `("THIRD DJ", 4, 640, 956, ...)`.
- A word is stretched to its box. In `ALL` the third number is the width in pixels: 65 to 90 for each letter, at most 970 altogether.
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. Small letters become capitals. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`. The two small lines use a normal font and can do everything.
- Another number of acts: `TURN` holds the bar on which each act starts, `END` the bar on which all come together.

## What you can change

| What | Where | Try |
|---|---|---|
| All colours | `N.RAMPS`: seven rows of five colours from dark to light, red green blue, 0 to 255 | row 4 in blue: `(0, 60, 176), (0, 110, 238), (20, 170, 255), (110, 220, 255), (225, 250, 255)`. Look at 9 s |
| Size of the blocks in the big words | `BIG = 6` | `12`: very coarse |
| How rough the letters are | `rough=`, `drip=`, `wild=` for each word in `SHOW` | `rough=0., drip=0.`: clean |
| Speed of the bulbs | `bulbs`: `8 if full else 4` steps a bar | |
| Number of bulbs | `nx, ny = 18, 33` in `bulbs` | |
| Camera | `KEYS`: bar, where, looks at, width of the lens | |

## Files

| | |
|---|---|
| `arcade_red.py` | The whole film |
| `film.json` | Name, song, number of pictures, fade, sound quality |
| `preview.jpg` | The picture above |

Outside this folder: `designs/jolabass_short2_nfo_purple/purple_v1.py` (town in blocks, dots), `engine/xmas/jola.py` (the alphabet).

## Known limits

- The film length is written in two places: `B0`, `B1` in `arcade_red.py` and `"pictures"` in `film.json`. A bar has 52.55 pictures.
- `python tools/dry.py` does not work for this film. It paints its pictures itself, there is no list of scenes to check.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
