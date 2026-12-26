# christmas_greeting

Four films on four songs. Each ends with "Merry Christmas," and a name that you choose, letter by letter on the drums.

![Four stills, all with the words "Merry Christmas, Everyone": pink under a heart, as a neon sign over a small tree with sunglasses, blue and gold under northern lights, in four colours over a crowd](preview.jpg)

*From the left: the films on Last Christmas, Rocking Round the Christmas Tree, Sleigh Bells and Guv Lang Syne, drawn without a name.*

## Your name

```bash
python render.py film christmas_greeting_rocking --name "Ada"
```

| | |
|---|---|
| Without `--name` | "Everyone" |
| Length | Up to 24 letters; spaces do not count |
| Best length | Up to 8 or 9 letters. Longer names get smaller |
| Two words | `--name "Ada Lovelace"`. In `christmas_greeting_guvlangsyne` the second word gets its own line |
| Accents | á, ð, ø, æ, þ, ö, é, ñ, ß |
| More accents, but not in `christmas_greeting_guvlangsyne` | ć, č, ę, ř, ğ, ş |
| Missing letter | The program stops and names it |
| Result | `films/christmas_greeting_rocking_Ada.mp4` |

## Facts

| Film | Song | Part of the song | Length | The name | Look |
|---|---|---|---|---|---|
| `christmas_greeting_lastchristmas` | BLVCK CROWZ - Last Christmas, 175 beats a minute | 0:31.2 to 1:23.1, bars 22.75 to 60.6 | 51.9 s, 3115 pictures | written by a spark | `lastchristmas` |
| `christmas_greeting_rocking` | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit), 174 | 1:58.3 to 2:51.7, bars 85.75 to 124.5 | 53.4 s, 3206 pictures | neon sign with light bulbs | `diner` |
| `christmas_greeting_sleighbells` | Outline & Accolade - Sleigh Bells, 175 | 0:41.1 to 1:41.1, bars 30 to 73.7 | 59.9 s, 3595 pictures | constellation | `nordlys` |
| `christmas_greeting_guvlangsyne` | Shere Kahnn - Guv Lang Syne, 176 | 0:52.8 to 1:47.5, bars 38.75 to 78.8 | 54.6 s, 3277 pictures | letters drop in | `tubes` |

| | |
|---|---|
| Picture | 1080x1920, **60** a second |
| Flight engine | not needed |
| Letters | 120 x 128 characters of 9 x 15 pixels. Coloured blocks at bursts |
| Fonts | `engine/fonts/`, [licences](../../LICENSES/fonts/README.md) |

## Scenes

Seconds of the film. Called in `christmas_greeting.py`. `D` is `diner.py` in this folder, `C` is `engine/xmas/comedy.py`, `L` is `engine/xmas/light.py`; the others are in `engine/xmas/score.py`. [Reference](../../docs/REFERENCE.md#score) of `C`, `L` and `score.py`.

### christmas_greeting_lastchristmas

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Drum roll, a violet tree comes together, burst at 1.7 | `roll_in`, `boom` |
| 4.5 | Dance; at 7.2 all letters fall | `dance`, `shed(to=True)` |
| 9.9 | They get up as a beating heart | `beatheart` |
| 12.7 | The tree again: drawers, circling baubles, spinning top | `bloom`, `slicer`, `orbitals`, `top` |
| 23.7 | Burst, frozen time, jumping, forest, wrung | `boom`, `bullet`, `stomp`, `forest`, `twister` |
| 37.0 | Everything is sucked into one spark | `implode` |
| 38.7 | The spark writes the words, from 42.3 the name | `greeting` |
| 44.2 | The music stops, a small heart beats | `greeting(heart_at=55)` |
| 45.6 | Fireworks of snowflakes | `greeting(works=...)` |

### christmas_greeting_rocking

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | A tree with eyes, lashes, red lips; spotlight, microphone | `D.glam`, `D.spot` |
| 1.7 | Four hits: pearls, earrings, ribbon, glasses | `D.glam` with `D.drops_in` |
| 4.5 | The drop, lasers, a crowd | `boom`, `lasers` |
| 8.6 | Two snowmen admire the tree, at 10.0 they melt | `D.snowmen` |
| 14.1 | Two gingerbread children dance | `D.kids` |
| 19.7 | Six pop art prints, one on every beat | `D.popart` |
| 22.4 | Father Christmas gets four kisses | `D.nick`, `D.kisses`, `D.smitten` |
| 26.6 | He bursts and flies round the tree | `boom(frm="nick")`, `D.cupid` |
| 32.1 | Equaliser, spinning top, the face from close by | `equal`, `top`, `D.glam` |
| 37.6 | Everybody dances | `D.cast` |
| 41.7 | Neon letters, from 44.8 the name in bulbs | `D.marquee` |
| 47.2 | The whole sign lights up, everybody below | `D.star_turn`, `D.kids`, `D.snowmen` |
| 51.9 | A kiss on the glass | `D.sealed` |

### christmas_greeting_sleighbells

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Dark, a star, northern lights round the tree | `L.aurora` |
| 2.7 | The drop | `boom`, `L.aurora` |
| 8.2 | The star is a lighthouse | `L.lighthouse` |
| 11.0 | Drawers, frozen time, circling baubles, wrung | `slicer`, `bullet`, `orbitals`, `twister` |
| 24.7 | Dive into letters | `inside` |
| 30.2 | A forest under the northern lights | `forest` |
| 35.7 | A golden bell | `swing` |
| 41.1 | The bell bursts and is the tree | `boom(frm="bell", to="tree")` |
| 46.6 | The lights leave the tree and become stars | `L.constellation` |
| 49.4 | Lines join the stars, letters light up, name from 51.1 | `L.constellation` |
| 53.5 | A shooting star lands, on a j or i as its dot | `L.constellation(star_at=69)` |

### christmas_greeting_guvlangsyne

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Dark, the tree opens its eyes, camera flashes | `C.visage`, `C.paparazzi` |
| 3.1 | It poses, dances with two gingerbread men | `C.vogue`, `C.band` |
| 9.9 | Five hits, five photos | `C.gallery` |
| 11.2 | Burst, LED glasses come down | `boom`, `C.visage(led=...)` |
| 16.7 | All needles fall: a bare trunk in polka-dot shorts | `shed`, `C.undress` |
| 19.4 | Red with anger, dancing, dizzy | `gulp`, `C.twerk`, `twister` |
| 29.0 | Second drop, a forest with glasses | `boom`, `forest`, `C.grove` |
| 34.4 | A new face on every beat | `C.visage` |
| 39.9 | The words drop in, from 42.6 the name | `C.headline` |
| 45.3 | The tree jumps on the words, gingerbread men slide in | `C.headline(party=72)` |
| 52.2 | Everything becomes a photo on a pile | `C.portrait` |

## Technique

Tree, letters, drums: [santadan](../santadan/README.md#technique). Special here:

| What | Where | How |
|---|---|---|
| Words | `engine/xmas/shapes.py`: `lettering` | A font filled with points, as many as the tree has. Each letter can move alone |
| A hit for each letter | `hits`, `spread(times, n)` | 5 for the first word, 10 for the second. `spread` shares the rest among the name |
| Neon sign | `diner.py`: `bulbs_in`, `marquee` | Bulbs along the middle of the strokes. The camera cuts to each letter of the name |
| Faces | `diner.py`, `engine/xmas/gags.py` | Small painted pictures in front of the tree that turn with it |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/lastchristmas.flac` (3:31.20), `rocking.ogg` (2:55.21), `sleighbells.wav` (4:24.00) or `guvlangsyne.mp3` (1:46.37), or other endings. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).
- FriBidi is optional. Without it the spacing of the letters differs by up to 2.5% in two films.
- 3.2 GB of free disk space while a film is drawn.

## Draw

From the main folder. First the name in all four films:

```bash
python render.py picture christmas_greeting_lastchristmas 47.5s --name "Ada"
python render.py picture christmas_greeting_rocking 49.5s --name "Ada"
python render.py picture christmas_greeting_sleighbells 56s --name "Ada"
python render.py picture christmas_greeting_guvlangsyne 48s --name "Ada"
```

Pictures do not have the name in their file name: the next name replaces them.

```bash
python render.py film christmas_greeting_rocking --name "Ada"                 # or another of the four
python render.py film christmas_greeting_rocking --name "Ada" --part 49-50    # one second
python tools/dry.py christmas_greeting_rocking                                # finds mistakes, draws nothing
```

## Change

In `christmas_greeting.py`, if no other file is named. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| The other words | `WORDS`: `("Merry", ...)`, `("Christmas,", ...)` | `"Happy"` for `"Merry"`. Keep 5 letters, and 10 in the second (with the comma) |
| Colour of the name | `line(NAME, ...)`, in `guvlangsyne` `line(WORDS_[0], ...)`: two colours, foot and head | `(1.15, .72, .22), (1.35, 1.22, .80)`: gold. Look at 46.5 s of `christmas_greeting_lastchristmas` |
| When the letters come | `hits` in each film | Bars; beats in `guvlangsyne` |
| Fireworks | `works` in `lastchristmas` | Bar, across, up, size |
| Pictures a second | `film.json`: `"fps"` | 30: half the time to draw |

## Files

| | |
|---|---|
| `christmas_greeting.py` | The four choreographies, the words, `spread` |
| `diner.py` | The film on Rocking Round the Christmas Tree: faces, figures, prints, neon sign |
| `film.json` | Names, songs, bars, looks, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). `christmas_greeting_guvlangsyne` has many small camera flashes. After changes, count again: `python tools/flash.py films/christmas_greeting_guvlangsyne_Ada.mp4`
- The neon sign needs big letters: 12 are hard to read, 24 are only a row of lights. For long names take another film.
- `--name` works only for these four films. `python render.py list` shows them without a name.
- Timed to these songs only.
