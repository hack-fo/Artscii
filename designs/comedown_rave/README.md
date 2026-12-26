# comedown_rave

Something as big as the harbour comes down over Tórshavn, and under it they dance. Its belly is a loudspeaker and hears the bass, its beams are the drums. Outside its light the town is only green lines. What the light touches is real.

![Four stills: the ship over the crowd, the ship from above in the green world, it lifts people and houses, the crowd from close by](preview.jpg)

## Facts

| | |
|---|---|
| Film | `comedown_rave_v1_mothership`, 59.9 s (1797 pictures, 1080x1920, 30 a second) |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.5 to 1:55.4, bars 31 to 64.45 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`), for the town, the harbour and the hills |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `night_`, a look of its own in `mothership_rave.py`: pink and cyan on dark violet |

## What happens when

Seconds of the clip. `outside` draws everything except the tunnel, `inside` draws that. Both are at the end of `mothership_rave.py`. The way of the camera is in the three lists `ONE`, `LIFT` and `TWO`.

| Seconds | What you see |
|---|---|
| 0.0 | Green lines: a crowd on a raft in the harbour, and something huge above the clouds. On every hit one more ring of it lights up |
| 1.8 | First drop: the clouds tear open, and it hangs over us in colour |
| 3.6 | Beams search and find Tinganes, the old houses. We fly there |
| 7.2 | Close under the rim, then round the outside and above it. The green land lies below, and a circle of it becomes real, a bit more on every kick |
| 14.3 | A drum fill, and the ship rocks |
| 16.1 | Among the people on the raft. All eight beams now |
| 28.7 | A break: the middle opens, and a wide beam lifts people, boats and small houses |
| 30.4 | Second drop: inside. A tunnel of rings, first round, then with six corners |
| 34.0 | Above the ship. Now the whole land is real, and every note of the melody runs over the water as a ring |
| 43.9 | A long deep note: the ship comes down until it nearly touches the hats, and everybody ducks |
| 44.8 | It lifts, and the crowd jumps |
| 50.3 | A round through the old houses on Tinganes and back to the raft |
| 56.2 | Straight up into the loudspeaker |
| 59.1 | The last hit: it is gone. Green lines, and a thin streak of light |

## How it is made

**One place, one night, one thing.** The film has one subject, and it never leaves the picture for long. All ideas are about it: what it hears, what its light does, how the people react.

**The shape of the ship is one curve.** `_below(r)` says how far down the underside reaches at the distance `r` from the middle: a membrane with a cap, a bead round it, a flat ring, a lip. Turned round once, that is a ship. A ray from the lens is followed in steps until it is under the curve. So the shape can be changed by editing a few numbers, and it can pump with the bass, because the bass is simply added to the curve.

**The belly is a loudspeaker.** From every kick a bright ring runs from the middle to the rim. The program only remembers how long ago the last four kicks were (`ages`). The painter colours a point if its distance from the middle fits one of these ages.

**Two worlds and a list of lights.** Like in [computer_flight](../computer_flight/README.md) the town is computed twice, once as wire, once as real. What decides here is the light: inside a beam, or inside the circle under the ship, the real town is shown. `real_of(b)` says how big this circle is, and it grows one step on every kick between 8 and 23 s.

**Light in the air.** A beam is a long cone. For every ray it is worked out how near it passes the line in the middle of the cone. Near is bright, and a beam that points at you is brighter still. If one passes right over the lens the picture would turn white, so `airy` turns it down there.

**The people** stand on a raft of 92 x 42 metres. Each of them has a place, a size and a few random numbers that decide who holds up one arm or two, who wears a hat and who jumps a little late. In the break fifteen of them float up, each at its own moment (`RISE`). Whoever is right under the lens ducks, so that the camera can glide through.

**The camera glides, and that is all it does.** In this film it never answers the music (`eye`: "It glides"). The ship, the light, the rings and the crowd do. A calm camera and a wild world are easier to watch than the other way round. The way is a list of places with the point it looks at, smoothed over about half a bar.

**The music.** Kicks and claps are lists of bars at the top of the file. The loudness of bass and voice is read from measured curves (`ears(s)`), and `NOTES` holds the bars of the melody.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending), the version with 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture comedown_rave_v1_mothership 7.6s
python render.py film comedown_rave_v1_mothership
```

## What you can change

In `mothership_rave.py`, unless something else is said. Colours are red, green, blue. 1 is full.

| What | Where | Try |
|---|---|---|
| The two main colours | `PINK, CYAN, ... =` near the top | `PINK` as `(1., .45, .05)`: belly, beams and some of the hats turn orange. Look at 3.8 s |
| How big the ship is | `R0 = 130.`, metres | `80.`: a much smaller ship with more sky round it. Look at 11.6 s |
| Colours of the hats | `HATS`, five colours | |
| How full the raft is | `_people`: `1.36` and `1.52`, metres between two people | |
| When and how far the circle of light grows | `real_of(b)` | |
| The shape of the ship | `saucer.py`, `_below` and `_above` | One number at a time |
| The way of the camera | `ONE`, `LIFT`, `TWO`: bar, place, what it looks at, angle of view, roll | Move one row by a few metres |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

## Files

| | |
|---|---|
| `mothership_rave.py` | The film: way of ship and camera, beams, people, what happens when |
| `saucer.py` | The painter: ship, beams, clouds, crowd, raft, the tunnel inside |
| `film.json` | Name, song, bars, look and settings |
| `preview.jpg` | The picture above |

## Known limits

- The way of the camera was laid for a ship of 130 metres. With another size it still works, but the lens no longer passes so close to the rim.
- The bars of kicks, claps and melody are typed in for this song.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
- If you publish a picture of the town, name the sources of the map, see the end of the main README.
