# rocking

A green tree with red, cream and turquoise baubles on a checkered floor, a wreath that turns like a record, a dancing gingerbread man.

![Four stills: the wreath, the slope of the tree from so close that every letter can be read, the gingerbread man over a crowd with lasers, the gingerbread man alone](preview.jpg)

*From the left: two of `rocking_solo`, `rocking_rave`, `rocking_trip`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `rocking_solo` | 53.6 s, 1607 pictures | 1:58.3 to 2:51.9, bars 85.75 to 124.6 | The tree alone |
| `rocking_rave` | 50.7 s, 1521 pictures | 0:39.7 to 1:30.3, bars 28.75 to 65.5 | Lasers, crowd |
| `rocking_trip` | 50.7 s, 1521 pictures | 0:39.7 to 1:30.3, bars 28.75 to 65.5 | The tree comes apart |

| | |
|---|---|
| Song | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit) |
| Tempo | 174 beats a minute, a bar lasts 1.379 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | `rocking`: green, warm gold, red, cream, turquoise |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts and in `voxel` |

## Scenes

Seconds of the film. Called in `rocking.py`; the functions are in `engine/xmas/score.py` ([reference](../../docs/REFERENCE.md#score)), `climb` in `scenes.py`.

### rocking_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Pieces lock together, light out, back with one snare | `slam`, `base` |
| 1.7 | Tiers fly up, three zoom steps, sucked in | `accordion`, `stutter`, `implode` |
| 4.5 | The drop: burst, wrung, the horizon turns | `boom`, `twister`, `barrel` |
| 8.6 | The wreath as a record, scratched four times | `record` |
| 10.0 | Breathing, then jumping, seen from the floor | `gulp`, `stomp`, `worm` |
| 14.1 | The record again | `record` |
| 15.5 | A burst stands still, circling baubles, dance | `bullet`, `orbitals`, `dance` |
| 22.4 | Light out, on with the snare, rings of light | `base`, `hologram` |
| 26.6 | Second drop, sliding drawers | `boom`, `slicer`, `ratchet` |
| 30.7 | Record, letters fall, blocks, record | `record`, `shed`, `voxel` |
| 37.6 | Tiers follow bands of the music, camera climbs | `equal`, `climb` |
| 41.7 | Dive into the letters `@` and `*` | `inside` |
| 47.2 | Circling baubles, from above | `orbitals`, `overhead` |
| 51.4 | Last burst | `implode`, `boom` |

### rocking_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Pieces, zoom steps, light out until 2.3, flying tiers | `slam`, `stutter`, `accordion` |
| 5.9 | The drop | `boom`, `punch` |
| 10.0 | Gingerbread man, one bar. Again at 32.1 and 43.1 | `jig` |
| 15.5 | A big red bauble. Again at 37.6 | `pose("bauble")` |
| 16.9 | Letters fall, turning blocks, many trees | `shed`, `voxel`, `forest` |
| 23.8 | Light out, flying tiers, zoom steps, sucked in | `base`, `accordion`, `implode` |
| 27.9 | Second drop | `boom`, `punch` |
| 33.4 | Wrung, the room turns on every beat | `twister`, `clockwork` |
| 39.0 | Dive into the letter `@` | `inside` |
| 48.6 | Last burst | `boom` |

### rocking_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Tunnel of wreaths | `tunnel` |
| 1.7 | The wreath as a record, sucked in | `record`, `implode(shape="wreath")` |
| 5.9 | The drop | `boom` |
| 10.0 | Flower with six arms | `kaleido` |
| 15.5 | Through one tree after the other | `dive` |
| 21.0 | The tree becomes the gingerbread man, camera flies into him | `morph`, `jig` |
| 27.9 | Second drop, tunnel | `boom`, `tunnel` |
| 36.2 | From above | `mandala` |
| 40.3 | The room turns on every beat, dive into letters | `clockwork`, `inside` |
| 48.6 | Last burst | `implode`, `boom` |

## Technique

Tree, letters, drums: [santadan](../santadan/README.md#technique). Special here:

| What | Where | How |
|---|---|---|
| Light out | `np.where(q.b < 1.75, .10, .95)` | Bars with one snare: dark until it comes, then big letters for a moment (`big`) |
| Break bars | `for b in (36, 40, 52, 56, 60)` in rave | Gingerbread man or bauble for one bar, camera cuts there and back |
| Letters of each material | `engine/xmas/glyphs.py`: `RAMPS` | Solo at 45 s: needles `/ < v Y`, tinsel `X # $`, baubles `c e o 8` |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/rocking.ogg` (or another ending): **CLIQUES Edit**, 2:55.21, full beat after a short gap at 0:45.52 and 2:02.76. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture rocking_solo 9.2s 45s
python render.py picture rocking_rave 32.6s
python render.py picture rocking_trip 24.3s
python render.py film rocking_solo
python render.py film rocking_rave
python render.py film rocking_trip
python render.py film rocking_trip --part 24-25    # one second
python tools/dry.py rocking_trip                   # finds mistakes, draws nothing
```

## Change

In `rocking.py`, if no other file is named.

| What | Where | Values |
|---|---|---|
| Dancer in the trip | `q = jig(s, 44, 48.5, crowd=False); morph(q, "tree", "ginger", 1.5)` | `q = pose(s, 44, 48.5, "bauble", .9, .5, crowd=False); morph(q, "tree", "bauble", 1.5)`: a red bauble. Look at 24.3 s |
| Arms of the flower | Last number in `kaleido(s, 36, 40, 6)` | 10. Look at 12 s |
| Scratches | Last numbers in `record(s, 92, 93, at(92, 0, 4, 8, 14))` | Sixteenths of the bar, 0 to 15; each lasts half a beat |
| Dark bars | `.10` in `TREEL=np.where(q.b < 1.75, .10, .95)` | 0: no light on the tree. `.4`: dim |
| Lasers | List `plan` in `rocking_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Colours | `film.json`: `"look"` | A look of your own, as in [lastchristmas](../lastchristmas/README.md#your-own-colours) |
| Part of the song | `film.json`: `"bars"` | Scenes exist only for the bars above |

## Files

| | |
|---|---|
| `rocking.py` | The three choreographies |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). The dark bars count as flashes too. After changes, count again: `python tools/flash.py films/rocking_rave.mp4`
- `Span(s, 43, 44).mul(TREEL=.76, LBR=.85)` in the rave dims the turning blocks, because bright ones flash.
- Timed to this song only.
