# jolabass_short1_arcade_red

Rave promo: red street letters in square blocks, Tórshavn in blocks behind them, running bulbs round the edge.

![Four stills: GET in orange letters, JÓLABASS with date and town, one name big, all names together](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short1_arcade_red_v1` | 17.5 s, 526 pictures | 1:49.3 to 2:06.8, bars 62.4 to 72.4 | Red blocks, bulbs |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | Black, blood red, orange, pale yellow |
| Letters | No characters: blocks of 8 x 8 (town), 6 x 6 (big words), 4 x 4 pixels (date, list) |

## Scenes

All in `arcade_red.py`; `picture(b)` draws bar `b`.

| Seconds | Scene | Function |
|---|---|---|
| 0.2 | **GET**: letters from the front, one by one | `WORDS`, `slam` |
| 1.1 | **READY**: letters from above and below | `dropped` |
| 1.9 | **FOR**: in one piece from the left | `aside` |
| 2.8 | Drop: **JÓLABASS**, the town lights up | `picture` |
| 3.0, 3.2 | **26 DECEMBER**, **TÓRSHAVN** | `picture` |
| 3.5, 3.8 | Two small lines | `facts` |
| 4.4 | Title, date, town move up | `at` in `picture` |
| 4.6 / 6.3 / 8.1 / 9.8 / 11.6 | One act each, then it bursts | `SHOW`, `put`, `burst` |
| 5.4 | Signature | `N.write` |
| 13.3 | All names | `ALL` |
| 15.1 / 15.5 / 15.9 / 16.4 | Four hits: all bulbs on | `STABS`, `bulbs` |
| 17.5 | End | |

## Technique

`N` is `purple_v1.py` of [jolabass_short2_nfo_purple](../jolabass_short2_nfo_purple/README.md).

| What | Where | How |
|---|---|---|
| Two tables | `N._press` | For each block `R`: colour row, `V`: brightness 0 to 4. Dotted steps (`N.DOTS`). |
| Town | `N._town` | Flight engine picture, averaged in blocks; near windows count more. |
| Letters | `piece`, `engine/xmas/jola.py` | Marker strokes, no font file. Arrow and drips, then stretched into a box. |
| Rough edges | `_letters` | Chips, dry streaks, crumbs. Random by place only: no flicker. |
| Bulbs | `bulbs` | Every third one is bright; 4 steps a bar, after the drop 8. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).
- The folder `designs/jolabass_short2_nfo_purple` (`borrows` in `film.json`).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short1_arcade_red_v1 9s 15s
python render.py film jolabass_short1_arcade_red_v1
```

## Change

All in `arcade_red.py`. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `SHOW` | `("DAGMAR", (P_, 630, Q_, 1540), ...)` → `("THIRD DJ", ...)` |
| Name, in the list | `ALL`: text, colour row, width, top, height | `("DAGMAR", 4, 540, 956, ...)` → `("THIRD DJ", 4, 640, 956, ...)` |
| GET, READY, FOR | `WORDS` | Text, bar |
| JÓLABASS (twice), date, town | `picture`, below `if b >= DROP:` | Text, box |
| Small lines | `facts` | Any text |
| Signature | Last `N.write` in `picture` | Any text |
| Number of acts | `TURN`, `END`, `k < 4` in `picture` | Bars |
| Colours | `N.RAMPS`: 7 rows, dark to light | Row 4 (from 0) in blue: `(0, 60, 176), (0, 110, 238), (20, 170, 255), (110, 220, 255), (225, 250, 255)`. Look at 9 s |
| Block size, big words | `BIG = 6` | `12`: very coarse |
| Roughness | `rough=`, `drip=`, `wild=` in `SHOW` | `rough=0., drip=0.`: clean |
| Bulbs | `bulbs` | Speed `8 if full else 4`, number `nx, ny = 18, 33` |
| Camera | `KEYS` | Bar, place, target, lens, height of the target in the picture |

- Change a name in `SHOW` **and** `ALL`. Width in `ALL`: 65 to 90 pixels a letter, at most 970.
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. Small letters become capitals, other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.

## Files

| | |
|---|---|
| `arcade_red.py` | The whole film |
| `film.json` | Name, song, number of pictures, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only.
- The length is written twice: `B0`, `B1` in `arcade_red.py`, `"pictures"` in `film.json` (52.55 a bar).
- `python tools/dry.py` does not check this film: no list of scenes.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
