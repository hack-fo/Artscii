# sleighbells

A silver and blue tree in the cold. A golden bell swings in time, and there are a snowman, a snowflake and Santa's sleigh. `sleighbells_solo` is the tree alone, `sleighbells_rave` has lasers and a crowd, `sleighbells_trip` takes everything apart.

![Four stills: the tree from above with golden baubles, a golden bell, a snowman with lasers over a crowd, a white flower with six arms](preview.jpg)

*From the left: two of `sleighbells_solo`, `sleighbells_rave`, `sleighbells_trip`.*

## Facts

| | |
|---|---|
| Films | `sleighbells_solo`, `sleighbells_rave`, `sleighbells_trip`, 58.9 s each (1767 pictures, 1080x1920, 30 a second) |
| Song | Outline & Accolade - Sleigh Bells, from 0:40.8 to 1:39.7, bars 29.75 to 72.7. All three use the same part |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Coloured blocks only for a moment, when something bursts |
| Colours | the look `sleighbells` in `engine/xmas/looks.py`: icy blue and white, a little gold |

## What happens when

Seconds of the clip. All scenes are called in `sleighbells.py`. The names in the last column are functions in `engine/xmas/score.py`.

### sleighbells_solo

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A frozen cloud of pieces drifts home and becomes the tree | `gather` |
| 1.7 | Sucked into a point; the drop at 3.1 | `implode`, `boom` |
| 5.8 | Breathing, sliding drawers, wrung while the horizon turns | `gulp`, `slicer`, `twister`, `barrel` |
| 14.1 | Two bursts that stand still while the camera goes round | `bullet` |
| 19.5 | The baubles circle the tree, the camera looks down from above | `orbitals`, `overhead` |
| 25.0 | The dive into the letters `A` and `*` | `inside` |
| 30.5 | A burst on every bar, then jumping | `bombs`, `stomp` |
| 36.0 | The tree becomes a golden bell. It strikes on every snare | `morph`, `swing` |
| 41.5 | The bell bursts and comes back as the tree | `boom(frm="bell", to="tree")` |
| 44.2 | It dances, the camera flies a figure of eight | `dance`, `eight` |
| 47.0 | One long, deep note: every letter falls down. In the silence they jump home | `shed` |
| 49.7 | Drawers. Then the camera flies straight through the tree | `slicer`, `through` |
| 55.2 | Wrung, sucked into a point, last burst at 57.9 | `twister`, `implode`, `boom` |

### sleighbells_rave

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | The tree rises out of the ground | `calm`, `grow` |
| 3.1 | The drop | `boom`, `punch` |
| 5.8 | Breathing, dancing, drawers | `gulp`, `dance`, `slicer` |
| 14.1 | The bell over the crowd | `swing` |
| 19.5 | A burst on every bar, flying tiers, tiers as an equaliser, wrung | `bombs`, `accordion`, `equal`, `twister` |
| 30.5 | Everybody gets a tree. Then the dive into the letter `A` | `forest`, `inside` |
| 36.0 | A snowman. On every snare he throws up his arms and his hat | `cheer` |
| 41.5 | The snowman bursts and is the tree again | `boom(frm="snowman", to="tree")` |
| 44.2 | Jumping, seen from the floor | `stomp`, `worm` |
| 47.0 | The letters fall | `shed` |
| 49.7 | Bursts, equaliser, wrung, last burst at 57.9 | `bombs`, `equal`, `twister`, `boom` |

### sleighbells_trip

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | A tunnel of wreaths. A snowflake is sucked into a point | `tunnel`, `implode(shape="flake")` |
| 3.1 | The drop | `boom` |
| 5.8 | A flower with six arms | `kaleido` |
| 11.3 | Through one tree after the other | `dive` |
| 16.8 | A snowflake that turns slowly. The camera flies into it | `pose("flake")` |
| 22.3 | Tunnel | `tunnel` |
| 27.8 | From above. Then the room clicks round on every beat | `mandala`, `clockwork` |
| 33.3 | The dive into letters | `inside` |
| 38.7 | A flower with twelve arms, then through the trees again | `kaleido`, `dive` |
| 47.0 | Santa's sleigh in the snow storm | `ride` |
| 49.7 | A faster tunnel, a flower with eight arms | `tunnel`, `kaleido` |
| 57.9 | Last burst | `implode`, `boom` |

## How it is made

The tree, the letters, the drums and the camera work as described in [santadan](../santadan/README.md#how-it-is-made). Special here:

**The bell** hangs from a point above it, and the whole figure turns around that point: `ZROT=amp * np.cos(PI * (q.b - 1) / 2)`. A cosine is how a real bell or a swing moves: fast in the middle, slow at the ends. One swing to and fro takes four beats, and it is timed so that the bell is at one of its ends on every snare. That is when the clapper would strike, so a ring of light goes out there.

**The snowman.** Every point of the figure knows a second place. For arms and hat it is higher up, for the rest it is the same place. One number, `PUMP`, moves all points towards their second place. The snare throws it up, and it comes back softly.

**The sleigh.** `ride` tips the nose up and down in a slow wave, lets the sleigh rise and sink with a second wave that is a little late, and blows the snow backwards faster. The sleigh itself stays where it is.

**The snowflake** has the same number of points as the tree, like all figures. So `implode(..., shape="flake")` needs no code of its own: the same scene that sucks in the tree sucks in the snowflake.

**The long note.** In bar 64 the drums stop and there is one long, deep note. There the film lets go: all letters fall (`shed(s, 64, 66)`), and on bar 66 they are home again, together with the beat. If you have a hole in the music, use it.

**Too much light.** Two lines only turn the light down: `Span(s, 47, 48).mul(OGLOW=.4)`, because the baubles pass close by the camera there, and `Span(s, 38, 40).mul(DIST=1.34, TREEL=.82, LBR=.72)` in the rave, because everything moves on every beat there.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/sleighbells.flac` (or another ending). It has to be the version with 4:24.00:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/sleighbells.flac
  ```

  This should say about `264.00`. A mark for the ear: at 0:39.77 the bass comes in and swells. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture sleighbells_solo 22.6s 38.4s
python render.py picture sleighbells_rave 39.1s
python render.py picture sleighbells_trip 7.5s 48.7s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film sleighbells_solo
python render.py film sleighbells_rave
python render.py film sleighbells_trip
```

The films go to `films/`. A piece only, for example one second: `python render.py film sleighbells_solo --part 38-39`.

## What you can change

| What | Where | Try |
|---|---|---|
| Colours | `film.json`, `"look"` of `sleighbells_solo` | `"nordlys"`: a dark teal tree with green, violet and rose lights. The bell stays gold. Only for the solo, because this look has no snowman and no sleigh |
| Arms of the flower | last number in `kaleido(s, 34, 38, 6)` | 12. Look at 7.5 s |
| Speed of the tunnel | last number in `tunnel(s, 46, 50, 2.)`, wreaths on every beat | `4.` Look at 24 s |
| How far the bell swings | `swing(s, 56, 60)` | `swing(s, 56, 60, amp=.6)`: about twice as far |
| The letters you dive into | `inside(s, 48, [2, 2], "*A")` | `"8@"` |
| Lasers | the list `plan` in `sleighbells_rave` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage`, `spots` |
| Which part of the song | `film.json`, `"bars"` | Shorter is easy. Scenes exist only for bars 29.75 to 72.7 |

`python tools/dry.py sleighbells_trip` goes through the film without drawing and finds typing mistakes in seconds. All scenes: [docs/REFERENCE.md](../../docs/REFERENCE.md#score).

## Files

| | |
|---|---|
| `sleighbells.py` | The three choreographies: `sleighbells_solo`, `sleighbells_rave`, `sleighbells_trip` |
| `film.json` | Names, song, bars, look and settings of the three films |
| `preview.jpg` | The picture above |

## Known limits

- These films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). White and silver flash more easily than green. If you change bursts, cuts or colours, count again: `python tools/flash.py films/sleighbells_rave.mp4`
- The clapper of the bell does not swing by itself, it moves with the bell. The sleigh has no reindeer.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
