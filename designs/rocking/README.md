# rocking

A green tree with red, cream and turquoise baubles on a checkered floor. A wreath turns like a record and gets scratched, and a gingerbread man knows the steps. `rocking_solo` is the tree alone, `rocking_rave` has lasers and a crowd, `rocking_trip` takes everything apart.

![Four stills: the wreath, the slope of the tree from so close that every letter can be read, the gingerbread man over a crowd with lasers, the gingerbread man alone](preview.jpg)

*From the left: two of `rocking_solo`, `rocking_rave`, `rocking_trip`.*

## Facts

| | `rocking_solo` | `rocking_rave` and `rocking_trip` |
|---|---|---|
| Length | 53.6 s, 1607 pictures | 50.7 s, 1521 pictures |
| Part of the song | 1:58.3 to 2:51.9, bars 85.75 to 124.6 | 0:39.7 to 1:30.3, bars 28.75 to 65.5 |

| | |
|---|---|
| Song | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit) |
| Tempo | 174 beats a minute, a bar lasts 1.379 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Coloured blocks for a moment when something bursts, and for one bar as a scene (`voxel`) |
| Colours | the look `rocking` in `engine/xmas/looks.py`: green, warm gold, red, cream, turquoise |

## What happens when

Seconds of the clip. All scenes are called in `rocking.py`. The names in the last column are functions in `engine/xmas/score.py` (`climb`: `scenes.py`).

### rocking_solo

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | The pieces lock together, the light nearly goes out, and comes back with one snare | `slam`, `base` |
| 1.7 | The tiers fly up, three zoom steps, sucked into a point | `accordion`, `stutter`, `implode` |
| 4.5 | The drop: it bursts, and wrings itself while the horizon turns | `boom`, `twister`, `barrel` |
| 8.6 | The wreath turns like a record and is scratched four times | `record` |
| 10.0 | Breathing, then jumping, seen from the floor | `gulp`, `stomp`, `worm` |
| 14.1 | The record again | `record` |
| 15.5 | A burst that stands still while the camera goes round, then circling baubles, then a dance | `bullet`, `orbitals`, `dance` |
| 22.4 | Lights out, and on again with the snare. Rings of light | `base`, `hologram` |
| 26.6 | Second drop: drawers that slide | `boom`, `slicer`, `ratchet` |
| 30.7 | Record. The letters fall. The tree in blocks. Record | `record`, `shed`, `voxel` |
| 37.6 | Every tier follows one band of the music, the camera climbs up | `equal`, `climb` |
| 41.7 | The dive into the letters `@` and `*` | `inside` |
| 47.2 | Circling baubles, seen from above | `orbitals`, `overhead` |
| 51.4 | Last burst | `implode`, `boom` |

### rocking_rave

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Pieces, zoom steps, lights out until the snare at 2.3, flying tiers | `slam`, `stutter`, `accordion` |
| 5.9 | The drop | `boom`, `punch` |
| 10.0 | The gingerbread man dances for one bar. He comes back at 32.1 and 43.1 | `jig` |
| 15.5 | One big red bauble. Again at 37.6 | `pose("bauble")` |
| 16.9 | The letters fall. Then blocks that turn over, then a forest of trees | `shed`, `voxel`, `forest` |
| 23.8 | Lights out, flying tiers, zoom steps, sucked into a point | `base`, `accordion`, `implode` |
| 27.9 | Second drop | `boom`, `punch` |
| 33.4 | Wrung; the room clicks round on every beat | `twister`, `clockwork` |
| 39.0 | The dive into the letter `@` | `inside` |
| 48.6 | Last burst | `boom` |

### rocking_trip

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A tunnel of wreaths | `tunnel` |
| 1.7 | The wreath as a record, sucked into a point | `record`, `implode(shape="wreath")` |
| 5.9 | The drop | `boom` |
| 10.0 | A flower with six arms | `kaleido` |
| 15.5 | Through one tree after the other | `dive` |
| 21.0 | The tree turns into the gingerbread man and he dances. The camera flies into him | `morph`, `jig` |
| 27.9 | Second drop, then the tunnel | `boom`, `tunnel` |
| 36.2 | From above | `mandala` |
| 40.3 | The room clicks round, then the dive into letters | `clockwork`, `inside` |
| 48.6 | Last burst | `implode`, `boom` |

## How it is made

The tree, the letters, the drums and the camera work as described in [santadan](../santadan/README.md#how-it-is-made). Special here:

**The record.** `record(s, 92, 93, at(92, 0, 4, 8, 14))` turns the wreath around its middle. The four numbers are sixteenths of bar 92: at these moments a hand pushes the record back and forth. In the code this is one speed that is usually constant, and for half a beat after each hit follows a sine curve that runs backwards and forwards. The wreath, with its bow, shows very well how it turns.

**The gingerbread man** has no joints. Every one of his points knows where it goes when he dances: one arm up, the other down, a leg out. One number, `PUMP`, says how far. On every beat it changes from plus to minus or back, so the arms change sides. It does not glide there, it goes a little too far and comes back (`spring` in `engine/xmas/score.py`). A hop in between, a small squash when he lands: that is the whole dance.

**Light as an instrument.** In some bars of this song the band stops and one snare comes all alone. There the film switches the light off and on again with the snare: `q.set(TREEL=np.where(q.b < 1.75, .10, .95))`. `TREEL` is the light on the tree, `q.b` counts beats. For a few pictures the letters are also four times as big (`big`).

**One bar, one idea.** This song has a little break every few bars. In the rave these bars belong to the gingerbread man and the bauble: see the line `for b in (36, 40, 52, 56, 60)`. The camera cuts there and back, so you know at once that this is something else.

**Reading the letters.** During the dive, for example at 45 s of the solo, the page itself is enlarged, so you can see how the tree is written: needles in `/`, `<`, `v` and `Y`, tinsel in `X`, `#` and `$`, baubles in `c`, `e`, `o` and `8`. The rows of characters are the table `RAMPS` in `engine/xmas/glyphs.py`, from thin to dense.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/rocking.flac` (or another ending). It has to be the CLIQUES Edit with 2:55.21:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/rocking.flac
  ```

  This should say about `175.21`. A mark for the ear: at 0:45.52 and at 2:02.76 the full beat comes in after a short gap. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture rocking_solo 9.2s 45s
python render.py picture rocking_rave 32.6s
python render.py picture rocking_trip 24.3s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film rocking_solo
python render.py film rocking_rave
python render.py film rocking_trip
```

The films go to `films/`. A piece only, for example one second: `python render.py film rocking_trip --part 24-25`.

## What you can change

| What | Where | Try |
|---|---|---|
| Who dances in the trip | `rocking.py`: `q = jig(s, 44, 48.5, crowd=False); morph(q, "tree", "ginger", 1.5)` | `q = pose(s, 44, 48.5, "bauble", .9, .5, crowd=False); morph(q, "tree", "bauble", 1.5)`: a big red bauble. Look at 24.3 s |
| Arms of the flower | last number in `kaleido(s, 36, 40, 6)` | 10. Look at 12 s |
| When the record is scratched | the last numbers in `record(s, 92, 93, at(92, 0, 4, 8, 14))` | sixteenths of the bar, 0 to 15 |
| How dark the dark bars are | `.10` in `np.where(q.b < 1.75, .10, .95)` | 0 is black, `.4` is dim |
| Lasers | the list `plan` in `rocking_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Colours | the function `rocking` in `engine/xmas/looks.py` | Better: a copy of your own, as in [lastchristmas](../lastchristmas/README.md#what-you-can-change) |
| Which part of the song | `film.json`, `"bars"` | Shorter is easy. Scenes exist only for the bars in the tables above |

`python tools/dry.py rocking_trip` goes through the film without drawing and finds typing mistakes in seconds. All scenes: [docs/REFERENCE.md](../../docs/REFERENCE.md#score).

## Files

| | |
|---|---|
| `rocking.py` | The three choreographies: `rocking_solo`, `rocking_rave`, `rocking_trip` |
| `film.json` | Names, song, bars, look and settings of the three films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). The bars where the light goes off and on count as flashes too. If you change them, count again: `python tools/flash.py films/rocking_rave.mp4`
- In the bar with the turning blocks in the rave the light is turned down on purpose (`Span(s, 43, 44).mul(TREEL=.76, LBR=.85)`), because bright blocks that turn over flash.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
