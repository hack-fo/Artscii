# guvlangsyne

A green tree with gold tinsel by candlelight, four Advent candles that are lit one by one, a golden star.

![Four stills: four red candles, three of them lit; the tree with red lasers over a crowd; a wreath with a red bow; a tunnel of wreaths with baubles](preview.jpg)

*From the left: `guvlangsyne_solo`, `guvlangsyne_rave`, two of `guvlangsyne_trip`.*

New Year's films on the same song: [midnight](../midnight/README.md).

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `guvlangsyne_solo` | 60.0 s, 1800 pictures | 0:05.5 to 1:05.5, bars 4 to 48 | The tree alone |
| `guvlangsyne_rave` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | Lasers, crowd |
| `guvlangsyne_trip` | 53.5 s, 1606 pictures | 0:52.8 to 1:46.4, bars 38.75 to 78 | The tree comes apart |

| | |
|---|---|
| Song | Shere Kahnn - Guv Lang Syne |
| Tempo | 176 beats a minute, a bar lasts 1.364 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | `guvlangsyne`: deep green, gold, crimson, ivory |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts |

## Scenes

Seconds of the film. Called in `guvlangsyne.py`; the functions are in `engine/xmas/score.py` ([reference](../../docs/REFERENCE.md#score)), `climb` in `scenes.py`, `five_candles` in `guvlangsyne.py`.

### guvlangsyne_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | On every kick the pieces jump closer | `roll_in` |
| 2.7 | The tree winds itself up, sucked in | `Span` with `TWIST`, `implode` |
| 5.5 | The drop | `boom`, `punch` |
| 8.2 | Breathing, sliding drawers, one burst | `gulp`, `slicer`, `bombs` |
| 15.0 | The drums drop out, the letters fall | `shed` |
| 16.4 | Wrung, flying tiers seen from the floor | `twister`, `accordion`, `worm` |
| 21.8 | A burst stands still, rings of light | `bullet`, `hologram` |
| 25.9 | A golden star jumps twice, bursts into the tree | `lunge`, `boom(frm="star", to="tree")` |
| 27.3 | Circling baubles from above, dance, camera climbs | `orbitals`, `overhead`, `dance`, `climb` |
| 35.5 | Dive into the letters `&` and `*` | `inside` |
| 40.9 | Breathing, drawers | `gulp`, `slicer` |
| 47.4 | Lights out. Candles lit at 47.7, 50.5, 53.2, 55.9 | `morph`, `candles` |
| 57.3 | Five hits, all flames flare | `five_candles` |
| 58.6 | Last burst | `core`, `boom` |

### guvlangsyne_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Dancing, breathing, flying tiers, drawers, lasers | `dance`, `gulp`, `accordion`, `slicer` |
| 9.9 | Five hits, the camera jumps closer | `stutter` |
| 11.2 | The drop | `implode`, `boom`, `punch` |
| 14.0 | Crooked horizon, letters fall, wrung | `tilts`, `shed`, `twister`, `barrel` |
| 24.9 | Dive into the letter `&`, sucked in | `inside`, `implode` |
| 29.0 | Second drop | `boom`, `punch` |
| 34.4 | A golden star jumps at the lens every bar | `lunge` |
| 39.9 | A burst on every bar, equaliser, jumping | `bombs`, `equal`, `stomp` |
| 48.1 | Many trees | `forest` |
| 50.8 | Four zoom steps, last burst at 52.2 | `stutter`, `boom` |

### guvlangsyne_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Tunnel of wreaths, faster and faster | `tunnel` |
| 4.4 | Dive into letters | `inside` |
| 9.9 | Five hits in the dark light the candles | `five_candles(dark=True)` |
| 11.2 | The drop | `core`, `boom` |
| 14.0 | Flower with six arms | `kaleido` |
| 19.4 | Through one tree after the other | `dive` |
| 24.9 | A turning wreath, the camera flies through it | `pose("wreath")`, `fly` |
| 29.0 | Second drop, tunnel | `boom`, `tunnel` |
| 37.2 | The golden star, closer every bar | `lunge` |
| 41.2 | From above, the room turns on beats | `mandala`, `clockwork` |
| 45.3 | Mirror images of the room on all sides | `mirrors` |
| 48.1 | Flower with twelve arms | `kaleido` |
| 50.8 | Four zoom steps, last burst at 52.2 | `stutter`, `boom` |

## Technique

Tree, letters, drums: [santadan](../santadan/README.md#technique). Special here:

| What | Where | How |
|---|---|---|
| Flames | `score.py`: `flames` | Four shapes, not points. A new one is twice as bright for up to two beats |
| Light of the flames | `score.py`: `candles` | `TREEL=.10 + .24 * e.sum(1)`: more flames, more light |
| Five hits | `guvlangsyne.py`: `five_candles` | Bar 46, sixteenths 0, 4, 8, 10, 12. Trip: each lights one candle, the last all |
| Through the wreath | Last key of `fly` at bar 59.75 | Camera distance from 3.4 to -0.35. The wreath turns faster: `q.vel(ZROT=-.06 - 1.1 * q.u ** 2.5)` |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/guvlangsyne.mp3` (or another ending): 1:46.37, drops at 1:04.09 and 1:21.82. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture guvlangsyne_solo 26.6s 54.2s
python render.py picture guvlangsyne_rave 6.1s
python render.py picture guvlangsyne_trip 26.9s
python render.py film guvlangsyne_solo
python render.py film guvlangsyne_rave
python render.py film guvlangsyne_trip
python render.py film guvlangsyne_solo --part 50-51    # one second
python tools/dry.py guvlangsyne_solo                   # finds mistakes, draws nothing
```

## Change

In `guvlangsyne.py`, if no other file is named.

| What | Where | Values |
|---|---|---|
| When the candles are lit | Last bars in `candles(s, 39, 46, (39, 41, 43, 45))` | `(39, 40, 41, 42)`: one on every bar. Look at 52.5 s |
| When the star jumps | `lunge(s, 64, 68, "star", [64, 65, 66, 67])` | `[64, 64.5, 65, 65.5, 66, 66.5, 67, 67.5]`: twice as often |
| Arms of the flower | Last number in `kaleido(s, 49, 53, 6)` | 8, 10 |
| Letters of the dive | `inside(s, 30, [2, 2], "&*")` | `"8@"` |
| Lasers | Lists `plan` and `roomy` in `guvlangsyne_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Size of the letters | `film.json`: add `"letters": 9` to `guvlangsyne_trip` | 120 x 128 small characters, black background, smaller figures. Look at 26 s |
| Part of the song | `film.json`: `"bars"` | `[38, 48]` for solo: 14 s, candles and drop |

## Files

| | |
|---|---|
| `guvlangsyne.py` | The three choreographies and the scene `five_candles` |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). The five hits are close together. After changes, count again: `python tools/flash.py films/guvlangsyne_rave.mp4`
- The song ends at bar 78, with the end of rave and trip.
- Timed to this song only.
