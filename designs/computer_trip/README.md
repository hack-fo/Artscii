# computer_trip

Inside the machine: a ball of green wire hits the shore of Tórshavn. The ball plays drums and bass, the houses the notes, the windows the voice.

![Four stills: five green houses grow floor by floor, the mirror ball in the real town, houses in a wheel round the ball, a tunnel bent into a ring](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `computer_trip` | 59.8 s, 1794 pictures | 1:36.3 to 2:36.1, bars 54.95 to 89.1 | A ball, houses, windows play the song |

| | |
|---|---|
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | `machine`: green lines before the drop, then cyan, pink, violet, gold |
| Letters | 90 x 96 characters of 12 x 20 pixels |
| Used by | [jolabass_computer](../jolabass_computer/README.md) borrows the scenes |

## Scenes

Seconds of the film. Functions are in `computer_trip.py`, `s_world` is in `engine/xmas/wire.py`.

| Seconds | Scene | Function |
|---|---|---|
| 0.0 | Every tick draws more lines of a ball | `s_ticks` |
| 1.8 | It hits the shore: a wire town, houses jump | `s_struck` |
| 5.1 | The streets as a circuit, they close into a ball | `s_world` |
| 8.8 | Five houses jump on low drums, grow with calls | `s_stairs` |
| 15.2 | Only the voice, the ball breathes | `s_breath` |
| 15.9 | First drop: a ring of colour, the real town | `s_drop` |
| 19.4 | Old street, gates between wire and real town | `s_race` |
| 22.9 | Houses in rings, one place further each kick | `s_wheel` |
| 28.1 | Four stabs, four places | `s_stabs` |
| 29.9, 33.4, 36.9 | Five bass notes, five houses | `s_riff` |
| 31.6, 35.1, 38.6 | One long chord: a tunnel bent into a ring | `s_long` |
| 40.4 | No drums: green again, a rain of characters | `s_break` |
| 43.9 | Second drop: the town rolls up over us | `s_fold` |
| 47.4 | Inside the rolled-up town; 50.9 gates again | `s_ring`, `s_ringgates` |
| 54.4 | Streets of gold close into a ball | `s_out` |
| 56.1 | Lines of light swap gold and green | `s_lasers` |
| 57.9 | The ball of streets, the last shells | `s_end` |

## Technique

| What | Where | How |
|---|---|---|
| Drums | `computer_drums` in `engine/xmas/songs.py`; `at(...)`, `beats(...)` in the scenes | Bars of the hits, typed in. |
| Voice, bass, melody | `E = ears(s)`, tables in `engine/heard/` | `E("voice", b)` is how loud the voice is at bar `b`. |
| Syllables | `CALLS` and the lists `says` | Bars, typed in. |
| Ball | `hammer(hits, high)` | At the bottom exactly on the hit, in the air between two hits. |
| Bass line | `FLOORS`, `s_riff` | A house shoots up to the height of its note and falls when the next begins. |
| Wire to colour | `s_drop` | The town is computed twice, as wire and real. A growing ring decides which one shows. |
| Rolled-up town | `s_fold`, `bend` | Each point is laid on a shrinking circle before it is projected. |
| Jumps | `PUNCH` | Moves the finished picture, with a strength for each part of the song. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/computer.flac` (or another ending): **Frost Children Remix**, 3:17.97, first drop at 1:52.12. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture computer_trip 10.8s
python render.py film computer_trip
python tools/dry.py computer_trip      # finds mistakes, draws nothing
```

## Change

All in `computer_trip.py`. Colours: red, green, blue; 1 is full, more glows.

| What | Where | Values |
|---|---|---|
| Houses | `COTTAGES`, six colours | White and blue in turn: `(.90, .90, 1.), (.10, .30, .90)`. Look at 27 s |
| Windows | `WINDOWS`, five colours | Only warm: `(1., .74, .22)` five times |
| Ring tunnel | `s_long(..., cols=(PK, VI, CY, BL))`, or the third value where it is called | `(GO, OR, PK, OR)`. Look at 32.4 s |
| Height of the bass notes | `FLOORS` | Where the first note slides up from, then one value for each note |
| Size of the ball | `R0 = 6.5` | Radius in metres, for the scenes at the shore |
| Jumps of the picture | `PUNCH`, `power=.85` | 0 is off |

## Files

| | |
|---|---|
| `computer_trip.py` | All scenes; the last function lists them in order |
| `film.json` | Name, song, bars, look, settings |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the film flashes. See [Flashing light](../../README.md#flashing-light).
- Timed to this song only: syllables and bass notes are typed in.
- `ears(s)` works only with `computer` and `comedown`. For another song: `s.kicks`, `s.snares`, `s.spec`, see [Making a film](../../docs/MAKING_A_FILM.md#hits).
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
