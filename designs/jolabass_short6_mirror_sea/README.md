# jolabass_short6_mirror_sea

Rave promo: purple night over the harbour of Tórshavn, big moon, graffiti words on a long wave; the sea mirrors everything.

![Four stills: GET in front of the moon, JÓLABASS with the date, one name under the title, all names together. All of it is mirrored in the water](preview.jpg)

## Facts

| Film | Length | Part of the song | Shows |
|---|---|---|---|
| `jolabass_short6_mirror_sea_v1` | 14.9 s, 448 pictures | 1:46.97 to 2:01.90, bars 78 to 88.9 | Words on a wave; second drop |

| | |
|---|---|
| Song | Bare Up - And You Thought |
| Tempo | 175 beats a minute, a bar lasts 1.371 s |
| Picture | 1080x1920, 30 a second |
| Flight engine | needed (`plain`) |
| Look | Violet night, pink houses, violet and hot pink letters |
| Letters | No characters: smooth picture, 360 x 640 dots of 3 x 3 pixels |

## Scenes

All in `mirror_sea.py`; `picture(b)` draws bar `b`.

| Seconds | Scene | Function |
|---|---|---|
| 0.3 / 1.0 / 1.7 | **GET**, **READY**, **FOR**; dim moon, few lit windows | `WORDS`, `ride` |
| 2.7 | Drop: **JÓLABASS**, bright moon and windows, big swell | `picture`, `_sea` |
| 3.1 | **26 DECEMBER** | `picture` |
| 3.4 | Small lines in the water, signature | `small`, `sign` |
| 4.9 | Title and date move up | `u`, `big` in `picture` |
| 5.5 / 6.9 / 8.2 / 9.6 / 11.0 | One act each | `SHOW` |
| 11.5 | The water line sinks | `water` |
| 12.3 | All names, row after row | `ALL` |
| 13.6 | The song fades out, the picture does not | `fade` in `film.json` |

## Technique

| What | Where | How |
|---|---|---|
| Wave | `ride`, `GLIDE`, `FAR` | Words on one line, 1240 pixels apart, that moves on. Height: sine of the place. |
| Letters | `_face`, `PLASMA`, `engine/xmas/jola.py` | Marker strokes, no font file. Layers: rim, side, outline, plasma (four sine waves choose the colour). |
| Sea | `_sea` | The rows above the water line, upside down, squeezed 1.3 times, shifted sideways by slow sines. |
| Swell | `push`, `rolled` in `picture` | One in every bar; on the drop more than twice as strong. |
| Town | `_back` | The light of the flight engine is recoloured with `NIGHT`, `ROSE` (red houses), `MOONLIT`. |
| Moon, clouds | `_noise`, `_fbm` | Smoothed random numbers in several sizes. |
| Drums | `KICKS`, `SNARES` | A hit brightens the windows and moves the water more. |

## Needs

- [Requirements](../../README.md#requirements), [install](../../README.md#install) with `python setup_engine.py`.
- `songs/bareup.flac` (or another ending): 5:09.50, second drop at 1:49.71. [Check your copy](../../docs/SONGS.md#is-my-copy-the-right-one).

## Draw

From the main folder:

```bash
python render.py picture jolabass_short6_mirror_sea_v1 0.65s 4.2s 8.9s 13.7s
python render.py film jolabass_short6_mirror_sea_v1
python render.py film jolabass_short6_mirror_sea_v1 --part 8-9    # seconds 8 to 9 only
```

## Change

All in `mirror_sea.py`. Colours: red, green, blue, 0 to 255.

| What | Where | Values |
|---|---|---|
| Name, alone | `SHOW`: text, height, base line, blades (`"l"`, `"r"`, `"lr"`, `""`), delay; then the colour (0 violet, 1 pink) | `("DAGMAR", 405, 1120, "lr", 0.)` → `("THIRD DJ", 405, 1120, "lr", 0.)`. Look at 8.9 s |
| Name, in the list | `ALL`: text, colour | `("DAGMAR", 0)` → `("THIRD DJ", 0)`. Look at 13.7 s |
| GET, READY, FOR | `WORDS` | Text, bar |
| JÓLABASS, date | `picture` | Text |
| Small lines, signature | `small`, `sign` | Any letter of DejaVu Sans Mono; the upper line is nearly full |
| Letter colours | `PLASMA` | Two each for big letters, small letters, the x |
| Town colours | `NIGHT`, `ROSE`, `MOONLIT` | Dark to light |
| Sky, moon | `SKY`, `MOON`; `mx, my, mr` in `picture` | Colours; place and size |
| Size of the dots | `P = 3`; 3, 4, 5, 6 or 8 | `5`: coarse; then also `size=9, rim=2` in the first line of `tag` |
| Distance of the words | `FAR = 1240.` | Pixels |
| Strength of the swell | `push` in `picture` | 1 on the drop, .42 later |
| Camera | `eye` | Bar, place, target, lens |

- Change a name in `SHOW` **and** `ALL`. Wide names get narrower by themselves, the height stays.
- Big letters: A to Z, Ó, 0 to 9, dot, hyphen, small x. Small letters become capitals, other signs give a `KeyError`: add them to `G` in `engine/xmas/jola.py`.
- Number of acts: each row of `SHOW` takes one bar, from bar 82. Also move `87.3`, `86.5`, `87.` in `picture`, `86.35` in `water`, and the length.

## Files

| | |
|---|---|
| `mirror_sea.py` | The whole film |
| `film.json` | Name, song, number of pictures, sound |
| `preview.jpg` | The picture above |

## Limits

- **Flashing light:** the flash counter finds no flash in the finished film. See [Flashing light](../../README.md#flashing-light). After changes, count again: `python tools/flash.py films/jolabass_short6_mirror_sea_v1.mp4`
- Timed to this song only.
- The length is written twice: `B0`, `B1` in `mirror_sea.py`, `"pictures"` in `film.json` (41.14 a bar).
- The places of the names were set by eye: check new names.
- The town is real; size and place of the moon are not.
- `python tools/dry.py` does not check this film: no list of scenes.
- Published films and pictures need the [map credit](../../README.md#credits-and-licences).
