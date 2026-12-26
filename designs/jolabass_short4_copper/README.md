# jolabass_short4_copper

Copper bars were the pride of the Amiga: shiny bars that move across the screen, a new colour in every line. Here every word is a window onto such a stack of bars. Behind it lies Tórshavn like a picture from an old computer game.

![Four stills: GET, JÓLABASS with the date over the town, two names that shoot in from both sides row by row, all names together](preview.jpg)

## Facts

| | |
|---|---|
| Film | `jolabass_short4_copper_v1`, 17.1 s (513 pictures, 1080x1920, 30 a second) |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 2:18.4 to 2:35.5, bars 79 to 88.75. Its drop is the second one of the song |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | dots of 4 x 4 pixels, 270 x 480 for the whole picture |
| Colours | pink and violet bars with a warm core, violet town, red houses. 22 shades of each |

## What happens when

Seconds of the clip. Everything is in `copper.py`; the function `picture(b)` draws the picture at bar `b`.

| Seconds | What you see | Where |
|---|---|---|
| 0.0 / 0.6 / 1.2 | **GET**, **READY**, **FOR**, each shoots in and out row by row | `FIRST`, `early` |
| 1.8 | The drop: **JÓLABASS** slams in, bars light up in the sky | `header`, `flare` in `picture` |
| 2.1 | **26 DECEMBER** | `header` |
| 2.6 | The small lines | `SMALLS`, `small_lines` |
| 4.8 | Title and date move up and get smaller | `header`, `BIG`, `SMALL` |
| 5.3 / 7.0 / 8.8 / 10.5 / 12.3 | One act each | `SHOW`, `act`, `drum` |
| 13.9 | All names together. One after the other they flash on the beats (the last two together), at 15.8 all at once | `ALL`, `everyone` |
| 17.1 | End | |

## How it is made

**Copper bars.** On the Amiga, a small chip could change the background colour in every line of the screen. `copper()` does the same: it does not draw a picture, it only makes a list of 480 colours, one for each row. A bar is a curve from dark to light to dark (`gloss`), used to look up a colour in a table of metal (`METAL`). The bars ride on a drum that turns: sine gives the height, cosine says whether the bar is in front or behind. The front ones are drawn last.

**A word is a window.** A `Piece` knows for every dot what is there: letter, outline, side, rim. Where a letter is, the colour of its row is taken from the list. So the letters stand still and the metal runs through them.

**A little trick makes it round.** Near the edge of a letter the colour is taken from a row or two higher or lower, depending on the slope of the edge (`bulge`). The bars bend at the edge, and the letter looks like a solid thing.

**The logo distorter.** `distort` moves every row sideways: even rows from one side, odd rows from the other, plus a sine wave. The distance goes to 0 with a power of 2.4, so it rushes in and locks softly.

**Few colours.** The town is the real one from the flight engine. It is reduced to 270 x 480 dots, and its brightness to 22 steps (`STEPS`) of one of three colour tables: town, red houses, warm windows. This is what makes it look like a picture from 1992.

**In time with the drums.** `KICKS` and `SNARES` are the bars of the hits. On a hit, the bar in front gets brighter, the windows too. Picture 53 stands exactly on the drop (`B0` is calculated for this).

**The camera** goes over the water towards the old houses in one slow line (`eye`).

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97, not the original song:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The second drop is at 2:20.15. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture jolabass_short4_copper_v1 9s 16s
python render.py film jolabass_short4_copper_v1
```

## Your own words, names and date

All in `copper.py`.

| What | Where |
|---|---|
| Names, one at a time | `SHOW`: one row for each act: text, height, kind of blade (0, 1, 2 or `None`), then the colour |
| Names, all together | `ALL`: name and colour. `*` is an x with air on both sides |
| GET, READY, FOR | `FIRST`, with the bar of each |
| JÓLABASS, date | in the function `header` |
| The small lines | `SMALLS` |
| Signature | `SIGNED` |

- **A name has to be changed in `SHOW` and in `ALL`.** Example: `("DAGMAr", 436, 1)` → `("THIRD DJ", 436, 1)` and `("DAGMAR", "pink")` → `("THIRD DJ", "pink")`.
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. The small letters `r`, `b`, `l`, `i` are not small: they are other drawings of R, B, L, I that read better in tight rows. All other small letters become capitals. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`.
- **The small lines and the signature have only a few letters**, drawn dot by dot in `TINY`: `A B G H S T U`, `a b c d e f g h i k l n o r s t u v y`, `ó`, the dot and the space. No digits. For more, add them there: 8 rows of dots, two more for a tail. Only ó has an accent.

## What you can change

| What | Where | Try |
|---|---|---|
| Colours of the bars | `METAL`: from the dark rim (0) to the core (1), red green blue, 0 to 255. `SETS` says which two metals take turns | `pink=ramp([(0, (0, 30, 20)), (.45, (0, 150, 110)), (.80, (90, 255, 200)), (1, (240, 255, 230))])`: every second bar green. Look at 9 s |
| Number of bars, their height | `BARS`, one row for each act: `n`, `half` (half the height in dots) | `n=4, half=30.` |
| How fast they turn | `copper(..., speed=.125)`, turns a second | |
| Shades of the town | `STEPS = 22.` | `5.`: big flat areas |
| Colours of the town | `TOWN`, `REDS`, `WARM` | |
| Splinters in the letters | `chips=4` in `letters` | `0`: whole letters |
| Camera | `eye`: bar, where, looks at, width of the lens, height of the horizon | |

`P = 4` is the size of a dot, but do not change it alone: many numbers in the file are counted in dots.

## Files

| | |
|---|---|
| `copper.py` | The whole film |
| `film.json` | Name, song, number of pictures, fade |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/jola.py` (the alphabet).

## Known limits

- The film length is written in two places: `B0`, `B1` in `copper.py` and `"pictures"` in `film.json`. A bar has 52.55 pictures.
- `phase` in `BARS` was chosen for these names, so that a bright bar always stands in the letters. With other names a name can look dark for a moment.
- `python tools/dry.py` does not work for this film. It paints its pictures itself, there is no list of scenes to check.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
