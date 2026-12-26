# artscii

Code that draws ASCII-art music videos: 1080 x 1920, 30 pictures a second, every picture computed from the song and set in letters. By hack.fo.

**This repository is still being filled.** The code of all films is here and draws them. Still to come: a detailed README with preview pictures in every design folder, and install steps for Linux, Windows and macOS that have been tested from a fresh copy.

## How a picture is made

1. The song is measured first: beats, bass, drums, drops.
2. For every picture, a 3D scene is computed as light, at a few points for each letter.
3. A letter and a colour are chosen for every little square of the picture, by shape and brightness.
4. ffmpeg joins the finished pictures into a film and adds the song.

It is not real time. A film of one minute is about 1,800 pictures and takes 4 to 12 minutes on 4 processor cores. The real-time versions are in branches of their own, see below.

## Try it (Linux)

You need Python 3.13, ffmpeg and g++, and your own copy of the song of the film. [docs/SONGS.md](docs/SONGS.md) says which song and which version, [songs/README.md](songs/README.md) what the file has to be called.

```bash
python3.13 -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/python setup_engine.py
./venv/bin/python render.py list
./venv/bin/python render.py picture bareup_trip 300
```

`setup_engine.py` runs once, takes a minute or two and is only needed for films that fly over the town. `render.py list` shows every film and what it needs.

## What is here

| Folder | What is in it |
|---|---|
| `designs/` | One folder for every design, with everything that belongs to it alone; earlier versions in `older/` |
| `engine/` | What all films share: light, letters, shapes, song analysis, and the flight engine (C++) |
| `data/` | The map of Tórshavn and the Faroe Islands, packed |
| `docs/` | Songs, bar tables, and a list of all scenes and functions |
| `tools/` | Checks for finished films |
| `render.py` | Draws pictures and films, with all processor cores |

| Folder in `designs/` | Film |
|---|---|
| `bareup_trip`, `bareup` | Rubik's cube, knot and twisting tower; a rocket and a party on the roofs |
| `computer_trip`, `computer_rave`, `computer_flight` | Inside the machine; Tinganes as a sound system; a calm flight from the lighthouse |
| `comedown_trip`, `comedown_rave`, `comedown_flight` | Ride through the groove of a record; a mothership; undersea tunnel to space |
| `midnight` | New Year's over the town |
| `greeting_happy_2027`, `greeting_hackfo` | New Year's greetings |
| `jolabass_computer`, `jolabass_comedown`, `jolabass_short1` to `6` | JÓLABASS promos, long and short |
| `santadan`, `lastchristmas`, `rocking`, `sleighbells`, `guvlangsyne` | The Christmas films, three for each song |
| `christmas_greeting` | A Christmas greeting with a name of your choice |

The songs are not included. They belong to the artists.

## Real-time versions

Three separate programs that draw live on the processor, each in its own branch. All three are being written now.

| Branch | Written in |
|---|---|
| [`realtime-asm-c`](../../tree/realtime-asm-c) | Assembler and C |
| [`realtime-csharp`](../../tree/realtime-csharp) | C#, without the .NET library |
| [`realtime-asm`](../../tree/realtime-asm) | Assembler only |

## Credits and licences

- Code: MIT, see [LICENSE](LICENSE).
- Map: contains information from OpenStreetMap, which is made available under the Open Database License (ODbL) 1.0. © OpenStreetMap contributors, https://www.openstreetmap.org/copyright
- Terrain: DEMs provided by the Polar Geospatial Center (ArcticDEM, CC BY 4.0). All details: [LICENSES/DATA.md](LICENSES/DATA.md).
- Fonts: each has its own licence in [LICENSES/fonts](LICENSES/fonts/README.md).
