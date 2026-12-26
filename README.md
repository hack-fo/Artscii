# artscii

Code that draws ASCII-art music videos: 1080 x 1920, 30 pictures a second, every picture computed from the song and set in letters. By hack.fo.

**This repository is being filled.** What is here now is the working code of the New Year's and JÓLABASS films. Still to come: one tidy folder with its own README for every design, the Christmas films, the packed map, and install steps that have been tested from a fresh copy. Until then this is code to read, not yet a package to install.

## How a picture is made

1. The song is measured first: beats, bass, drums, drops.
2. For every picture, a 3D scene is computed as light, at a few points for each letter.
3. A letter and a colour are chosen for every little square of the picture, by shape and brightness.
4. ffmpeg joins the finished pictures into a film and adds the song.

It is not real time. A film of one minute is about 1,800 pictures and takes 4 to 12 minutes on 4 processor cores.

## What is here

| Folder | What is in it |
|---|---|
| `clips/common/` | The engine all films share: light, letters, shapes, song analysis |
| `clips/<film>/` | What belongs to one film only |
| `flight_engine/` | The camera flight over Tórshavn and the Faroe Islands (C++), and how the map was made |
| `render.py` | Draws the films, with all processor cores |
| `LICENSES/` | Licences of the fonts |

| Folder in `clips/` | Film |
|---|---|
| `computer_trip`, `computer_rave`, `computer_flight` | Trip, Tinganes as a sound system, calm flight from the lighthouse |
| `comedown_trip`, `comedown_rave`, `comedown_flight` | Ride through the groove of a record, mothership over the town, undersea tunnel to space |
| `bareup_trip` | Living shapes made of small mirrors |
| `greeting_2027`, `greeting_hackfo` | New Year's greetings |
| `jolabass`, `jolabass_comedown_loop` | The long JÓLABASS promos and their loops |
| `short1_red` ... `short6_sea` | The short JÓLABASS promos |

The songs are not included. They belong to the artists.

## Real-time versions

Three separate programs that draw live on the processor, each in its own branch. All three are being written now.

| Branch | Written in |
|---|---|
| [`realtime-asm-c`](../../tree/realtime-asm-c) | Assembler and C |
| [`realtime-csharp`](../../tree/realtime-csharp) | C# |
| [`realtime-asm`](../../tree/realtime-asm) | Assembler only |

## Credits and licences

- Code: MIT, see [LICENSE](LICENSE).
- Map data: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, Open Database License.
- Terrain: ArcticDEM, Polar Geospatial Center.
- Fonts: each has its own licence in `LICENSES/fonts/`.
