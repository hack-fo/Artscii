# santadan

A green and gold Christmas tree, three times. `santadan_solo` is the tree alone in the dark. `santadan_rave` puts it on a stage with lasers, loudspeakers and a crowd. In `santadan_trip` it comes apart and becomes other things.

![Four stills: the tree hanging crooked, Santa in sunglasses over the crowd, a flower with six arms made of the tree, the tree from close by](preview.jpg)

*From the left: `santadan_solo`, `santadan_rave`, `santadan_trip`, `santadan_solo`.*

How a picture is made is explained here in full. The READMEs of [lastchristmas](../lastchristmas/README.md), [rocking](../rocking/README.md), [sleighbells](../sleighbells/README.md) and [guvlangsyne](../guvlangsyne/README.md) build on it.

## Facts

| | `santadan_solo` | `santadan_rave` | `santadan_trip` |
|---|---|---|---|
| Length | 50.4 s, 1512 pictures | 48.3 s, 1450 pictures | 50.4 s, 1512 pictures |
| Part of the song | 1:04.1 to 1:54.5, bars 46.75 to 83.5 | 2:53.8 to 3:42.2, bars 126.75 to 162 | the same as solo |

| | |
|---|---|
| Song | Dream Scheme - Santadan (Extended Mix) |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Coloured blocks only for a moment, when something bursts |
| Colours | the look `santadan` in `engine/xmas/looks.py`: green needles, gold tinsel, red, gold and white baubles |

## What happens when

Seconds of the clip. All scenes are called in `santadan.py`. The names in the last column are functions in `engine/xmas/score.py` (`climb` and `thrown`: `scenes.py`).

### santadan_solo

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | The pieces of the tree fly together. Hard zoom steps on the first drums | `slam`, `stutter` |
| 3.4 | The tree is sucked into one point | `implode` |
| 4.5 | The full beat comes in: the tree bursts, hangs in the air, comes back | `boom`, `punch` |
| 7.2 | It wrings itself like a cloth while the horizon turns once round | `twister`, `barrel` |
| 9.9 | Second burst | `punch`, `boom` |
| 12.7 | The tiers slide apart like drawers, the horizon is crooked | `slicer`, `tilts` |
| 15.4 | It breathes in before every snare and pops | `gulp` |
| 18.2 | It bursts, time stops, the camera goes round the frozen pieces | `bullet` |
| 20.9 | It jumps on every beat | `stomp` |
| 23.7 | The baubles leave and circle it. Later seen from above | `orbitals`, `overhead` |
| 29.1 | The tiers fly up and stack down again. The camera climbs up in a spiral | `accordion`, `climb` |
| 31.9 | Only rings of light are left | `hologram` |
| 34.6 | Every letter on the screen falls down, and jumps back up | `shed` |
| 37.4 | The tree is a red present | `pose("gift")` |
| 40.1 | The camera dives into one letter. It is made of tiny trees | `inside` |
| 44.2 | Burst, zoom steps, sucked into a point | `boom`, `stutter`, `implode` |
| 48.3 | The last burst, it does not come back | `boom` |

### santadan_rave

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Pieces, zoom steps, sucked into a point, now with lasers and crowd | `slam`, `stutter`, `implode` |
| 4.5 | Burst. Then a dance like rubber, second burst at 9.9 | `boom`, `punch`, `dance` |
| 12.7 | Drawers, a burst on every bar, tiers that fly | `slicer`, `bombs`, `accordion` |
| 20.9 | Wrung, jumping, breathing | `twister`, `stomp`, `gulp` |
| 29.1 | The letters fall, then the dive into a letter `&` | `shed`, `inside` |
| 34.6 | The whole room hangs upside down | `slicer`, `upside` |
| 37.4 | Santa in sunglasses over the crowd | `pose("santa")` |
| 42.9 | Santa bursts and comes back as the tree | `boom(frm="santa", to="tree")` |

### santadan_trip

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A flight through a tunnel of wreaths, faster and faster | `tunnel` |
| 4.5 | Burst | `core`, `boom` |
| 7.2 | A flower with six arms, folded out of the tree | `kaleido` |
| 11.3 | The room clicks round a quarter turn on every beat | `twister`, `clockwork` |
| 12.7 | Straight through one tree after the other, each bursts as you enter it | `dive` |
| 18.2 | Straight down from above, the tiers turn against each other | `mandala` |
| 23.7 | Santa in sunglasses. The camera flies into his face | `pose("santa")` |
| 29.1 | Tunnel, then the dive into letters | `tunnel`, `inside` |
| 40.1 | A candy cane | `pose("cane")` |
| 44.2 | A flower with ten arms, sucked into a point, last burst | `kaleido`, `implode`, `boom` |

## How it is made

**The film is a list.** `santadan.py` has under 100 lines and draws nothing. `punch(s, 50, 52)` means: from bar 50 to bar 52, use the scene `punch`. Later lines win over earlier ones, and several scenes can work at the same time.

**The tree is a cloud of points.** `tree()` in `engine/xmas/shapes.py` puts 23,000 needles on seven tiers, five points for each needle, and adds a trunk, 11,000 points of tinsel, a star and presents: about 149,000 points. On top there are 360 light bulbs and 60 baubles. This is worked out once and kept in `cache/`.

**One shape can turn into another**, because every figure (Santa, present, candy cane) is made with the same number of points. `morph(q, "tree", "santa", 1.5)` moves every point from its place in the tree to its place in Santa, within one and a half beats.

**A burst is simple.** Every point knows which piece of the tree it belongs to. One number, `CHUNK`, says how far the pieces have flown. In `boom` it jumps up in a fraction of a second, stays, and goes back to 0 so that it arrives exactly on a beat.

**Everything is one row of numbers per moment.** Turn, twist, size, camera, light, snow and so on are 180 numbers, listed with comments in `engine/xmas/ctl.py`. A scene only writes curves for some of them. That is why any picture can be drawn without the whole film before it. Only a short run-up is drawn first, so that trails of light are right.

**The music.** The kicks and snares are written down by hand as a table (`santadan_drums` in `engine/xmas/songs.py`), on a grid of sixteenths. Every hit is a number that jumps to 1 and dies away. `punch`, the plainest scene, adds the kick to the size of the tree and lets the snare knock the needles off for a moment. How loud the bass and the melody are is measured from the song file.

**The camera** is a list of keys: `k(bar, yaw, pitch, distance, height, roll)`. `fly` draws a smooth curve through them. A key with `"cut"` jumps, `thrown(50, 3.1)` makes two keys that look as if the blast throws the camera back. All keys lie on bars or beats, so the picture changes when the music does.

**From points to letters.** The points are turned, lit and dropped onto a small picture of 270 x 480 light values. Each character covers 3 x 5 of them. Inside a surface the brightness picks the character, from thin (`.`) to dense (`@`), and needles, tinsel, baubles and snow have different rows of characters. At an edge the 15 values become a pattern of on and off, and a table says which character looks most like it. That is why the slopes of the tree are made of `/` and `<`.

**No flicker.** If brightness changes a little, the old character stays. It only changes if the new one fits clearly better. Without this rule every needle would sparkle in a different letter in every picture.

**Falling letters.** For `shed` the page is taken as it is, all characters with their places and colours. From then on they are the things that move: they fall, form a heap, hop with the kicks and leap back up with the snares.

**The dive into a letter.** `inside` zooms into the page until one character fills the screen. Its shape is filled with small copies of the whole page. The zoom goes on into one of them, and that is the start again.

**The tunnel** is the same tree, unrolled: every tier becomes a ring around the camera, and the rings repeat without end. **The flower** folds the picture like a paper star: only one slice is looked at, the others are its mirror images.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/santadan.flac` (or another ending). It has to be the Extended Mix with 4:15.09:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/santadan.flac
  ```

  This should say about `255.09`. A mark for the ear: at 1:08.57 the full beat and the bass come in. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture santadan_solo 22.7s 42.7s
python render.py picture santadan_rave 40.6s
python render.py picture santadan_trip 8.9s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film santadan_solo
python render.py film santadan_rave
python render.py film santadan_trip
```

The films go to `films/`. A piece only, for example one second: `python render.py film santadan_rave --part 40-41`.

## What you can change

| What | Where | Try |
|---|---|---|
| The colours | `film.json`, `"look"` | `"lastchristmas"` for `santadan_solo`: a violet tree and a pink present. The other two films need Santa, and only the look `santadan` has him. Which figures a look has is in its line `extra` in `engine/xmas/looks.py` |
| A scene | `santadan.py` | In `santadan_solo` write `forest(s, 58, 60)` instead of `gulp(s, 58, 60)`: many trees that jump. Look at 16.2 s |
| Which figure | `santadan.py`, `pose(s, 74, 76, "gift", ...)` and the `"gift"` behind it in `morph` | `"santa"` or `"cane"` |
| Arms of the flower | `santadan.py`, last number in `kaleido(s, 52, 55, 6)` | 8, 10 or 12 |
| The letters you dive into | `santadan.py`, `inside(s, 76, [2, 1], "*&")` | other characters that are dense enough, `"8@"` for example |
| Lasers | `santadan.py`, the list `plan` in `santadan_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Which part of the song | `film.json`, `"bars"` | `[50, 58]`: eleven seconds, from the first burst. Scenes exist only for the bars in the tables above |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters on black instead of 90 x 96 |

`python tools/dry.py santadan_solo` goes through the film without drawing and finds typing mistakes in seconds. All scenes: [docs/REFERENCE.md](../../docs/REFERENCE.md#score).

## Files

| | |
|---|---|
| `santadan.py` | The three choreographies: `santadan_solo`, `santadan_rave`, `santadan_trip` |
| `film.json` | Names, song, bars, look and settings of the three films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). If you change bursts, zoom steps or cuts, count again: `python tools/flash.py films/santadan_solo.mp4`
- At the bursts the page is filled with coloured blocks for a few pictures. Video apps that compress strongly turn this into mush.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
- After every change in `santadan.py` the first picture takes longer, because the code is compiled again.
