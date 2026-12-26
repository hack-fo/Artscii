# jolabass_computer

A promo for a rave in Tórshavn. The words "Get", "Ready", "For" and "JÓLABASS" fall out of the sky on the last bars before the drop, stand over the harbour, and the wind blows them away again. Between the words runs the film [computer_trip](../computer_trip/README.md).

![Four stills: Get in green in front of the lighthouse, JÓLABASS in pink in front of the old town, houses in rings round a mirror ball, the town with the list of names](preview.jpg)

*The last still is from the version with the line-up.*

## Facts

| | |
|---|---|
| Films | `jolabass_computer`, 59.8 s (1794 pictures): only the words<br>`jolabass_computer_lineup`, 59.8 s (1794 pictures): with date, place and names at the end<br>`jolabass_computer_loop_for_post`, 31.5 s (946 pictures): a loop without a seam |
| Older versions | `jolabass_computer_first_version`, `jolabass_computer_lineup_first_version`, 59.8 s each: simpler words over `computer_trip` as it is |
| Picture | 1080x1920, 30 a second |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:36.3 to 2:36.1, bars 54.95 to 89.1. The loop: from 1:46.9 to 2:18.4, bars 61 to 79 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels; the small lines in smooth type |
| Colours | `machine`: green lines before the drop, then cyan, pink, violet and gold |

## What happens when

Seconds of the clip. Functions named `T....` are scenes of `computer_trip.py`. The others are in `jolabass_computer.py`. When a word comes and goes is written in `make` in `engine/xmas/say.py`.

### jolabass_computer and jolabass_computer_lineup

| Seconds | Picture | Words | Function |
|---|---|---|---|
| 0.0 | A ball of wire draws itself on the ticks | | `T.s_ticks` |
| 1.8 | It hits the shore, the town is there in green lines | | `T.s_struck` |
| 5.1 | The streets close into a ball | | `s_world` (`engine/xmas/wire.py`) |
| 8.9 | The lighthouse on Skansin | **Get** at 10.6: its signs rain down | `lighthouse` |
| 12.2 | The cathedral | **Ready** at 12.4: bursts out of a point | `cathedral` |
| 13.9 | The old houses on Tinganes from the water | **For** at 14.1: blown in, then the signs hang in the air | `tinganes` |
| 15.2 | The ball breathes | | `T.s_breath` |
| 15.9 | First drop: Tinganes in all colours | **JÓLABASS**, made of the signs that hung in the air. Blown away from 18.9 | `drop` |
| 19.4 | Through gates of light | | `T.s_race` |
| 22.9 | Houses in rings round the mirror ball | | `T.s_wheel` |
| 28.1 | Four stabs, four places | | `T.s_stabs` |
| 29.9 | By turns: houses play the bass line, a tunnel of rings | | `T.s_riff`, `T.s_long` |
| 40.4 | The three places again, in a rain of characters | **Get** 40.4, **Ready** 41.7, **For** 43.0 | `cathedral`, `tinganes`, `lighthouse` |
| 43.9 | Second drop: the town rolls up over us | **JÓLABASS** | `T.s_fold` |
| 47.4 | Inside the rolled-up town | | `T.s_ring` |

Then the two films part:

| Seconds | jolabass_computer | jolabass_computer_lineup |
|---|---|---|
| 50.9 | More gates (`T.s_ringgates`), streets of gold from 54.4 (`T.s_out`) | Tinganes, the cathedral and the hills (`postcard`), **JÓLABASS** |
| 51.3 | | The box opens. On every beat one more line: date, place, five names, the crew |
| 56.1 | `postcard` with **JÓLABASS**, signature at 56.9 | signature at 56.2 |

### jolabass_computer_loop_for_post

| Seconds | What you see |
|---|---|
| 0.0 / 1.8 / 3.5 | Get, Ready, For |
| 5.3 | Drop, JÓLABASS |
| 8.8 | Gates of light |
| 12.3 | Houses round the mirror ball |
| 15.8 | Tinganes with JÓLABASS, box with the details from 16.6, signature at 22.8 |
| 29.3 | The wind takes the words away |
| 29.8 | The lighthouse in the rain of characters. The next "Get" is already falling when the loop starts again |

## How it is made

**A word is made of the same characters as the picture.** `Big` in `engine/xmas/say.py` prints the word from a font, lays the grid of the page over it, and looks at every cell. A cell that is full gets a letter of a text that runs through the word (`READYREADY...`, `BASSBASS...`). At the edge, the cell gets the character whose shape comes closest to the piece of the outline. So the word keeps a clean edge without small pixels.

**Every character is a grain of dust.** `Dust` keeps a place and four or more random numbers for each. A movement is a short function: number between 0 and 1 in, places and brightness out. Coming: `rain`, `burst`, `blown`, `whirl`, `risen`. Going: `sucked`, `wind`, `blast`, `melted`, `hang`. In the wind the characters also wear out: `#` turns to `*`, `+`, `=`, `~`, then to a dot.

**The word is complete on the beat.** The way in is counted backwards from the hit. "Get" with `come=("rain", .42)` starts 0.42 bars before its hit, and the last sign lands on it. That is why it pulls you along to the drop.

**One word is made of another.** For the drop, the signs of "For" stop in the air while the music holds its breath. On the hit the same signs fly together to "JÓLABASS" (`come=("snap", ...)`, `after=...`).

**It stands in the water.** Below the word its mirror image is drawn: flatter, darker, in `=~-`, each row pushed to the side a little by two slow waves. This one trick makes the word a thing in the place and not a text on top of it. A dark rim round the word keeps it readable over a restless picture.

**The camera** is slow while a word stands, and fast between the words. `way(...)` in `engine/xmas/places.py` goes from one position to the next: bar, where it is, where it looks, how narrow the lens is, and how high on the page the thing should be, so that there is room for the word below it.

**The loop.** Picture: the film ends with the place and the rain it began with, and the first word is falling at the end (`word("Get", 79., ...)`, one bar after the end is the first bar). Sound: `"sound": "round"` in `film.json` lets the last beat melt into the beat before the first one.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The folder `designs/computer_trip`: this design borrows its scenes. `film.json` names it in `borrows`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97, not the original song:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

One picture each:

```bash
python render.py picture jolabass_computer 17s
python render.py picture jolabass_computer_lineup 57s
python render.py picture jolabass_computer_loop_for_post 20s
```

The films:

```bash
python render.py film jolabass_computer
python render.py film jolabass_computer_lineup
python render.py film jolabass_computer_loop_for_post
```

The first versions:

```bash
python render.py picture jolabass_computer_first_version 58s
python render.py picture jolabass_computer_lineup_first_version 58s
python render.py film jolabass_computer_first_version jolabass_computer_lineup_first_version
```

## Your own words, names and date

Everything is in **`engine/xmas/say.py`**, near the end of the file. The design [jolabass_comedown](../jolabass_comedown/README.md) uses the same file, so it changes too.

1. **The big word**: function `word`, last line: `Word("JÓLABASS", ..., fill="BASS", ...)`. `fill` is the text inside the letters. The word is stretched to `cols=84` by `rows=25` cells, so short words get wide letters. 6 to 9 letters look best.
2. **Date, place, names, crew**: function `evening`. The five names are the list `names`; up to 26 characters each. With four names, also change the last line of the function to `b0 + step * 7` and `top + 438` (one beat and 68 pixels less), and the 14 in `Panel(60, top, 40, 14, ...)` to 12 (the height of the box, 40 pixels a row).
3. **"Get", "Ready", "For"**: the texts and their sizes are in `BIG`, their times in `make`. If you change a word, change it in both.
4. **The signature**: function `signature`.
5. Look at it: `python render.py picture jolabass_computer_lineup 57s`

The first versions have their own copy: `older/jolabass_computer_first_version/say.py`.

## What you can change

| What | Where | Try |
|---|---|---|
| Colour of the big words | top of `engine/xmas/say.py`: `MINT, PINK, CYAN, GOLD, WHITE`. JÓLABASS changes between `PINK` and `CYAN` on every beat | `PINK` = `(1.30, .82, .14)`. Look at 18.7 s |
| Height of JÓLABASS | `rows=25` in `word` | `rows=40` |
| How a word comes and goes | in `make`: `come=("rain", .42)`, name of the movement and how many bars it takes | `come=("whirl", .42)` |
| Colours of date and names | `INK` | |
| Font of the big words | `font="LilitaOne-Regular.ttf"` in `Word.__init__` | another file from `engine/fonts/` |
| How hard the picture jumps on the drums | `PUNCH` at the top of `jolabass_computer.py`, `power=.85` | 0 is off |
| Which places | `words_at_61`, `middle` and `film` in `jolabass_computer.py`: one line per scene | |

## Files

| | |
|---|---|
| `jolabass_computer.py` | Which scene comes when, and the views of Tórshavn behind the words |
| `film.json` | The five films: song, bars, look, which words (`XMAS_SAY`) |
| `older/jolabass_computer_first_version/say.py` | The words of the first versions |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/say.py` (the words), `engine/xmas/places.py` (lighthouse, cathedral, Tinganes), `designs/computer_trip/computer_trip.py` (the scenes between the words).

## Known limits

- The words are tied to the bars of this song.
- The signature says "generated by hack.fo". In the short promos it says "artscii by hack.fo".
- The film flashes. See [Flashing light](../../README.md#flashing-light).
