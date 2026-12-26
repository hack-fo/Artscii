# greeting_happy_2027

Few things, long, and each turns into the next: a cliff made of golden slices, a town, a liquid drop, the eighteen Faroe Islands, a mirror ball. The ball throws out the letters of "Happy 2027!" and then lands as the 0.

![Four stills: a golden mountain cut into slices over the water, the town rolled into a small green and gold planet, a liquid golden ball over a ring in the water, the sign Happy 2027 with the mirror ball as its zero](preview.jpg)

## Facts

| | |
|---|---|
| Film | `greeting_happy_2027`, 59.9 s (1797 pictures, 1080x1920, 30 a second) |
| Older version | `greeting_happy_2027_second_version`, same length, more scenes and more fireworks |
| Song | Ilya Gadaev, It Alone, safetypleace - If you come down, from 0:55.5 to 1:55.4, bars 31 to 64.45 |
| Tempo | 134 beats a minute, a bar lasts 1.791 s |
| Flight engine | needed (`plain`) |
| Letters or blocks | letters, 90 x 96 characters of 12 x 20 pixels |
| Colours | `nordic`: gold on violet and black, green for the streets, a violet ball |

## What happens when

Seconds of the clip. `melt.py` holds the first four scenes, `happy2027.py` the last one and the order (the function `comedown_happy2027`, at the end of the file).

| Seconds | What you see | Function |
|---|---|---|
| 0.0 | Five hits push a cliff of Kalsoy out of the sea. Every line of height is a golden plate | `mountain` |
| 1.8 | First drop: the plates fly up. One bar later they fall together again | |
| 5.4 | They fly apart as a screw | |
| 9.0 | They fly apart as a stair | |
| 11.1 | The cliff gets soft. Its lines run down into the sea and out over it. At 15.6 four snares push it into the water | |
| 16.1 | The middle of Tórshavn as green lines, high roofs in gold. On every kick a ring of roofs jumps | `city` |
| 21.6 | The town closes into a small planet. From 30.0 four hits press it into a drop | |
| 30.4 | A golden liquid ball over the water, with spikes on the kicks. For a bar it falls into small balls, later into a ring of balls | `drop` |
| 37.6 | It runs out into eighteen drops, and they become the eighteen islands, seen from above. Twice their slices fly apart. Then they get soft and flow into one drop | `country` |
| 48.4 | The mirror ball comes down in five steps and throws out lamps. From 50.2 they are letters: "Happy", then "2 27!" | `finale` |
| 51.9 | The ball lands: it is the 0 | |
| 55.5, 57.3, 59.1 | Three single fireworks, on the first beat of three bars | |

**The second version** goes through the town, along the cliffs, over the edge, folds the town up, shows the church clock and a party, and has the sign with more fireworks and aurora.

## How it is made

**A mountain is a pile of plates.** `Rock` in `strata.py` takes the real terrain and cuts it at equal heights. Each cut is one plate with its outline. For every plate there is a row of numbers: how high it lies, how thick it is, how far it is turned, pushed or blown up, how bright it is. A scene only changes these rows. "Bursting" is: more space between the rows. "Screw": turn each row a little more than the one below. "Breathing": blow up the rows one after the other, from the bottom to the top, on every kick.

**Out and in belongs to the bar.** `out_and_in(b, a, z)` opens fast after the bar line `a` and closes so that everything lies together again exactly on `z`. You see the thing burst with the drum and slam together on the next one.

**Liquid.** `liquid` in `strata.py` does not know a surface. It only knows for every point in space how far it is to the nearest drop. A ray goes from the camera in steps as long as this distance, until it is at 0 (this is called sphere tracing). Where two drops are about equally far away, the two distances are blended instead of taking the smaller one. That rounds the corner between them, and a bridge grows by itself when they come close. Waves and spikes are added to the distance.

**The town as a height map.** `Town` keeps for every 2-dimensional point how high the roof there is. A scene multiplies this map with rings and swellings. That is why roofs can jump like the bars of an equaliser.

**One shape becomes the next.** Every scene ends as what the next one starts with. The town ends as a ball the size of the drop, the islands end as drops. The change happens on a hit.

**The sign.** The letters are pictures of a font, taken apart into lamps (`cast`). A lamp starts at the ball and lands on the drum hit of its letter. The place of the 0 is left free, and the ball falls into it on the first beat of bar 60.

**The camera** goes slowly round one thing in the middle. `cam` in each scene is a list of keys: bar, angle, distance, height, what it looks at, width of the lens. `keyed` glides between them. It moves far back just before something flies apart, so that everything stays in the picture.

**The town and the islands** are real: the terrain and the houses come from the same maps as in the flight films.

## What it needs

- Install: [requirements](../../README.md#requirements) and [install](../../README.md#install) in the main README, with the step `python setup_engine.py`.
- The song as `songs/comedown.flac` (or another ending). Length 3:56.43:

  ```bash
  ffprobe -v error -show_entries format=duration -of csv=p=0 songs/comedown.flac
  ```

  This should say about `236.426`. The first drop is at 0:57.31. More in [docs/SONGS.md](../../docs/SONGS.md).

## Draw it

All commands from the main folder of the repository.

One picture (the finished sign), then the whole film:

```bash
python render.py picture greeting_happy_2027 57.5s
python render.py film greeting_happy_2027
```

The second version:

```bash
python render.py picture greeting_happy_2027_second_version 57.5s
python render.py film greeting_happy_2027_second_version
```

Without drawing, only to look for mistakes:

```bash
python tools/dry.py greeting_happy_2027
```

## What you can change

Colours are red, green, blue. 1 is full, more glows.

| What | Where | Try |
|---|---|---|
| Colour of cliff, drop and islands | `GOLD` at the top of `strata.py` | rose: `(1., .30, .62)`. Look at 3.7 s |
| When the cliff bursts | `melt.py`, function `mountain`: `burst = [(32., 33.), (34., 35.), (36., 37.)]`, from bar to bar. The places in the code that say `X[0]`, `X[1]`, `X[2]` decide how | |
| How far it bursts | in the same function: `gap = 1.15 * X[0] + 1.25 * X[1] + .80 * X[2] + bounce` | |
| Camera | `cam = keyed([...])` in each scene of `melt.py` | |
| Fireworks | `happy2027.py`, function `finale`, `bangs=[...]`: bar, across, up, size, colours | |
| Crowd | `CROWD=k.get("crowd", 1.)` in `finale` | `CROWD=0.` |
| The first word | `cast("Happy", F1, ...)` in `finale` | it has to have five letters, each has its own drum hit in `H` |

### Another year

The 7 is not taken from the font. It is drawn by hand from two shapes, because the 7 of the font is too narrow for so few lamps. The place is in `happy2027.py`, function `finale`, the line that starts with `seven =`. For **2028** replace this one line with these two:

```python
    oval = lambda y, a, b: ((ux - .5) / a) ** 2 + ((uy - y) / b) ** 2 < 1
    seven = oval(.75, .46, .27) & ~oval(.75, .17, .10) | oval(.26, .52, .30) & ~oval(.27, .20, .12)
```

That is two ovals, each with a hole. For other digits draw your own: `ux` runs from 0 (left) to 1 (right), `uy` from 0 (bottom) to 1 (top), `&` is "and", `|` is "or", `~` is "not". Only the 8 was tried. Do not take the 8 from the font: its holes are smaller than a lamp and close up. Look at it:

```bash
python render.py picture greeting_happy_2027 57.5s
```

## Files

| | |
|---|---|
| `happy2027.py` | The order of the scenes and the finale with the sign. It also still holds scenes of the older version that this film does not use |
| `melt.py` | Mountain, town, drop, islands: what they do and when |
| `strata.py` | The drawing: plates, liquid, town as a height map |
| `film.json` | Names, song, bars, look and settings |
| `older/greeting_happy_2027_second_version/happy2027_second.py` | The second version |
| `preview.jpg` | The picture above |

## Known limits

- The film is tied to this one song: hits and bars are typed in, and the curves in `engine/heard/` exist only for this song and for `computer`.
- The 0 has to be the second digit of the year, because the ball lands there.
- The film flashes. See [Flashing light](../../README.md#flashing-light).
