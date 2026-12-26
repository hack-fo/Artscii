# computer_trip

Inside the machine. A ball of green wire draws itself, hits the shore, and a town appears. From then on every sound of the song has one thing in the picture that does it: **the ball is the drums and the bass, the houses are the notes, the windows are the voice.**

![Four stills: five green houses grow floor by floor, the mirror ball in the real town, houses in a wheel round the ball, a tunnel bent into a ring](preview.jpg)

## Facts

| | |
|---|---|
| Film | `computer_trip`, 59.8 s (1794 pictures, 1080x1920, 30 a second) |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:36.3 to 2:36.1, bars 54.95 to 89.1 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `machine`: green lines before the drop, then cyan, pink, violet and gold |

The design [jolabass_computer](../jolabass_computer/README.md) uses this film as its background.

## What happens when

Seconds of the clip. All functions are in `computer_trip.py`, except `s_world`, which is in `engine/xmas/wire.py`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Black. On every tick a few more lines of a ball are drawn | `s_ticks` |
| 1.8 | The ball falls, hits the shore, and the town is there in green wire. The houses jump on every chord | `s_struck` |
| 5.1 | The streets are a circuit, and it closes into a ball | `s_world` |
| 8.8 | Five houses. Every low drum adds a floor, later every call of the voice | `s_stairs` |
| 15.2 | Only the voice: the ball breathes | `s_breath` |
| 15.9 | First drop: colour spreads in a ring from where the ball hits. Now the town is real | `s_drop` |
| 19.4 | Low through the old street and through gates of light. Behind every gate the other world, wire or real | `s_race` |
| 22.9 | Houses in rings round the ball, and all of them jump one place further on every kick | `s_wheel` |
| 28.1 | Four stabs, four places | `s_stabs` |
| 29.9, 33.4, 36.9 | Five bass notes are five houses. How high a note is, so high the house stands | `s_riff` |
| 31.6, 35.1, 38.6 | One long chord: a tunnel bent into a ring, and every kick pushes its light down | `s_long` |
| 40.4 | The drums stop. Green again, and it rains characters | `s_break` |
| 43.9 | Second drop: the town rolls up over us | `s_fold` |
| 47.4 | Inside the rolled-up town, then the gates again | `s_ring`, `s_ringgates` |
| 54.4 | Streets of gold close into a ball | `s_out` |
| 56.1 | Lines of light run over it. Where they have been, gold and green change places | `s_lasers` |
| 57.9 | The ball of streets, the last shells | `s_end` |

## How it is made

**One sound, one thing.** This is the idea to steal. When everything in a picture reacts to the drums, you see a flicker. When one ball falls on the kick, five houses play the bass line and windows light up when somebody sings, you understand the song with your eyes. The film looks for the sounds in three places:

- the drums as a table of bars, written by hand (`computer_drums` in `engine/xmas/songs.py`),
- curves of loudness and pitch for voice, melody, bass and drums, measured once from the song and stored as small tables (`engine/heard/`). `E = ears(s)` opens them, `E("voice", b)` is how loud the voice is at bar `b`,
- a list of the bars on which a syllable is sung.

**The ball is a hammer.** A ball that starts to move when the drum is heard looks late. `hammer(hits, high)` turns it round: on the hit the ball is already at the bottom. After that it is torn up, hangs for a moment, and comes down so fast that it lands exactly on the next hit. The time in the air is the time between two hits, so it fits every rhythm.

**The bass line as houses.** `FLOORS` holds how high each of the five notes is. In `s_riff` a house shoots up to that height, swings a little, and falls back when the next note begins.

**The world changes from wire to colour.** The same town is computed twice, once as green lines and once with walls and lamps. A ring decides which of the two you see at each point. When it grows from the ball on the drop, the colour seems to come out of the ball.

**The town rolls up** with a trick. Nothing is rebuilt. Before a point of the town is projected into the picture, it is laid on a circle that gets smaller and smaller. This happens for every house at the same time and costs almost nothing.

**The camera** flies along keys, glides between them, and gets a little push on every kick. `PUNCH` at the top of the file lets the finished picture jump as well, stronger or weaker for each part of the song.

**Two moments in one picture.** The world is computed 60 times a second, but the film has 30 pictures. Two moments go into each. This gives soft movement and calms hard changes.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97, not the original song:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture computer_trip 10.8s
python render.py film computer_trip
```

Without drawing, only to look for mistakes:

```bash
python tools/dry.py computer_trip
```

## What you can change

All in `computer_trip.py`. Colours are red, green, blue. 1 is full, more glows.

| What | Where | Try |
|---|---|---|
| Colours of the houses | `COTTAGES`, six colours | White and blue: `(.90, .90, 1.), (.10, .30, .90)` in turn. Look at 27 s |
| Colours of the windows | `WINDOWS` | Only warm ones: `(1., .74, .22)` five times |
| Colours of the ring tunnel | `s_long(..., cols=(PK, VI, CY, BL))`, or as third value where it is called at the end of the file | `(GO, OR, PK, OR)`. Look at 32.4 s |
| How high the bass notes stand | `FLOORS` | First number: where the first note slides up from. Then one for each note |
| How big the ball is at the start | `R0 = 6.5` | Metres |
| How hard the picture jumps | `PUNCH`, `power=.85` | 0 is off |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

## Files

| | |
|---|---|
| `computer_trip.py` | All scenes. The last function, `computer_trip`, lists them in order |
| `film.json` | Name, song, bars, look and settings |
| `preview.jpg` | The picture above |

## Known limits

- The film is tied to this one song, much more than the others: the syllables and the notes of the bass are typed in.
- The curves in `engine/heard/` only exist for this song and for `comedown`. With a song of your own, `ears(s)` has nothing to read. Then use `s.kicks`, `s.snares` and `s.spec`, see [docs/MAKING_A_FILM.md](../../docs/MAKING_A_FILM.md).
- The film flashes. See [Flashing light](../../README.md#flashing-light).
