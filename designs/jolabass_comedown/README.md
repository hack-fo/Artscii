# jolabass_comedown

A promo for a rave in Tórshavn. "Get", "Ready", "For" and "JÓLABASS" stand over the harbour; between the words the camera rides through the groove of a giant record.

![Four stills: Ready in green in front of the old houses, JÓLABASS in pink over the harbour, the golden and violet walls of the groove with the needle, the town with the list of names](preview.jpg)

*The last still is from the version with the line-up.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_comedown` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Only the words |
| `jolabass_comedown_lineup` | 59.9 s, 1797 pictures | 0:55.5 to 1:55.4, bars 31 to 64.45 | Date, place and names at the end |
| `jolabass_comedown_loop_for_post` | 28.7 s, 860 pictures | 0:55.5 to 1:24.2, bars 31 to 47 | A loop without a seam |

| | |
|---|---|
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `dream`: green lines before the drops, then cyan, pink, violet, gold |
| Letters | 90 x 96 characters of 12 x 20 pixels; the small lines in smooth type |

## Scenes

The town: `jolabass_comedown.py`. The ride: `needle_ride` in `record_ride.py`. The times of the words are in `make` in `engine/xmas/say.py`.

### jolabass_comedown and jolabass_comedown_lineup

| Seconds | Scene | Words | Function |
|---|---|---|---|
| 0.0 | The lighthouse in green lines | **Get** | `fly_in` |
| 0.4 | Round the cathedral | **Ready** | `circled` |
| 0.9 | Along the old houses | **For** | `along` |
| 1.8 | First drop: from the sea over the roofs to the church | **JÓLABASS** | `rush` |
| 5.4 | The ride. Left wall cyan, right wall pink | | `needle_ride` |
| 16.1 | Violet and gold, across the ridges, a loop, the needle follows | | `needle_ride` |
| 28.7 | The three places again | **Get**, **Ready** 29.1, **For** 30.0 | `circled`, `along`, `fly_in` |
| 30.4 | Second drop, from the sea | **JÓLABASS** | `rush` |
| 34.0 | The ride. 37.6: a wall closes like a wave | | `needle_ride` |
| 43.9 | Out of the groove. Every ridge is one band of the song | | `needle_ride` |
| 50.1 | Only words: the golden label, the pin in the middle | | `needle_ride` |
| 55.5 | Only words: the town | **JÓLABASS**, signature 56.4 | `town` |
| 50.1 | Line-up: the town. 50.6: a box, a line on each beat | **JÓLABASS**, signature 55.5 | `town` |

### jolabass_comedown_loop_for_post

| Seconds | Scene | Function |
|---|---|---|
| 0.0 / 0.4 / 0.9 | **Get**, **Ready**, **For** | `fly_in`, `circled`, `along` |
| 1.8 | Drop, **JÓLABASS** | `rush` |
| 5.4 | The ride | `needle_ride` |
| 16.1 | The town, **JÓLABASS**. 17.0: the box. 22.4: signature | `town` |
| 26.4 | The wind takes the words. 26.9: lighthouse, next "Get" falls | `fly_in` |

## Technique

| What | Where | How |
|---|---|---|
| Walls from the song, ray marching, camera | `groove.py`, `record_ride.py` | As in [comedown_trip](../comedown_trip/README.md#technique). This copy of the ride is a little different. |
| Parts of the ride | `needle_ride(s, b0, b1)` | A picture depends only on the bar, so any bars can be used alone. |
| Words | `engine/xmas/say.py` | As in [jolabass_computer](../jolabass_computer/README.md#technique). |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/comedown.flac` (or another ending): 3:56.43, first drop at 0:57.31. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).
- The first picture writes `cache/groove_comedown_....npz`. The song can be heard from it: do not publish it.

## Draw

From the main folder:

```bash
python render.py picture jolabass_comedown 8.2s
python render.py picture jolabass_comedown_lineup 58s
python render.py picture jolabass_comedown_loop_for_post 20s
python render.py film jolabass_comedown
python render.py film jolabass_comedown_lineup
python render.py film jolabass_comedown_loop_for_post
```

## Your own words, names and date

In `engine/xmas/say.py`: [steps in jolabass_computer](../jolabass_computer/README.md#your-own-words-names-and-date). A change shows in both designs. Look at it: `python render.py picture jolabass_comedown_lineup 58s`

## Change

Colours: red, green, blue; 1 is full, more glows. The loop uses its own copy of the ride in `loop/`: change it there too.

| What | Where | Values |
|---|---|---|
| Colours of the walls | `record_ride.py`: `CYAN, PINK, ... =` | `CYAN` `(.06, 1., .50)`, `PINK` `(1., .62, .12)`: green, orange. Look at 8.2 s |
| Which colours when | `record_ride.py`: `look_` | `A` left wall, `B` right wall, `C` floor |
| Height of the camera | `record_ride.py`: `UP` | Pairs of bar and metres |
| Colours of the big words | `engine/xmas/say.py`: `MINT, PINK, CYAN, GOLD, WHITE` | |
| Height of the town in the picture | `jolabass_comedown.py`: `cy=.20`, `.38` at the end of `film2` | 0: upper edge, .5: middle |

## Files

| | |
|---|---|
| `jolabass_comedown.py` | Order of the scenes, views of Tórshavn |
| `record_ride.py` | The ride: camera, colours, needle |
| `groove.py` | Cuts the song into the walls, draws them |
| `loop/record_ride.py`, `loop/groove.py` | Older version of both, for the loop |
| `film.json` | Names, song, bars, look, words (`XMAS_SAY`) |
| `preview.jpg` | The picture above |
| `engine/xmas/say.py`, `engine/xmas/places.py` | The words; lighthouse, Tinganes |

## Limits

- **Flashing light:** the films flash. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: words, camera and drums are tied to its bars.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
