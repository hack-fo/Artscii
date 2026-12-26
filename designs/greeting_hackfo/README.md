# greeting_hackfo

A big old computer draws itself in the dark, then the town around it. With the drop it jumps, folds the town over itself, rolls it into a tube and bends it into a ring. At the end it writes a greeting, one letter for every drum: "Happy new year from hack.fo".

![Four stills: the green computer with the voice line on its screen, the pink computer with the town folded up behind it, the town as a golden ring, the finished sign over the harbour](preview.jpg)

## Facts

| | |
|---|---|
| Film | `greeting_happy_new_year_from_hackfo`, 59.8 s (1794 pictures, 1080x1920, 30 a second) |
| Older version | `greeting_happy_new_year_from_hackfo_first_version`, same length, other scenes, the same sign |
| Song | Ninajirachi - Fuck My Computer (Frost Children Remix), from 1:36.3 to 2:36.1, bars 54.95 to 89.1 |
| Tempo | 137 beats a minute, a bar lasts 1.752 s |
| Flight engine | needed, in the kind `sheet` (the first version: `plain`). `setup_engine.py` makes both |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `cyber`: green on black before the drop; then pink, night blue and golden streets |

## What happens when

Seconds of the clip. Everything is in `hackfo.py`: up to 15.8 s in the function `computer_hackfo`, after that in `drop`. The names in the last column are the small functions inside them.

| Seconds | What you see | Where |
|---|---|---|
| 0.0 | Five ticks draw the computer, stroke by stroke. At 1.0 a line appears on its screen: the voice of the song | `Machine.drawing` in `machine.py`, `voice` in `react.py` |
| 1.8 | It stands in a town of green wire. The houses jump in rings on every chord. From 3.6 its screen shows the scene you are looking at | `ring` in `react.py` |
| 5.1 | The streets close into a ball | `s_world` in `engine/xmas/wire.py` |
| 8.2 | Close to the screen. The low drums throw the computer about | `close`, `hop` |
| 10.6 | Into the screen, twelve times. In every screen stands the same computer. Green turns to blue, violet and pink | `Deep` in `react.py` |
| 15.0 | Only the line of the voice | `voice` |
| 15.9 | First drop. The pink computer jumps and lands on every beat, once on its left corner, once on the right one | `stomp`, `shots` |
| 19.4 | The town folds up behind it and over it, a bit more with every swell of the bass | `folded`, `under`, `lifts` |
| 22.9 | A flight through the town rolled into a tube. The computer ahead turns somersaults | `tube`, `rider`, `pilot`, `wake` |
| 28.1 | Four stabs, four pictures | `blink` |
| 29.9 | A piece of the town is a sheet of paper: it curls into a pipe, and the pipe becomes a ring | `dough` |
| 31.6 | Dive to the ring, low over it, through its hole | `dive`, `skim`, `through` |
| 36.9 | Low over it again. The colour changes with the riff: gold, pink, cyan | `skim` |
| 38.6 | Fast round the ring. Every drum sends a wave of houses along it | `whirl`, `lifted` |
| 40.4 | The ring flies apart in slices | `away_`, `lifted` |
| 42.1 | The drums stop. The green computer, alone, with the voice | |
| 43.9 | Second drop, with a crowd at the harbour | `dance`, `party` |
| 47.4 | Lamps fly out of the broken screen and write. 23 letters on 23 drum hits. A block waits where the next letter will be | `hack_sign` in `sign.py` |
| 57.9 | One firework on the last blow, the song fades | `salvo` |

**The first version** has a lighthouse and a church in green wire, a globe, a twisted bar, a mirror ball over the harbour, a tunnel, a cube with the town in it, flames and a crash screen. Its sign is the same, with more fireworks.

## How it is made

**One shape, five numbers.** The town is never rebuilt. Before a point of the town is drawn, it is moved: laid on a circle, on a pipe, or on a ring. `sheet()` in `react.py` says how far: `roll` goes from 0 (flat) to 1 (a closed pipe), `ring` from 0 (straight) to 1 (both ends meet). So the way from a street map to a doughnut is two numbers that grow. All houses, lamps and windows go along by themselves.

**It lands on the beat, it does not start on the beat.** Something that starts to move when the drum is heard looks late. `pound()` calculates the jump backwards: it knows this hit and the next one, and puts the arc in between. Short gaps give low jumps, long gaps give high ones. At the moment of the hit the camera also gets a small push and the ground a ring that runs outwards (`ring()`).

**The screen shows the scene.** The computer has a real picture on its glass. For the endless zoom (`Deep`), the picture on the screen is computed first, with a camera placed exactly so that the screen fills the view at the end of the zoom. When you arrive at the glass, what you see next is what was on it, and the game starts again one level deeper. Four levels are drawn into each other at a time.

**The voice as a line.** `voice()` draws three sine waves on top of each other. How loud the voice is makes them high, how high it sings makes them dense. If nobody sings, the line is straight. Loudness and pitch were measured once and are stored in `engine/heard/`; `ears(s)` reads them.

**The sign.** Every letter is a small picture of 8 rows. Every dot becomes two lamps in the air over the harbour. A lamp knows on which hit it has to be there and starts about a bar earlier. It flies with a formula that is slow at first and fast at the end, so all lamps of a letter arrive together, on the drum. They are real things in the world: the camera goes round them and the water shows them.

**The camera** is a function: bar in, place and direction out. `shots` for example is one swing round the computer, from the ground up over the roofs. Most of these paths are smoothed by taking the average of nine moments round the current one (`np.linspace(-.35, .35, 9)` in `eye`), so there are no corners in them.

**Two moments in one picture.** The world is computed 60 times a second, but the film has 30 pictures. Two moments go into each.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/computer.flac` (or another ending). It has to be the **Frost Children Remix** with 3:17.97, not the original song:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
  ```

  This should say about `197.972`. The first drop is at 1:52.12. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

One picture (the finished sign), then the whole film:

```bash
python render.py picture greeting_happy_new_year_from_hackfo 57s
python render.py film greeting_happy_new_year_from_hackfo
```

The first version:

```bash
python render.py picture greeting_happy_new_year_from_hackfo_first_version 57s
python render.py film greeting_happy_new_year_from_hackfo_first_version
```

Without drawing, only to look for mistakes:

```bash
python tools/dry.py greeting_happy_new_year_from_hackfo
```

## What you can change

Colours are red, green, blue. 1 is full, more glows. After a change draw one picture first. It takes longer than the next ones, because the code is compiled again.

| What | Where | Try |
|---|---|---|
| **Your own name** in the sign | `sign.py`, function `hack_sign`, the list `rows`: text, size, height, colours | `"hack.fo"` → `"my.crew"`. Look at 57 s |
| Colour of one single letter | the line below: `lines[3].tints = {4: ...}`. 3 is the fourth row, 4 the fifth letter (both count from 0) | `{2: ...}` for the dot in "my.crew" |
| Size of the whole sign | `U = 2.52` in `hack_sign`: metres from lamp to lamp | `2.0` |
| How high the computer jumps | `hackfo.py`, `def stomp(b, hits=beats, high=34., ...)`: metres | `70.` Look at 17.2 s |
| Colour of the computer | `hackfo.py`, first line of `drop`: `pink = dict(... edge=(1.25, .20, .70) ...)` | gold: `(1.25, .80, .20)` |
| Colour of its voice, keys and light | `PINK` at the top of `hackfo.py` | |
| The crowd | `CROWD=1., ARMS=.85` in the last scenes | `CROWD=0.` |

**Rules for your own text.**

- The number of letters has to stay the same. Every letter has its drum hit in the list `H` in `hackfo.py` (5 + 7 + 4 + 7 = 23, spaces do not count). For more or fewer letters change `H` as well: `at(85, 0, 2, 4)` means bar 85, sixteenths 0, 2 and 4. If the numbers do not fit, the program stops with an `AssertionError` that shows both.
- Only these letters are there: `H a p y n e w r f o m h c k` and the dot. For another one, add 8 rows of dots to the table `OLD` in `sign.py`. For example an i: `i=".11. .... .11. .11. .11. .11. .11. ....",` (each letter 8 words, `1` is a lamp).
- With a longer line, make its size (second number in `rows`) smaller, so that it stays inside the picture.

## Files

| | |
|---|---|
| `hackfo.py` | The film: all scenes in order, the camera, the greeting |
| `machine.py` | The computer: its boxes, screen and keys, standing, hopping or in the air |
| `react.py` | Tools that turn a sound into a movement: jump, ring in the ground, voice line, screens in screens, the folded sheet |
| `sign.py` | Words made of lamps |
| `film.json` | Names, song, bars, look and settings |
| `older/greeting_hackfo_first_version/hackfo_first.py` | The first version |
| `preview.jpg` | The picture above |

## Known limits

- The film is tied to this one song. Voice, chords and hits are typed in as bars, and the curves in `engine/heard/` exist only for this song and for `comedown`.
- The sign has no capital letters except H, and no digits.
- The town folded, rolled and ringed needs the engine in the kind `sheet`. If you use these scenes in another design, set `"engine": "sheet"` there too.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
