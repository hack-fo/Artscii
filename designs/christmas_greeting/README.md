# christmas_greeting

A Christmas greeting with a name that you choose. Four songs, four films, four stories. Each one ends with "Merry Christmas," and the name, letter by letter on the drums, and each film writes in its own way.

![Four stills, all with the words "Merry Christmas, Everyone": pink under a heart, as a neon sign over a small tree with sunglasses, blue and gold under northern lights, in four colours over a crowd](preview.jpg)

*From the left: the films on Last Christmas, Rocking Round the Christmas Tree, Sleigh Bells and Guv Lang Syne, drawn without a name.*

## Your name

```bash
python render.py film christmas_greeting_rocking --name "Ada"
```

- Without `--name` the film says "Everyone".
- Up to 24 letters, spaces do not count. Up to 8 or 9 look good in all four films. A longer name gets smaller, because it has to fit on one line.
- Two words are fine: `--name "Ada Lovelace"`. In `christmas_greeting_guvlangsyne` the second word gets a line of its own.
- Letters with accents work: á, ð, ø, æ, þ, ö, é, ñ, ß and so on. Some letters of Central Europe and Turkey (ć, č, ę, ř, ğ, ş) and other alphabets are missing in the fonts. Then the program stops at once and names the letter.
- The name becomes part of the file name: `films/christmas_greeting_rocking_Ada.mp4`. So several names can lie next to each other.

## Facts

| Film | Song | Part of the song | Length | How the name appears |
|---|---|---|---|---|
| `christmas_greeting_lastchristmas` | BLVCK CROWZ - Last Christmas, 175 beats a minute | 0:31.2 to 1:23.1, bars 22.75 to 60.6 | 51.9 s, 3115 pictures | a spark writes it |
| `christmas_greeting_rocking` | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit), 174 | 1:58.3 to 2:51.7, bars 85.75 to 124.5 | 53.4 s, 3206 pictures | a neon sign with light bulbs |
| `christmas_greeting_sleighbells` | Outline & Accolade - Sleigh Bells, 175 | 0:41.1 to 1:41.1, bars 30 to 73.7 | 59.9 s, 3595 pictures | a constellation |
| `christmas_greeting_guvlangsyne` | Shere Kahnn - Guv Lang Syne, 176 | 0:52.8 to 1:47.5, bars 38.75 to 78.8 | 54.6 s, 3277 pictures | the letters drop in |

| | |
|---|---|
| Picture | 1080x1920, **60** a second |
| Flight engine | not needed |
| Letters or blocks | letters, 120 x 128 small characters of 9 x 15 pixels. Coloured blocks only for a moment, when something bursts |
| Colours | looks `lastchristmas`, `diner`, `nordlys` and `tubes` in `engine/xmas/looks.py` |

## What happens when

Seconds of the clip. All scenes are called in `christmas_greeting.py`. Where the drawing code is: `D` is `diner.py` in this folder, `C` is `engine/xmas/comedy.py`, `L` is `engine/xmas/light.py`, all others are in `engine/xmas/score.py`.

### christmas_greeting_lastchristmas: a spark

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Drum roll: the pieces of a violet tree jump together. Burst at 1.7 | `roll_in`, `boom` |
| 4.5 | It dances. At 7.2 all letters fall down | `dance`, `shed(to=True)` |
| 9.9 | They get up again as a heart that beats | `beatheart` |
| 12.7 | The heart opens and is the tree. Drawers, circling baubles, a climb, a spinning top | `bloom`, `slicer`, `orbitals`, `top` |
| 23.7 | Burst, frozen time, jumping, a forest, wrung | `boom`, `bullet`, `stomp`, `forest`, `twister` |
| 37.0 | Everything is sucked into one spark | `implode` |
| 38.7 | The spark writes "Merry", "Christmas," and from 42.3 the name, one letter on every hit | `greeting` |
| 44.2 | The music stops. A small heart beats above the words | `greeting(heart_at=55)` |
| 45.6 | Fireworks made of snowflakes, to the end | `greeting(works=...)` |

### christmas_greeting_rocking: a star of the 1950s

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A glimpse of the star: a tree with eyes, lashes and red lips. One spotlight, one microphone | `D.glam`, `D.spot` |
| 1.7 | Four hits: pearls, earrings, ribbon, glasses | `D.glam` with `D.drops_in` |
| 4.5 | The drop, lasers, a crowd | `boom`, `lasers` |
| 8.6 | Two snowmen admire the tree. At 10.0 they melt | `D.snowmen` |
| 14.1 | Gingerbread children who know the steps | `D.kids` |
| 19.7 | Six prints like pop art, one on every beat | `D.popart` |
| 22.4 | Father Christmas comes, a little shy. Four kisses. It goes to his head | `D.nick`, `D.kisses`, `D.smitten` |
| 26.6 | He bursts with joy, and flies round the tree. The children saw it | `boom(frm="nick")`, `D.cupid` |
| 32.1 | Equaliser, spinning top. One eye, one mouth, the whole face, a wink | `equal`, `top`, `D.glam` |
| 37.6 | Everybody dances | `D.cast` |
| 41.7 | The sign: neon letters one by one, then from 44.8 the name in light bulbs | `D.marquee` |
| 47.2 | The whole sign lights up, and everybody stands below | `D.star_turn`, `D.kids`, `D.snowmen` |
| 51.9 | A kiss on the glass | `D.sealed` |

### christmas_greeting_sleighbells: northern lights

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Dark, only the star. Northern lights come up around the tree | `L.aurora` |
| 2.7 | The drop. The lights wind round the tree | `boom`, `L.aurora` |
| 8.2 | The star is a lighthouse | `L.lighthouse` |
| 11.0 | Drawers, frozen time, circling baubles, wrung with a turning horizon | `slicer`, `bullet`, `orbitals`, `twister` |
| 24.7 | The dive into letters | `inside` |
| 30.2 | A forest under the northern lights | `forest` |
| 35.7 | A golden bell over the water | `swing` |
| 41.1 | The bell bursts and is the tree | `boom(frm="bell", to="tree")` |
| 46.6 | The lights leave the tree and become stars | `L.constellation` |
| 49.4 | Lines join the stars, the letters light up, the name from 51.1 | `L.constellation` |
| 53.5 | A shooting star lands on the words. If the name has an i or a j, it becomes its dot | `L.constellation(star_at=69)` |

### christmas_greeting_guvlangsyne: a diva and the press

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Dark. The tree opens its eyes, and the first flashes go off | `C.visage`, `C.paparazzi` |
| 3.1 | It poses, then dances with two gingerbread men | `C.vogue`, `C.band` |
| 9.9 | Five hits, five photos, none of them good | `C.gallery` |
| 11.2 | Burst. LED glasses come down from above and show a picture | `boom`, `C.visage(led=...)` |
| 16.7 | All needles fall. Below is a bare trunk in polka-dot shorts | `shed`, `C.undress` |
| 19.4 | Red with anger. Then dancing again, wrung, dizzy | `gulp`, `C.twerk`, `twister` |
| 29.0 | Second drop. A whole forest with glasses | `boom`, `forest`, `C.grove` |
| 34.4 | A new face on every beat | `C.visage` |
| 39.9 | The words drop in, letter by letter. The name from 42.6 | `C.headline` |
| 45.3 | The tree jumps on top of the words, the gingerbread men slide in | `C.headline(party=72)` |
| 52.2 | The last flash: everything becomes one big photo on a pile of the others | `C.portrait` |

## How it is made

The tree, the letters, the drums and the camera work as described in [santadan](../santadan/README.md#how-it-is-made). Special here:

**Words are figures too.** `shapes.lettering` takes a font, fills the letters with points and gives them a little depth. The words are made of the same number of points as the tree. So they can be lit, burst and turned like the tree, and each letter can move on its own.

**Every letter has its hit.** The list `hits` says on which moment of the song every letter comes on: 5 for "Merry", 10 for "Christmas,", and the rest for the name. The name can be long or short, so `spread(times, n)` takes a list of good hits and spreads n letters over it. If there is room they stay on sixteenths, otherwise they are spread evenly.

**The spark** is a pen. It runs along the letters from left to right, and only what it has passed is visible. Small sparks spray off it, fall and go out. It reaches the end of every letter exactly on a hit.

**The sign.** The bulbs in the name are laid along the middle of the strokes of each letter (`bulbs_in` in `diner.py`). The frame has bulbs too, and light runs round it. The camera cuts to each letter as it comes on, and is far away only when the whole sign is lit.

**The constellation.** The lights leave the tree and become the night sky. Then a part of the stars moves to places on the outlines of the letters (`outlines` in `engine/xmas/light.py`). First the stars arrive, then a line runs along each outline, then the letter fills with light.

**A face for a tree.** Eyes, lips and glasses are not points. They are small painted pictures (`diner.py`, `engine/xmas/gags.py`) that stand in front of the tree and turn with it. Where the eyes look is one number, the lid is another. That is enough for a wink, a side glance and a shocked face.

**Photos.** `gallery` keeps the picture of one moment, puts it into a white frame and lets it fly onto a pile. So the photo really shows what was there on that beat.

**60 pictures a second.** Falling letters and flying sparks are smoother that way. It also takes twice as long to draw.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- FriBidi is optional. With it the letters stand exactly as in the finished films; without it the spacing differs by up to 2.5% in two of the four films. On Ubuntu and Debian it comes along with `ffmpeg`.
- The song of the film you want, in `songs/`: `lastchristmas` (3:31.20), `rocking` (2:55.21), `sleighbells` (4:24.00) or `guvlangsyne` (1:46.37), as `.flac` or another ending. The length shows if it is the right version:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/rocking.flac
  ```

  This should say about `175.21`. More checks in [docs/SONGS.md](../../docs/SONGS.md).
- 3.2 GB of free disk space while a film is drawn.

## Draw it

All commands from the main folder of the repository. First look at your name in all four:

```bash
python render.py picture christmas_greeting_lastchristmas 47.5s --name "Ada"
python render.py picture christmas_greeting_rocking 49.5s --name "Ada"
python render.py picture christmas_greeting_sleighbells 56s --name "Ada"
python render.py picture christmas_greeting_guvlangsyne 48s --name "Ada"
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`. They have no name in the file name, so the next name replaces them.

```bash
python render.py film christmas_greeting_lastchristmas --name "Ada"
python render.py film christmas_greeting_rocking --name "Ada"
python render.py film christmas_greeting_sleighbells --name "Ada"
python render.py film christmas_greeting_guvlangsyne --name "Ada"
```

The films go to `films/`. A piece only, for example one second: `python render.py film christmas_greeting_rocking --name "Ada" --part 49-50`.

## What you can change

| What | Where | Try |
|---|---|---|
| The other words | `christmas_greeting.py`, the table `WORDS`: `("Merry", ...)` and `("Christmas,", ...)` | `"Happy"` instead of `"Merry"`. Keep the number of letters: 5 in the first line, 10 in the second with the comma, because every letter has its hit |
| Colour of the name | the last two colours in its `line(NAME, ...)`: foot and head of the letters. Red, green, blue; 1 is full light, more than 1 glows | `(1.15, .72, .22), (1.35, 1.22, .80)`: gold. Look at 46.5 s of the film on Last Christmas |
| When the letters come | the lists `hits` in every film, in bars | |
| 30 pictures a second | `film.json`, `"fps": 30` | half the time to draw |
| Fireworks | `works` in `lastchristmas`: bar, across, up, size | |

`python tools/dry.py christmas_greeting_rocking` goes through the film without drawing and finds typing mistakes in seconds.

## Files

| | |
|---|---|
| `christmas_greeting.py` | The four choreographies, the words, the spreading of the letters over the drums |
| `diner.py` | The star of the 1950s: face, pearls, glasses, snowmen, children, Father Christmas, prints, the neon sign |
| `film.json` | Names, songs, bars, looks and settings of the four films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The film with the press photographers has many small camera flashes in the crowd. The finished films were counted, see [Flashing light](../../README.md#flashing-light). If you change something, count again: `python tools/flash.py films/christmas_greeting_guvlangsyne_Ada.mp4`
- The bulbs in the neon sign need big letters. A name of 12 letters is already hard to read there, and with 24 you see only a row of lights. For long names take another of the four films.
- A letter that is missing in one of the four fonts stops all four films, also those whose own font has it.
- `python render.py list` shows the films without a name; `--name` works only for these four films.
