# jolabass_computer

A promo for a rave in Tórshavn. The words "Get", "Ready", "For" and "JÓLABASS" stand over the harbour; between them runs [computer_trip](../computer_trip/README.md).

![Four stills: Get in green in front of the lighthouse, JÓLABASS in pink in front of the old town, houses in rings round a mirror ball, the town with the list of names](preview.jpg)

*The last still is from the version with the line-up.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_computer` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Only the words |
| `jolabass_computer_lineup` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Date, place and names at the end |
| `jolabass_computer_loop_for_post` | 31.5 s, 946 pictures | 1:46.9 to 2:18.4, bars 61 to 79 | A loop without a seam |
| `jolabass_computer_first_version` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Older version: simpler words over `computer_trip` |
| `jolabass_computer_lineup_first_version` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Older version with date, place, names |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `machine`: green lines before the drop, then cyan, pink, violet, gold |
| Letters | 90 x 96 characters of 12 x 20 pixels; the small lines in smooth type |

## Scenes

`T.` is `computer_trip.py`; the other functions are in `jolabass_computer.py` and `engine/xmas/places.py`. The times of the words are in `make` in `engine/xmas/say.py`.

### jolabass_computer and jolabass_computer_lineup

| Seconds | Scene | Words | Function |
|---|---|---|---|
| 0.0 | Ticks draw a ball of wire | | `T.s_ticks` |
| 1.8 | It hits the shore, the town in green lines | | `T.s_struck` |
| 5.1 | The streets close into a ball | | `s_world` (`engine/xmas/wire.py`) |
| 8.9 | The lighthouse on Skansin | **Get** 10.6 | `lighthouse` |
| 12.2 | The cathedral | **Ready** 12.4 | `cathedral` |
| 13.9 | The old houses on Tinganes | **For** 14.1 | `tinganes` |
| 15.2 | The ball breathes | | `T.s_breath` |
| 15.9 | First drop: Tinganes in all colours | **JÓLABASS** until 18.9 | `drop` |
| 19.4 | Gates of light | | `T.s_race` |
| 22.9 | Houses in rings round the mirror ball | | `T.s_wheel` |
| 28.1 | Four stabs, four places | | `T.s_stabs` |
| 29.9 | By turns: houses play the bass line, a tunnel | | `T.s_riff`, `T.s_long` |
| 40.4 | The three places in a rain of characters | **Get** 40.4, **Ready** 41.7, **For** 43.0 | `cathedral`, `tinganes`, `lighthouse` |
| 43.9 | Second drop: the town rolls up | **JÓLABASS** | `T.s_fold` |
| 47.4 | Inside the rolled-up town | | `T.s_ring` |
| 50.9 | Only words: gates. 54.4: streets of gold | | `T.s_ringgates`, `T.s_out` |
| 56.1 | Only words: the town | **JÓLABASS**, signature 56.9 | `postcard` |
| 50.9 | Line-up: the town. 51.3: a box, a line on each beat | **JÓLABASS**, signature 56.1 | `postcard` |

### jolabass_computer_loop_for_post

| Seconds | Scene | Function |
|---|---|---|
| 0.0 / 1.8 / 3.5 | **Get**, **Ready**, **For** | `lighthouse`, `cathedral`, `tinganes` |
| 5.3 | Drop, **JÓLABASS** | `drop` |
| 8.8 | Gates of light. 12.3: houses round the mirror ball | `T.s_race`, `T.s_wheel` |
| 15.8 | The town, **JÓLABASS**. 16.6: the box. 22.8: signature | `postcard` |
| 29.3 | The wind takes the words. 29.8: lighthouse, next "Get" falls | `lighthouse` |

## Technique

In `engine/xmas/say.py`, if no other file is named.

| What | Where | How |
|---|---|---|
| Word of characters | `Big` | Full cells of the page: a running text. Edge cells: the character with the closest shape. |
| Movements | `WAYS`, `come=("rain", .42)` | Starts .42 bars before the hit, complete on it. |
| Names of movements | `WAYS` | Coming: `rain`, `burst`, `blown`, `whirl`, `risen`. Going: `sucked`, `wind`, `blast`, `melted`, `hang`. |
| Word out of a word | `come=("snap", ...)`, `after=` | The characters of "For" hang in the air and form "JÓLABASS". |
| In the water | `Word.wet`, `Word.stand` | A flatter, darker mirror image, moved by two waves. |
| Loop | `"sound": "round"` in `film.json` | The last beat melts into the beat before the first one. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).
- The folder `designs/computer_trip`.

## Draw

From the main folder:

```bash
python render.py picture jolabass_computer 17s
python render.py picture jolabass_computer_lineup 57s
python render.py picture jolabass_computer_loop_for_post 20s
python render.py film jolabass_computer
python render.py film jolabass_computer_lineup
python render.py film jolabass_computer_loop_for_post
```

First versions:

```bash
python render.py picture jolabass_computer_first_version 58s
python render.py picture jolabass_computer_lineup_first_version 58s
python render.py film jolabass_computer_first_version jolabass_computer_lineup_first_version
```

## Your own words, names and date

In `engine/xmas/say.py`. [jolabass_comedown](../jolabass_comedown/README.md) uses the same file and changes too. The first versions have their own: `older/jolabass_computer_first_version/say.py`.

| What | Function | Values |
|---|---|---|
| Big word | `word`, last line | `"JÓLABASS"`; `fill`: the text inside the letters. 6 to 9 letters look best |
| Date, place, crew | `evening` | |
| Names | `evening`: `names` | Five, up to 26 characters each |
| "Get", "Ready", "For" | `BIG` (text, size) and `make` (times) | Change a word in both |
| Signature | `signature` | "generated by hack.fo" |

Four names: in `evening` change the last line to `b0 + step * 7` and `top + 438`, and the 14 in `Panel(60, top, 40, 14, ...)` to 12.

Look at it: `python render.py picture jolabass_computer_lineup 57s`

## Change

`say.py` is `engine/xmas/say.py`. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Colours of the big words | `say.py`: `MINT, PINK, CYAN, GOLD, WHITE` | `PINK` `(1.30, .82, .14)`. Look at 18.7 s |
| Height of JÓLABASS | `say.py`, `word`: `rows=25` | `40`. Line-up and loop: `rows=20` in `make` |
| Movement of a word | `say.py`, `make`: `come=("rain", .42)` | `("whirl", .42)`: name, bars |
| Colours of date and names | `say.py`: `INK` | 0 to 255 |
| Font | `say.py`, `Word.__init__`: `font=` | A file from `engine/fonts/` |
| Jump on the drums (not the loop) | `jolabass_computer.py`: `PUNCH`, `power=.85` | `0`: off |
| Places | `jolabass_computer.py`: `words_at_61`, `middle`, `film` | One line for each scene |

## Files

| | |
|---|---|
| `jolabass_computer.py` | Order of the scenes, views of Tórshavn |
| `older/jolabass_computer_first_version/say.py` | Words of the first versions |
| `film.json` | Names, song, bars, look, words (`XMAS_SAY`) |
| `preview.jpg` | The picture above |
| `engine/xmas/say.py`, `engine/xmas/places.py` | The words; lighthouse, cathedral, Tinganes |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: the words are tied to its bars.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
