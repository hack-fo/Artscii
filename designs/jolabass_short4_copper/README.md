# jolabass_short4_copper

Rave promo: words filled with moving copper bars (an Amiga effect), behind them Tórshavn like an old computer game.

![Four stills: GET, JÓLABASS with the date over the town, two names that shoot in from both sides row by row, all names together](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short4_copper_v1` | 17.1 s, 513 pictures | 2:18.4 to 2:35.5, bars 79 to 88.75 | Copper bars; second drop |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | Pink and violet bars with a warm core, violet town, red houses |
| Letters | No characters: 270 x 480 dots of 4 x 4 pixels. Signature: 2 x 2 |

## Scenes

All in `copper.py`; `picture(b)` draws bar `b`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 / 0.6 / 1.2 | **GET**, **READY**, **FOR**: in and out row by row | `FIRST`, `early` |
| 1.8 | Drop: **JÓLABASS** slams in, bars light up in the sky | `header`, `flare` in `picture` |
| 2.1 | **26 DECEMBER** | `header` |
| 2.6 | Small lines | `SMALLS`, `small_lines` |
| 4.8 | Title and date move up | `header`, `BIG`, `SMALL` |
| 5.3 / 7.0 / 8.8 / 10.5 / 12.3 | One act each | `SHOW`, `act`, `drum` |
| 13.9 | All names; they flash on the beats, at 15.8 all at once | `ALL`, `everyone` |
| 17.1 | End | |

## Technique

| What | Where | How |
|---|---|---|
| Copper bars | `copper`, `gloss`, `METAL` | 480 colours, one for each row of dots. The bars ride on a turning drum. |
| Words | `Piece`, `lay_on` | Letters take the colour of their row: they stand still, the metal moves. |
| Round edges | `bulge` in `_lay_on` | Near an edge the colour comes from up to two rows higher or lower. |
| Row by row | `distort` | Even rows from one side, odd rows from the other, plus a sine; soft stop. |
| Town | `_ground`, `STEPS` | Flight engine picture in 22 steps of brightness and three colour tables: `TOWN`, `REDS`, `WARM`. |
| Drums | `KICKS`, `SNARES` | A hit brightens the front bar and the windows. Picture 53 is exactly on the drop. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, second drop at 2:20.15. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short4_copper_v1 9s 16s
python render.py film jolabass_short4_copper_v1
```

## Change

All in `copper.py`. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `SHOW`: text, height, blade (0, 1, 2, `None`); then the colour | `("DAGMAr", 436, 1)` → `("THIRD DJ", 436, 1)` |
| Name, in the list | `ALL`: text, colour | `("DAGMAR", "pink")` → `("THIRD DJ", "pink")`; `*` is an x with air on both sides |
| GET, READY, FOR | `FIRST` | Text, bar |
| JÓLABASS, date | `header` | Text |
| Small lines, signature | `SMALLS`, `SIGNED` | Only the letters below |
| Bar colours | `METAL`, dark rim (0) to core (1); pairs in `SETS` | `pink=ramp([(0, (0, 30, 20)), (.45, (0, 150, 110)), (.80, (90, 255, 200)), (1, (240, 255, 230))])`: every second bar green. Look at 9 s |
| Bars: number, half height in dots | `BARS`, one entry for each act | `n=4, half=30.` |
| Bars: speed | `copper(..., speed=.125)` | Turns a second |
| Shades of the town | `STEPS = 22.` | `5.`: big flat areas |
| Splinters in names and title | `chips=4` in `letters` | `0`: whole letters |
| Camera | `eye` | Bar, place, target, lens, height of the target in the picture |

- Change a name in `SHOW` **and** `ALL`. Weight and spacing: `MORE` (key = text in `SHOW`).
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. `r`, `b`, `l`, `i` are other shapes of R, B, L, I. Other small letters become capitals, other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.
- Small lines and signature: `A B G H S T U`, `a b c d e f g h i k l n o r s t u v y`, `ó`, dot, space. No digits. Add letters to `TINY`: 8 rows of dots, 2 more for a tail.
- Do not change `P` (size of a dot) alone: many numbers are counted in dots.

## Files

| | |
|---|---|
| `copper.py` | The whole film |
| `film.json` | Name, song, number of pictures, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only.
- The length is written twice: `B0`, `B1` in `copper.py`, `"pictures"` in `film.json` (52.55 a bar).
- `phase` in `BARS` fits these names; others can look dark for a moment.
- `python tools/dry.py` does not check this film: no list of scenes.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
