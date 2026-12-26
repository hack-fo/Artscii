# computer_rave

The red and black houses of Tinganes in Tórshavn as a wall of loudspeakers, with a dancing crowd. In the second drop the harbour is one speaker.

![Four stills: houses as loudspeakers in green wire, two houses close up in colour, among the people, the harbour as one speaker](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `computer_rave_v1_tinganes` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | Houses as loudspeakers, a crowd |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`), for the real town behind the houses |
| Look | `warehouse` in `tinganes_rave.py`: red and dark violet houses, pink, cyan, gold |
| Letters | 90 x 96 characters of 12 x 20 pixels |

## Scenes

Seconds of the film. Functions are in `tinganes_rave.py`; `paint` picks one for each bar.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Houses are plugged in one by one, green wire | `s_plug` |
| 1.8 | Over the crowd, each chord throws beams | `s_chords` |
| 8.8 | Eight low drums, eight storeys fall onto the wall | `s_toms` |
| 10.6 | A speaker in a speaker, deeper with every call | `s_names` |
| 15.9 | First drop: blown out, colour, along the wall | `s_drop` |
| 21.8 | A siren from behind. 24.6: cut, among the people | `s_drop` |
| 28.1 | Four stabs, four towers jump | `s_stabs` |
| 29.9, 33.4, 36.9 | One membrane sings the bass line | `s_riff` |
| 31.6, 35.1, 38.6 | Thrown back over the people | `s_people` |
| 40.4 | No drums: wire, people and houses float | `s_float` |
| 43.9 | Second drop: the harbour speaker, 16 houses around | `s_big` |
| 57.9 | Colour goes, houses are unplugged with the syllables | `s_out` |

## Technique

| What | Where | How |
|---|---|---|
| Houses | `stack.py`: `scene`, `_hit` | 270 x 480 rays. Walls, roofs, cones are formulas: cones stay round close up. |
| Membranes | `slam(b)` | Out at once, back too far, quiet. For the wall and the harbour speaker. |
| Rings of pressure | `waves(b, dist, hits)` | From each kick a ring, 150 metres a second. Near people hop first. |
| Speaker in speaker | `level(b)`; `stack.py`: `throat` | Each step looks the same, only smaller. The fraction scales the picture. |
| People | `folk`, `aisle` | Black shapes with a bright rim, far to near. Nobody within 1.9 metres of the lens. |
| Camera | `track`, `calm` | Keys: bar, place, target, angle, roll. Smoothed over a third of a bar. |
| Music | Lists at the top; `ears(s)` | Bars, typed in; loudness of voice and bass from `engine/heard/`. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture computer_rave_v1_tinganes 16.3s
python render.py film computer_rave_v1_tinganes
```

## Change

All in `tinganes_rave.py`. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Houses and light | `CY, PK, GO, RED, TAR = ...` | `RED`, `TAR` are the wood. `RED` as `(.05, .75, .16)`: green houses. Look at 16.3 s |
| Speakers | `BLUE_`, `PINK_` | Of the red houses, of the black houses |
| Crowd | `_people(seed=5, gap=4.1)` | Metres between two people: `8.0` leaves gaps, `3` is packed. Look at 26.8 s |
| Falling storeys | `FALLS` | House (0 to 8) and storey, one pair for each low drum |
| Size of the houses | `SIZE` | Nine values |
| Height of the bass notes | `HIGH` | Five values from 0 to 1 |
| Flight | `GLIDE`, `ROUND`, `AMONG`, `FLOAT`, `RISE80` | Move a key by a few metres |

## Files

| | |
|---|---|
| `tinganes_rave.py` | Houses, people, camera, light, all scenes |
| `stack.py` | Draws houses, quay, giant speaker, people, beams |
| `film.json` | Name, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- The houses are not exact copies. The town behind them is the real map.
- Timed to this song only: syllables and notes are typed in.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
