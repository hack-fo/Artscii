# guvlangsyne

A green tree with gold tinsel by candlelight. Four Advent candles are lit one by one, and a golden star swells at you. `guvlangsyne_solo` is the tree alone, `guvlangsyne_rave` has lasers and a crowd, `guvlangsyne_trip` takes everything apart.

![Four stills: four red candles, three of them lit; the tree with red lasers over a crowd; a wreath with a red bow; a tunnel of wreaths with baubles](preview.jpg)

*From the left: `guvlangsyne_solo`, `guvlangsyne_rave`, two of `guvlangsyne_trip`.*

These are the Christmas films on this song. The New Year's films on the same song are in [midnight](../midnight/README.md).

## Facts

| | `guvlangsyne_solo` | `guvlangsyne_rave` and `guvlangsyne_trip` |
|---|---|---|
| Length | 60.0 s, 1800 pictures | 53.5 s, 1606 pictures |
| Part of the song | 0:05.5 to 1:05.5, bars 4 to 48 | 0:52.8 to 1:46.4, bars 38.75 to 78 (the end of the song) |

| | |
|---|---|
| Song | Shere Kahnn - Guv Lang Syne |
| Tempo | 176 beats a minute, a bar lasts 1.364 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Coloured blocks only for a moment, when something bursts |
| Colours | the look `guvlangsyne` in `engine/xmas/looks.py`: deep green, gold, crimson, ivory |

## What happens when

Seconds of the clip. All scenes are called in `guvlangsyne.py`. The names in the last column are functions in `engine/xmas/score.py` (`climb`: `scenes.py`; `five_candles`: `guvlangsyne.py`).

### guvlangsyne_solo

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | On every kick the pieces of the tree jump closer together | `roll_in` |
| 2.7 | The tree winds itself up and is sucked into a point | `Span` with `TWIST`, `implode` |
| 5.5 | The drop: it bursts and comes back | `boom`, `punch` |
| 8.2 | Breathing, sliding drawers, one burst | `gulp`, `slicer`, `bombs` |
| 15.0 | The drums drop out, the letters fall. With the drums they are back | `shed` |
| 16.4 | Wrung, flying tiers seen from the floor | `twister`, `accordion`, `worm` |
| 21.8 | A burst that stands still, then rings of light | `bullet`, `hologram` |
| 25.9 | A golden star jumps at the lens twice, and bursts into the tree | `lunge`, `boom(frm="star", to="tree")` |
| 27.3 | Circling baubles, seen from above. A dance, the camera climbs up | `orbitals`, `overhead`, `dance`, `climb` |
| 35.5 | The dive into the letters `*` and `&` | `inside` |
| 40.9 | Breathing, drawers | `gulp`, `slicer` |
| 47.4 | Lights out. The tree becomes four Advent candles. They are lit at 47.7, 50.5, 53.2 and 55.9 | `morph`, `candles` |
| 57.3 | Five hits, all flames flare up on each | `five_candles` |
| 58.6 | Last burst | `core`, `boom` |

### guvlangsyne_rave

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Dancing, breathing, flying tiers, drawers, with lasers | `dance`, `gulp`, `accordion`, `slicer` |
| 9.9 | Five hits: the camera jumps closer on each | `stutter` |
| 11.2 | The drop | `implode`, `boom`, `punch` |
| 14.0 | A crooked horizon. The letters fall. Wrung with a turning horizon | `tilts`, `shed`, `twister`, `barrel` |
| 24.9 | The dive into the letter `&`, sucked into a point | `inside`, `implode` |
| 29.0 | Second drop | `boom`, `punch` |
| 34.4 | A golden star over the crowd, it jumps at the lens on every bar | `lunge` |
| 39.9 | A burst on every bar, tiers as an equaliser, jumping | `bombs`, `equal`, `stomp` |
| 48.1 | Everybody gets a tree | `forest` |
| 50.8 | Four zoom steps, last burst at 52.2 | `stutter`, `boom` |

### guvlangsyne_trip

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A tunnel of wreaths, faster and faster | `tunnel` |
| 4.4 | The dive into letters | `inside` |
| 9.9 | Five hits in the dark: each of the first four lights one candle, on the fifth all four flare up | `five_candles(dark=True)` |
| 11.2 | The drop | `core`, `boom` |
| 14.0 | A flower with six arms | `kaleido` |
| 19.4 | Through one tree after the other | `dive` |
| 24.9 | The tree becomes a wreath. It turns, and the camera flies through its middle | `pose("wreath")`, `fly` |
| 29.0 | Second drop, then the tunnel | `boom`, `tunnel` |
| 37.2 | The golden star, closer with every bar | `lunge` |
| 41.2 | From above. The room clicks round | `mandala`, `clockwork` |
| 45.3 | The room is one of many: mirror images in all directions | `mirrors` |
| 48.1 | A flower with twelve arms | `kaleido` |
| 50.8 | Four zoom steps, last burst at 52.2 | `stutter`, `boom` |

## How it is made

The tree, the letters, the drums and the camera work as described in [santadan](../santadan/README.md#how-it-is-made). Special here:

**The candles** are made of the same number of points as the tree, so the tree can turn into them. The flames are not points. They are four small shapes drawn on top, so that each can burn, flicker and flare on its own. `candles(s, 39, 46, (39, 41, 43, 45))` says on which bar each one is lit. A new flame is twice as bright at first and calms down within about two beats.

**The flames light the room.** `TREEL=.10 + .24 * (the sum of the four flames)`: the more candles burn, the brighter are the wax and the green. This one line does more for the picture than the flames themselves.

**Five hits.** In bar 46 the song has five hits before the drop, on the sixteenths 0, 4, 8, 10 and 12. The three films show the same five hits in three ways: all candles flare up (solo), the camera jumps closer (rave), one candle after the other lights up in the dark (trip). `five_candles` in `guvlangsyne.py` draws the first and the last; its argument `dark` makes the difference.

**The star** in `lunge` gets a push on every named hit. The push is a spring: too far, back, still. Size, height and light all follow this one curve, and that is why it looks heavy.

**Through the wreath.** The last key of the camera has the distance -0.35: it is behind the wreath. Between 3.4 and -0.35 the camera flies straight through the hole. The wreath turns faster and faster at the same time (`q.vel(ZROT=-.06 - 1.1 * q.u ** 2.5)`; `q.u` goes from 0 to 1 over the scene).

**The mirrors.** For `mirrors` the finished picture shrinks, and copies of it fill the free space on all sides. Every second copy is mirrored, so the edges always fit.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/guvlangsyne.flac` (or another ending). It has to be the version with 1:46.37:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/guvlangsyne.flac
  ```

  This should say about `106.37`. A mark for the ear: the drop at 1:04.09, the second one at 1:21.82. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture guvlangsyne_solo 26.6s 54.2s
python render.py picture guvlangsyne_rave 6.1s
python render.py picture guvlangsyne_trip 26.9s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film guvlangsyne_solo
python render.py film guvlangsyne_rave
python render.py film guvlangsyne_trip
```

The films go to `films/`. A piece only, for example one second: `python render.py film guvlangsyne_solo --part 50-51`.

## What you can change

| What | Where | Try |
|---|---|---|
| When the candles are lit | `guvlangsyne.py`, the last numbers in `candles(s, 39, 46, (39, 41, 43, 45))`, in bars | `(39, 40, 41, 42)`: one on every bar. Look at 52.5 s, all four burn |
| Size of the letters | `film.json`, add `"letters": 9` to `guvlangsyne_trip` | 120 x 128 small characters. The background gets black and the figures get smaller. Look at 26 s |
| On which hits the star jumps | `lunge(s, 64, 68, "star", [64, 65, 66, 67])` | `[64, 64.5, 65, 65.5, 66, 66.5, 67, 67.5]`: twice as often |
| Arms of the flower | last number in `kaleido(s, 49, 53, 6)` | 8 or 10 |
| The letters you dive into | `inside(s, 30, [2, 2], "&*")` | `"8@"` |
| Lasers | the lists `plan` and `roomy` in `guvlangsyne_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Which part of the song | `film.json`, `"bars"` | `[38, 48]` for the solo: fourteen seconds with the candles and the drop |

`python tools/dry.py guvlangsyne_solo` goes through the film without drawing and finds typing mistakes in seconds. All scenes: [docs/REFERENCE.md](../../docs/REFERENCE.md#score).

## Files

| | |
|---|---|
| `guvlangsyne.py` | The three choreographies: `guvlangsyne_solo`, `guvlangsyne_rave`, `guvlangsyne_trip`, and the scene `five_candles` |
| `film.json` | Names, song, bars, look and settings of the three films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). The five hits are close together: if you make them brighter, count again: `python tools/flash.py films/guvlangsyne_rave.mp4`
- The rave and the trip go on until the song ends. There is no music behind bar 78, so `"bars"` cannot go further.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
