# jolabass_short6_mirror_sea

A quiet promo. Purple night over the harbour of Tórshavn, a big moon, and graffiti letters that ride in on a long wave. The sea shows everything a second time: town, moon and names, in lines that waver.

![Four stills: GET in front of the moon, JÓLABASS with the date, one name under the title, all names together. All of it is mirrored in the water](preview.jpg)

## Facts

| | |
|---|---|
| Film | `jolabass_short6_mirror_sea_v1`, 14.9 s (448 pictures, 1080x1920, 30 a second) |
| Song | Bare Up - And You Thought, from 1:46.97 to 2:01.90, bars 78 to 88.9. Its drop is the second one of the song |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | neither: smooth picture dots of 3 x 3 pixels, 360 x 640 for the whole picture |
| Colours | violet night, pink houses, violet and hot pink letters |

## What happens when

Seconds of the clip. Everything is in `mirror_sea.py`; the function `picture(b)` draws the picture at bar `b`.

| Seconds | What you see | Where |
|---|---|---|
| 0.3 / 1.0 / 1.7 | **GET**, **READY**, **FOR** stand still for a moment. The moon is dim, few windows are lit | `WORDS`, `ride` |
| 2.7 | The drop: the moon comes out, the windows light up, **JÓLABASS** arrives, a big swell rolls towards you | `picture`, `_sea` |
| 3.1 | **26 DECEMBER** | `picture` |
| 3.4 | The small lines in the water and the signature | `small`, `sign` |
| 4.9 | Title and date glide up and get smaller | `u` and `big` in `picture` |
| 5.5 / 6.9 / 8.2 / 9.6 / 11.0 | One act each, one bar long | `SHOW` |
| 11.5 | The line of the water sinks to make room | `water` |
| 12.3 | All names together, one row after the other | `ALL` |
| 13.6 | Picture and song fade out | `"fade"` in `film.json` |

## How it is made

**One wave carries everything.** `ride()` puts all letters on one long line: the next word waits 1240 dots behind the one that you see. When a word arrives, the whole line is pulled on, softly at the start and with a long brake at the end (`GLIDE`). While a letter moves, its height is a sine of its place. The word stands still exactly on the beat, and its letters turn with the slope of the wave until it does.

**The letters** are an alphabet drawn for these films (`engine/xmas/jola.py`): each letter is a few strokes of a broad pen. `_face` paints them in layers: light rim, a block to the side, a dark outline, then plasma inside. The plasma is a sum of four sine waves of place and time, used to look up a colour in a ring of colours (`PLASMA`). A bevel, a thin line of light and a few chips at the rim make it look like spray paint.

**The sea is the picture upside down.** `_sea` goes through the rows below the water line. For each one it reads a row above the line, 1.3 times as far away, so the mirror image is a little squeezed. Then it shifts that row sideways. The shift is a sum of slow sines, and each raster line gets a little one of its own. Near the line the waves are fine, near you they are wide: the distance goes through a logarithm, which is what perspective does to a flat sea. Then it gets darker and bluer, some spots of open water are added, and the light of the moon on the wave tops.

**A swell with every bar.** A soft bump of extra shift rolls from the water line towards you and catches the light. On the drop it is more than twice as strong.

**The town** is the real one, from the flight engine. Its light is turned into one number, and the number into a colour of three tables: `NIGHT` for walls and hills, `ROSE` for the red houses, `MOONLIT` for cold light. So the town has the colours of the film, whatever colour the lamps had.

**The moon and the clouds** are noise: random numbers on a grid, smoothed and added up in several sizes. Stretched wide and flat it gives clouds, wrapped round a ball it gives the dark patches of the moon.

**In time with the drums.** `KICKS` and `SNARES` are the bars of the hits, written by hand. On a hit the windows get brighter and the water moves more.

**The camera** is a boat that glides towards the old houses on Tinganes (`eye`). In 15 seconds it covers about 60 metres.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/bareup.flac` (or another ending). It has to be the version with 5:09.50:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/bareup.flac
  ```

  This should say about `309.497`. The second drop is at 1:49.71. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture jolabass_short6_mirror_sea_v1 0.65s 4.2s 8.9s 13.7s
python render.py film jolabass_short6_mirror_sea_v1
```

The picture goes to `pictures/`, the film to `films/`. A piece only, for example one second: `python render.py film jolabass_short6_mirror_sea_v1 --part 8-9`.

## Your own words, names and date

All in `mirror_sea.py`.

| What | Where |
|---|---|
| Names, one at a time | `SHOW`: one row for each act. A line is text, height, base line, blades (`"l"`, `"r"`, `"lr"` or `""`), how much later it comes. The number behind the lines is the colour: 0 violet, 1 pink |
| Names, all together | `ALL`: name and colour. A small `x` between two names stays small |
| GET, READY, FOR | `WORDS`, with the bar on which each stands |
| JÓLABASS, date | in the function `picture`: `"JÓLABASS"` and `"26 DECEMBER"` |
| The small lines | in the function `small`. Any letter the font DejaVu Sans Mono has. The upper line is two texts, one from the left and one from the right: if they get longer, they meet |
| Signature | in the function `sign` |

- **A name has to be changed in `SHOW` and in `ALL`.** Example: `("DAGMAR", 405, 1120, "lr", 0.)` → `("THIRD DJ", 405, 1120, "lr", 0.)` and `("DAGMAR", 0)` → `("THIRD DJ", 0)`. Then look at 8.9 s and 13.7 s.
- **The width takes care of itself.** Letters are pushed together until the name fits. The height is the number you give; a long name with a big height gets very thin letters.
- **Letters that exist:** A to Z, Ó, 0 to 9, dot, hyphen, a small x. Small letters become capitals. Any other sign stops the program with a `KeyError`. New ones can be added to the table `G` in `engine/xmas/jola.py`.
- **More or fewer acts:** each row in `SHOW` takes one bar, from bar 82 on. All names together come on bar 87. With another number of acts, move the `87.` in `picture` and the length (below) too.

## What you can change

| What | Where | Try |
|---|---|---|
| Colours of the letters | `PLASMA`: runs of colours, red green blue, 0 to 255. The first two are for big letters, the next two for small ones, the last two for the x | |
| Colours of the town | `NIGHT`, `ROSE`, `MOONLIT` | |
| Sky and moon | `SKY`, `MOON`; place and size of the moon: `mx, my, mr` in `picture` | |
| Size of the picture dots | `P = 3` | `P = 5`: coarse, like an old game. The small lines are counted in picture dots, so make them smaller as well: `size=9, rim=2` in the first line of `tag` |
| How far apart words are | `FAR = 1240.` | |
| How strong the swell is | `push` in `picture`: 1 on the drop, .42 later | |
| Where the boat goes | `eye`: bar, where, looks at, width of the lens | |
| Length | `B0`, `B1` in `mirror_sea.py` **and** `"pictures"` in `film.json` (41.14 for one bar) | |

`P` has to divide 1080 and 1920: 3, 4, 5, 6 or 8.

## Files

| | |
|---|---|
| `mirror_sea.py` | The whole film |
| `film.json` | Name, song, number of pictures, fade |
| `preview.jpg` | The picture above |

Outside this folder: `engine/xmas/jola.py` (the alphabet).

## Known limits

- The place of every name was set by eye for these names. If yours has a long tail or a dot at the bottom, look whether it touches the line below.
- `python tools/dry.py` does not check this film. It paints its pictures itself, there is no list of scenes.
- The map is the real town, but the moon is far too big, and it stands where it looks best.
- The flash counter finds no flash in the finished film. If you make it brighter, count again: `python tools/flash.py films/jolabass_short6_mirror_sea_v1.mp4`. See [Flashing light](../../README.md#flashing-light).
