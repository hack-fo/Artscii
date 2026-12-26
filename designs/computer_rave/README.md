# computer_rave

The old red and black houses of Tinganes in Tórshavn stand in the harbour as a wall of loudspeakers. Everything that sounds goes through their cones, and people with paper hats dance in front of them. In the second drop the whole harbour is one giant speaker lying on its back.

![Four stills: houses as loudspeakers in green wire, two houses close up in colour, among the people, the harbour as one speaker](preview.jpg)

## Facts

| | |
|---|---|
| Film | `computer_rave_v1_tinganes`, 59.8 s (1794 pictures, 1080x1920, 30 a second) |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:36.3 to 2:36.1, bars 54.95 to 89.1 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed (`plain`), for the real town in the background |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `warehouse`, a look of its own in `tinganes_rave.py`: red and dark violet houses (the violet ones stand for black tar), pink, cyan, gold |

## What happens when

Seconds of the clip. All functions are in `tinganes_rave.py`. `paint` picks the right one for each bar.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | One house after the other is plugged in, in green wire. The first people appear with the first words | `s_plug` |
| 1.8 | A flight over the crowd. On each chord a house throws beams | `s_chords` |
| 8.8 | Eight low drums, and on each of them another storey falls from the sky. The wall gets towers | `s_toms` |
| 10.6 | Into a speaker, in which there is a speaker, in which there is a speaker. Every call pulls us deeper | `s_names` |
| 15.9 | First drop: we are blown out, and everything has colour. A flight along the wall | `s_drop` |
| 21.8 | A siren, seen from behind the wall. At 24.5 a cut: among the people | `s_drop` |
| 28.1 | Four stabs, four towers jump | `s_stabs` |
| 29.9, 33.4, 36.9 | The bass line: one membrane sings it, right in front of the lens | `s_riff` |
| 31.6, 35.1, 38.6 | Thrown back over the people | `s_people` |
| 40.4 | No drums: wire again, and people and houses float | `s_float` |
| 43.9 | Second drop: the harbour is one speaker, people jump on its membrane, 16 houses stand round it | `s_big` |
| 57.9 | The last ring takes the colour away. The houses lose their plug, a few with every syllable | `s_out` |

## How it is made

**A house is a front, a roof and a cone.** `stack.py` paints by ray casting. For each of 270 x 480 points of the picture a ray is sent into the scene, and it is worked out what it meets first: a wall, a window, the ring of a speaker, the wet ground. For flat walls and round cones this is a short formula. So nothing has to be cut into triangles, and the cone is perfectly round however close the lens gets.

**The membrane is the heart of the film.** `slam(b)` says where it is after a hit: out at once, then back beyond its place, then quiet. All cones, the big speaker and the hats of the people use the same function. That is why everything seems to be moved by the same air.

**Rings of pressure.** From every kick a ring runs over the quay. It has a speed, 150 metres a second in this world. `waves(b, dist, hits)` tells a person how high they hop: the person at 10 metres hops earlier than the one at 60. You see the kick travel through the crowd. This is a cheap trick with a big effect.

**Speaker in speaker in speaker.** Seen along its axis, a cone with a smaller house in its middle looks the same after every step, only smaller. So one step is enough. The program keeps the number of steps as a number with a fraction (`level(b)`), scales the picture with the fraction, and begins again after each whole one. This way you can fall for ever.

**The people** are black shapes with a bright rim and a hat, drawn from the back to the front. Whoever would stand within two metres of the lens is left out, so the camera can fly right through the crowd.

**Two worlds.** Before the drop the same houses are drawn as lines, with the machine's green. A ring that grows from the speakers decides where the coloured version is used.

**The camera** is a track of keys: bar, place, the point it looks at, angle of view, roll. `calm(...)` smooths it over about a third of a bar, so it turns like a crane. There is only one real cut, at 24.5 s. All other changes between scenes happen in a hit.

**The music.** The lists at the top of the file hold the bars of the chords, low drums, calls, kicks, stabs and bass notes. How loud the voice and the bass are comes from measured curves (`ears(s)`). The columns of light on the houses show the spectrum.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

```bash
python render.py picture computer_rave_v1_tinganes 16.3s
python render.py film computer_rave_v1_tinganes
```

## What you can change

In `tinganes_rave.py`. Colours are red, green, blue. 1 is full.

| What | Where | Try |
|---|---|---|
| Colours of houses and light | The line `CY, PK, GO, RED, TAR = ...`. `RED` and `TAR` are the wood of the houses | `(.05, .75, .16)` as `RED`: green houses. Look at 16.3 s |
| Colours of the speakers | `BLUE_, PINK_` | |
| How many people | `_people(seed=5, gap=4.1)`: metres between two of them | `gap=8.0` leaves gaps, 3 is packed. Look at 26.8 s |
| Which storeys fall, and where | `FALLS`: house (0 to 8) and storey | One pair for each of the eight low drums |
| Size of each house | `SIZE`, nine values | |
| How high the bass notes are | `HIGH`, five values from 0 to 1 | |
| The flight | `GLIDE`, `ROUND`, `AMONG`, `FLOAT`, `RISE80` | Move one key by a few metres |
| Size of the letters | `film.json`, add `"letters": 9` | 120 x 128 small characters |

## Files

| | |
|---|---|
| `tinganes_rave.py` | The film: houses, people, camera, light, all scenes in order |
| `stack.py` | The painter: houses that are loudspeakers, the quay, the giant speaker, the people, beams |
| `film.json` | Name, song, bars, look and settings |
| `preview.jpg` | The picture above |

## Known limits

- The houses are not the exact shape of the real ones. Only the town behind them is the real map.
- The rays go to 270 x 480 points, half as fine as the page they are painted into. The letters are much bigger than that, so you do not see it.
- The bars of syllables and notes are typed in for this song. With another song the film does not work.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
