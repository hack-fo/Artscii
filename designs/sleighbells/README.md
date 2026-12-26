# sleighbells

A silver and blue tree in the cold, a golden bell that swings in time, a snowman, a snowflake, Santa's sleigh.

![Four stills: the tree from above with golden baubles, a golden bell, a snowman with lasers over a crowd, a white flower with six arms](preview.jpg)

*From the left: two of `sleighbells_solo`, `sleighbells_rave`, `sleighbells_trip`.*

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `sleighbells_solo` | 58.9 s, 1767 pictures | 0:40.8 to 1:39.7, bars 29.75 to 72.7 | The tree alone |
| `sleighbells_rave` | 58.9 s, 1767 pictures | 0:40.8 to 1:39.7, bars 29.75 to 72.7 | Lasers, crowd |
| `sleighbells_trip` | 58.9 s, 1767 pictures | 0:40.8 to 1:39.7, bars 29.75 to 72.7 | The tree comes apart |

| | |
|---|---|
| Song | Outline & Accolade - Sleigh Bells |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | not needed |
| Look | `sleighbells`: icy blue and white, a little gold |
| Letters | 90 x 96 characters of 12 x 20 pixels. Coloured blocks at bursts |

## Scenes

Seconds of the film. Called in `sleighbells.py`; the functions are in `engine/xmas/score.py` ([reference](../../docs/REFERENCE.md#score)).

### sleighbells_solo

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | A frozen cloud of pieces becomes the tree | `gather` |
| 1.7 | Sucked into a point, the drop at 3.1 | `implode`, `boom` |
| 5.8 | Breathing, drawers, wrung while the horizon turns | `gulp`, `slicer`, `twister`, `barrel` |
| 14.1 | Two bursts stand still, the camera goes round | `bullet` |
| 19.5 | Circling baubles, from above | `orbitals`, `overhead` |
| 25.0 | Dive into the letters `*` and `A` | `inside` |
| 30.5 | A burst on every bar, then jumping | `bombs`, `stomp` |
| 36.0 | A golden bell, it strikes on every snare | `morph`, `swing` |
| 41.5 | The bell bursts and is the tree again | `boom(frm="bell", to="tree")` |
| 44.2 | Dance, the camera flies an eight | `dance`, `eight` |
| 47.0 | One long note: all letters fall, then jump home | `shed` |
| 49.7 | Drawers, the camera flies through the tree | `slicer`, `through` |
| 55.2 | Wrung, sucked in, last burst at 57.9 | `twister`, `implode`, `boom` |

### sleighbells_rave

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | The tree rises out of the ground | `calm`, `grow` |
| 3.1 | The drop | `boom`, `punch` |
| 5.8 | Breathing, dancing, drawers | `gulp`, `dance`, `slicer` |
| 14.1 | The bell over the crowd | `swing` |
| 19.5 | Bursts, flying tiers, equaliser, wrung | `bombs`, `accordion`, `equal`, `twister` |
| 30.5 | Many trees, dive into the letter `A` | `forest`, `inside` |
| 36.0 | A snowman, arms and hat fly up on snares | `cheer` |
| 41.5 | The snowman bursts and is the tree again | `boom(frm="snowman", to="tree")` |
| 44.2 | Jumping, seen from the floor | `stomp`, `worm` |
| 47.0 | Letters fall | `shed` |
| 49.7 | Bursts, equaliser, wrung, last burst at 57.9 | `bombs`, `equal`, `twister`, `boom` |

### sleighbells_trip

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Tunnel of wreaths, a snowflake is sucked in | `tunnel`, `implode(shape="flake")` |
| 3.1 | The drop | `boom` |
| 5.8 | Flower with six arms | `kaleido` |
| 11.3 | Through one tree after the other | `dive` |
| 16.8 | A turning snowflake, the camera flies into it | `pose("flake")` |
| 22.3 | Tunnel | `tunnel` |
| 27.8 | From above, then the room turns on beats | `mandala`, `clockwork` |
| 33.3 | Dive into letters | `inside` |
| 38.7 | Flower with twelve arms, through the trees | `kaleido`, `dive` |
| 47.0 | Santa's sleigh in the snow storm | `ride` |
| 49.7 | Faster tunnel, flower with eight arms | `tunnel`, `kaleido` |
| 57.9 | Last burst | `implode`, `boom` |

## Technique

Tree, letters, drums: [santadan](../santadan/README.md#technique). Special here:

| What | Where | How |
|---|---|---|
| Bell | `score.py`: `swing` | Turns round a point above it, four beats to and fro. A ring on every snare |
| Less light | `Span(s, 38, 40).mul(DIST=1.34, TREEL=.82, LBR=.72)` in rave | Everything moves on every beat there |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) without `setup_engine.py`.
- `songs/sleighbells.wav` (or another ending): 4:24.00, swelling bass from 0:39.77. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture sleighbells_solo 22.6s 38.4s
python render.py picture sleighbells_rave 39.1s
python render.py picture sleighbells_trip 7.5s 48.7s
python render.py film sleighbells_solo
python render.py film sleighbells_rave
python render.py film sleighbells_trip
python render.py film sleighbells_solo --part 38-39    # one second
python tools/dry.py sleighbells_trip                   # finds mistakes, draws nothing
```

## Change

In `sleighbells.py`, if no other file is named.

| What | Where | Values |
|---|---|---|
| Colours | `film.json`: `"look"` of `sleighbells_solo` | `"nordlys"`: dark teal tree; green, violet, rose lights. Has no snowman, snowflake, sleigh |
| Arms of the flower | Last number in `kaleido(s, 34, 38, 6)` | 12. Look at 7.5 s |
| Speed of the tunnel | Last number in `tunnel(s, 46, 50, 2.)`: wreaths on every beat | `4.` Look at 24 s |
| Swing of the bell | `swing(s, 56, 60)` | `swing(s, 56, 60, amp=.6)`: about twice as far |
| Letters of the dive | `inside(s, 48, [2, 2], "*A")` | `"8@"` |
| Lasers | List `plan` in `sleighbells_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Part of the song | `film.json`: `"bars"` | Scenes exist only for bars 29.75 to 72.7 |

## Files

| | |
|---|---|
| `sleighbells.py` | The three choreographies |
| `film.json` | Names, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the films flash, without the automatic limit (`"even_out": false`). See [Flashing light](../../README.md#flashing-light). White and silver flash more easily than green. After changes, count again: `python tools/flash.py films/sleighbells_rave.mp4`
- The clapper moves with the bell, not by itself. The sleigh has no reindeer.
- Timed to this song only.
