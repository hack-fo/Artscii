# bareup

New Year's Eve on the roofs of a city that does not exist, told twice with the same music. `bareup_solo` follows a rocket with a very long fuse. `bareup_rave` is the party around it.

![Four stills: the fuse runs round the rocket, drones draw a rocket over the harbour, the crowd under a ball full of light, the ball comes down](preview.jpg)

*Left two: `bareup_solo`. Right two: `bareup_rave`.*

## Facts

| | |
|---|---|
| Films | `bareup_solo` and `bareup_rave`, 59.9 s each (1798 pictures, 1080x1920, 30 a second) |
| Song | Bare Up - And You Thought, from 1:13.7 to 2:13.6, bars 53.75 to 97.45 |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Flight engine | not needed |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels. Blocks only for a moment, when something bursts |
| Colours | solo: `rose` (warm white, gold, red). rave: `neon` (cyan, pink, violet) |

## What happens when

Seconds of the clip. The scenes are called in `bareup.py`. The names behind them say where the drawing code is: `M` is `engine/xmas/midnight.py`, `Z` is `engine/xmas/showtime.py`, `party` is `engine/xmas/party.py`.

### bareup_solo

| Seconds | Scene | Drawn by |
|---|---|---|
| 0.0 | A cork flies into the lens | `M.cork` |
| 1.7 | A clock, a few minutes to go | `Z.clock` |
| 3.1 | On the highest roof stands a rocket. A spark runs along the fuse, round and round | `Z.fuse` |
| 5.8 | Clock, then a bottle that is about to go off | `Z.clock`, `M.cork` |
| 8.6 | The fuse from above, the last minute, the fuse from close by | `Z.fuse`, `Z.clock` |
| 12.7 | The spark arrives. The rocket coughs and hangs its head | `Z.dud` |
| 14.1 | First drop: it goes off after all, over the water | `party.drop`, `Z.battery` |
| 16.8 | A second rocket flies through the streets | `M.street` |
| 19.5 | Small mirror balls circle the big one | `party.play`, `moons` |
| 22.3 | A burst that runs backwards, then the ball jumps with the drums | `party.drop`, `punch` |
| 25.0 | Two glasses meet. Then the ball sinks in one of them | `M.toast`, `Z.sunk` |
| 30.5 | A bottle dances over the harbour | `M.jive` |
| 33.3 | Through a cloud of balls, then a clock strikes four times | `party.play`, `Z.clock` |
| 36.0 | Second drop, out of the clock | `party.drop` |
| 38.7 | Up on a rocket, it opens over the town, the ball from above | `party.play`, `M.burst` |
| 44.2 | A shell on every drum | `Z.fusillade` |
| 47.0 | 300 drones draw a rocket, a bottle, two glasses and a clock | `Z.drones` |
| 52.5 | Clock, a tunnel of wheels, and the ball comes down its cable | `Z.clock`, `party.play`, `M.descend` |
| 57.9 | The last burst. At 59.0 two glasses meet | `party.drop`, `cheers` |

### bareup_rave

| Seconds | Scene | Drawn by |
|---|---|---|
| 0.0 | The ball over the crowd, lasers, confetti cannons | `punch`, `lasers`, `M.cannons` |
| 3.1 | The ball fills with light from below, a little more on every eighth | `Z.charge` |
| 12.7 | It shakes, in big letters | `stutter` |
| 14.1 | First drop: it bursts over the crowd. Then a dancing bottle, a ball that twists | `party.drop`, `party.play` |
| 22.3 | Second burst, the ball is pulled apart like an accordion | `party.drop`, `accordion` |
| 25.0 | Paper hats, a tunnel of rings, the belts of the ball part, the town as an equaliser | `party.play` |
| 36.0 | Second drop. A bottle pops, and every roof has its own ball | `party.drop`, `party.play` |
| 44.2 | The ball dances on its cable | `party.play`, `dance` |
| 47.0 | Somebody draws a star with a sparkler, the crowd holds up lights | `M.sparkler`, `Z.torches` |
| 52.5 | The ball comes down in 15 steps, brighter with every step | `M.descend` |
| 57.9 | The last burst, then everything at once | `party.drop`, `lasers`, `bouquet` |

## How it is made

**The film is a list.** `bareup.py` has 98 lines and draws nothing itself. Every line says: from this bar to that bar, this scene, seen from here. `Z.fuse(s, 56, 57, run, "rise")` is the fuse, from bar 56 to bar 57, with a camera that rises. If you know the bars of a song you can build a film like this in an evening.

**One spark, four scenes.** The fuse is seen four times, with a clock and a bottle in between. The spark does not jump, because all four scenes get the same two numbers: `run = (55.6, 63.)`, lit on bar 55.6, there on bar 63. The spark is worked out from the bar, not from the scene.

**The things are clouds of points.** Ball, rocket, bottle and clock are thousands of points in space, each with a colour and a direction it faces. The engine turns them, lights them and drops them onto the page. A burst gives every point a speed. When time runs backwards, everything comes together again.

**Then letters.** The page has 90 x 96 characters. For each of them 3 x 5 small light values are measured, and the character whose shape is closest gets printed. That is why the edge of the ball shows brackets and slashes and not only `#` and `.`.

**The music.** The drums are written down by hand as a table (`bareup_drums` in `engine/xmas/songs.py`). Every kick and snare is a number that jumps to 1 and dies away, and scenes multiply sizes and light with it. The height of the equaliser comes from the measured spectrum of the song.

**When the song is silent, the picture reacts.** In this drop the music stops for a moment again and again. `hush(s, 64, "freeze")` makes something happen in exactly that gap: time stands still and the colour goes (`freeze`), it runs backwards (`rewind`), the screen is switched off like an old television (`crt`), it goes down the drain (`hole`), it is cut in two (`slash`) or wiped line by line (`cls`). Where the gaps are is in the table `QUIET` in `engine/xmas/scenes.py`.

**The camera** is a list of keys: `k(bar, yaw, pitch, distance, height, roll)`. Between two keys it glides, `"cut"` jumps. In the calm parts one key lasts a bar, before the drop there is a cut on every hit.

**The drones.** A grid is laid over the shape. Every square that the shape covers gets one drone, with the colour of the shape at this place. For the next figure every drone gets a new place. On the way it swings out to a side of its own, and it arrives exactly on the chord.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README. The step with `setup_engine.py` is **not** needed for this design.
- The song as `songs/bareup.flac` (or another ending). It has to be the version with 5:09.50:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/bareup.flac
  ```

  This should say about `309.497`. A mark for the ear: the first drop is at 1:27.77. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture bareup_solo 3.5s 48.5s
python render.py picture bareup_rave 10.5s
```

The first picture takes some minutes, because the code is compiled. The pictures go to `pictures/`.

```bash
python render.py film bareup_solo
python render.py film bareup_rave
```

The films go to `films/`. A piece only, for example one second: `python render.py film bareup_solo --part 48-49`.

## What you can change

| What | Where | Try |
|---|---|---|
| What the drones draw | `bareup.py`, line `Z.drones(s, 88, 92, [...])` | `"star"` or `"hat"` instead of `"bottle"`. The names are those in `extra` of the look in `engine/xmas/looks.py`. Look at 49.8 s |
| All colours, and what the ball is | `film.json`, `"look"` | `rose`, `midnight`, `prism`: a mirror ball. `neon`: a ball of crystal. `gold`: a tower of champagne glasses. With `gold` Python may print the warning `Mean of empty slice`. The picture is fine |
| How long the fuse burns | `bareup.py`, `run = (55.6, 63.)` | The first number is when it is lit, the second when it arrives (keep 63) |
| What happens in the gaps | `bareup.py`, `hush(s, bar, "...")` | Swap `freeze`, `rewind`, `crt`, `hole`, `slash`, `cls` |
| Lasers | `bareup.py`, `lasers(s, a, b, "star")` | `star`, `cross`, `fan`, `sweep`, `tunnel`, `cage` |
| Size of a burst | `bareup.py`, `size=` in `party.drop` | 3 to 5 |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters instead of 90 x 96 |
| Which part of the song | `film.json`, `"bars"` | Shorter is easy: `[53.75, 72]`. Scenes exist only for bars 53.75 to 97.45 |

`python tools/dry.py bareup_solo` goes through the film without drawing and finds typing mistakes in seconds.

## Files

| | |
|---|---|
| `bareup.py` | Both choreographies: `bareup_solo` and `bareup_rave` |
| `film.json` | Names, song, bars, look and settings of the two films |
| `preview.jpg` | The picture above |

## Known limits

- These two films are drawn **without** the automatic limit for flashes (`"even_out": false` in `film.json`). The finished films were counted, see [Flashing light](../../README.md#flashing-light). If you change bursts or cuts, count again.
- At the bursts the whole page is filled with coloured blocks for a few pictures. Video apps that compress strongly turn this into mush.
- The film is written for this one song. With another song the scenes still come, but not on its drums.
