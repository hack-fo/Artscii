# jolabass_comedown

A promo for a rave in Tórshavn. "Get", "Ready", "For" and "JÓLABASS" stand over the harbour, and between the words the camera rides through the groove of a giant record. The walls of the groove are cut from the song itself.

![Four stills: Ready in green in front of the old houses, JÓLABASS in pink over the harbour, the golden and violet walls of the groove with the needle ahead, the town with the list of names](preview.jpg)

*The last still is from the version with the line-up.*

## Facts

| | |
|---|---|
| Films | `jolabass_comedown`, 59.9 s (1797 pictures): only the words<br>`jolabass_comedown_lineup`, 59.9 s (1797 pictures): with date, place and names at the end<br>`jolabass_comedown_loop_for_post`, 28.7 s (860 pictures): a loop without a seam |
| Picture | 1080x1920, 30 a second |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.5 to 1:55.4, bars 31 to 64.45. The loop: from 0:55.5 to 1:24.2, bars 31 to 47 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels; the small lines in smooth type |
| Colours | `dream`: green lines before the drops; cyan, pink and violet; violet and gold in the second part of the ride |

The film without words is [comedown_trip](../comedown_trip/README.md). This design has its own copy of the ride, a little different, so a change there does not show here.

## What happens when

Seconds of the clip. The views of the town are functions in `jolabass_comedown.py`, the ride is in `record_ride.py`. When a word comes and goes is written in `make` in `engine/xmas/say.py`.

### jolabass_comedown and jolabass_comedown_lineup

| Seconds | Picture | Words | Function |
|---|---|---|---|
| 0.0 | The lighthouse in green lines comes at you | **Get** | `fly_in` |
| 0.4 | Fast round the cathedral | **Ready** | `circled` |
| 0.9 | Low along the old houses | **For** | `along` |
| 1.8 | First drop: in from the sea, over the turf roofs, up to the church | **JÓLABASS** | `rush` |
| 5.4 | The ride: through the groove, over its ridges, the needle runs ahead. Left wall cyan, right wall pink | | `ride` |
| 16.1 | The walls turn violet and gold. Straight across the ridges, a loop, and the needle comes after us | | |
| 28.7 | The three places again, each only for a moment | **Get**, **Ready** 29.1, **For** 30.0 | `circled`, `along`, `fly_in` |
| 30.4 | Second drop, in from the sea | **JÓLABASS** | `rush` |
| 34.0 | The ride, wilder. From 37.6 the walls close over you like a breaking wave | | `ride` |
| 43.9 | Thrown out of the groove. The land from above; every ridge is one band of the song and goes up and down with it | | |

Then the two films part:

| Seconds | jolabass_comedown | jolabass_comedown_lineup |
|---|---|---|
| 50.1 | The ride goes on: the golden label and the striped pin in the middle of the record | Tinganes and the town (`town`), **JÓLABASS** |
| 50.6 | | The box opens. On every beat one more line: date, place, five names, the crew |
| 55.5 | `town` with **JÓLABASS**, signature at 56.4 | signature at 55.5 |

### jolabass_comedown_loop_for_post

| Seconds | What you see |
|---|---|
| 0.0 | Get, Ready 0.4, For 0.9 |
| 1.8 | Drop, JÓLABASS |
| 5.4 | The ride |
| 16.1 | The town with JÓLABASS, box with the details from 17.0, signature at 22.4 |
| 26.4 | The wind takes the words away |
| 26.9 | The lighthouse in a rain of characters. The next "Get" is already falling when the loop starts again |

## How it is made

**The song is the landscape.** A record has one spiral groove. In a real stereo record the two walls carry the two channels. Here too: the left wall is the left channel, the right wall the right one. `groove.py` filters each channel into three parts. The bass swells at the foot of the wall, the middle makes waves half way up, the high notes ripple under the ridge. A kick is a bulge that leans into the canyon, a clap is a hoop of light.

**Everything comes in time by itself.** The table says which moment of the song lies at which angle of the record. The camera moves so that it passes every place exactly when that moment sounds. So the picture does not react to the music. It drives through it.

**A magnifying glass for sound.** At the speed of the camera, one swing of a bass note would be hundreds of metres long and a high note would be dust. `under_glass` takes a short piece of the sound for every small part of the bar, stretches it (bass 9 times, high notes 330 times), and lets the pieces melt into each other. That keeps the shape of the sound and gives waves you can see.

**Drawing the canyon.** For each of 270 x 480 rays, the program walks forward from the camera until it is inside a wall. The step is about as long as the distance to the nearest wall, so few steps are enough. The result is one patch of colour for each ray, and the letters are chosen from that.

**The camera is a list of numbers over time.** Everything it does has one curve: how high (`UP`), how far to the side (`SIDE`), how it leans (`ROLL`, `ROLL2`), how wide the lens is (`FOV`). A curve is a `Track` of pairs (bar, value). Because every picture depends only on the bar, any stretch of the ride can be used on its own: `ride(s, 34, 47)`.

**The words** are made of the same characters as the picture, and every character can fly. How this works is told in [jolabass_computer](../jolabass_computer/README.md#how-it-is-made); both designs use `engine/xmas/say.py`.

**The loop.** The film ends with the place and the rain it began with, and the first word is already falling. `"sound": "round"` in `film.json` lets the last beat melt into the beat before the first one.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending). Length 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).
- The walls are cut from your own file the first time a picture is drawn. The result (`groove_comedown_....npz`) stays in `cache/`. It is a piece of the song in low quality, so do not publish it.

## Draw it

All commands from the main folder of the repository.

One picture each:

```bash
python render.py picture jolabass_comedown 8.2s
python render.py picture jolabass_comedown_lineup 58s
python render.py picture jolabass_comedown_loop_for_post 20s
```

The films:

```bash
python render.py film jolabass_comedown
python render.py film jolabass_comedown_lineup
python render.py film jolabass_comedown_loop_for_post
```

## Your own words, names and date

All texts are in `engine/xmas/say.py`: date, place, names and crew in the function `evening`, the big word in `word`, the signature in `signature`. The steps, with the rules for more or fewer names, are in the [README of jolabass_computer](../jolabass_computer/README.md#your-own-words-names-and-date). A change shows in both designs. Look at it:

```bash
python render.py picture jolabass_comedown_lineup 58s
```

## What you can change

Colours are red, green, blue. 1 is full, more glows.

| What | Where | Try |
|---|---|---|
| Colours of the walls | `CYAN, PINK, VIOLET, GOLD, WHITE, GREEN` at the top of `record_ride.py` | `CYAN` = `(.06, 1., .50)`, `PINK` = `(1., .62, .12)`: green and orange. Look at 8.2 s |
| Which colours when | `look_` in `record_ride.py`: `A` is the left wall, `B` the right one, `C` the floor | |
| How high the camera flies | `UP` in `record_ride.py`, pairs of bar and metres | |
| Colours of the big words | top of `engine/xmas/say.py` | |
| Height of the town in the picture | `cy=.20` / `.38` in the last lines of `film2` in `jolabass_comedown.py`: 0 is the upper edge, .5 the middle | |

**The loop has its own copy** of the ride in `loop/`. If you change colours or camera, change them there too.

## Files

| | |
|---|---|
| `jolabass_comedown.py` | Which scene comes when, and the views of Tórshavn behind the words |
| `record_ride.py` | The ride: camera, colours, needle, light |
| `groove.py` | Cuts the song into the walls and draws them |
| `loop/record_ride.py`, `loop/groove.py` | An older version of both, used by the loop |
| `film.json` | The three films: song, bars, look, which words (`XMAS_SAY`) |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/say.py` (the words), `engine/xmas/places.py` (lighthouse and Tinganes).

## Known limits

- Words, camera and table of the drums are tied to the bars of this song.
- The signature says "generated by hack.fo". In the short promos it says "artscii by hack.fo".
- The film flashes. See [Flashing light](../../README.md#flashing-light).
