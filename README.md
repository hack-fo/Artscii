# artscii

Python code that draws 57 short music videos out of characters: 1080x1920, in time with drum & bass songs. Many fly through a real 3D map of Tórshavn and the Faroe Islands.

![Twelve pictures from the films](docs/overview.jpg)

- Runs on the processor. No graphics card needed.
- The songs are not included: [Songs](#songs).
- The films flash: [Flashing light](#flashing-light).

## Live, in real time

Windows programs of at most 64 KB that draw a show like `bareup_trip` while your own song plays (FLAC, MP3, WAV). Three separate versions, each in its own branch. No installation, no library, all code in the branch; you build it yourself.

| Branch | Written in | Size of the program |
|---|---|---:|
| [`realtime-asm-c`](https://github.com/hack-fo/artscii/tree/realtime-asm-c) | C and assembler | 60,928 bytes. [Recordings](https://github.com/hack-fo/artscii/tree/realtime-asm-c#recordings) |
| [`realtime-csharp`](https://github.com/hack-fo/artscii/tree/realtime-csharp) | C#, no .NET inside | 64,512 bytes. [Recordings](https://github.com/hack-fo/artscii/tree/realtime-csharp#recordings) |
| [`realtime-asm`](https://github.com/hack-fo/artscii/tree/realtime-asm) | assembler only | 5,632 bytes with its own track, 12,288 bytes for your song. [Recordings](https://github.com/hack-fo/artscii/tree/realtime-asm#recordings) |

## The films

Scenes, settings and older versions: README of each design. "Flight engine: needed" means a C++ compiler and one run of `python setup_engine.py`, see [Install](#install).

### New Year's

Flight engine: needed, except for `bareup_solo`, `bareup_rave`, `midnight_solo`, `midnight_rave`, `bareup_trip_first_version`, `midnight_trip_first_version`.

| | Design | Song | Films |
|---|---|---|---|
| <a href="designs/bareup/README.md"><img src="designs/bareup/preview.jpg" width="110" alt="bareup"></a> | **[bareup](designs/bareup/README.md)**<br>Rockets, a mirror ball, a party on the roofs | And You Thought | `bareup_solo` 60 s<br>`bareup_rave` 60 s |
| <a href="designs/bareup_trip/README.md"><img src="designs/bareup_trip/preview.jpg" width="110" alt="bareup_trip"></a> | **[bareup_trip](designs/bareup_trip/README.md)**<br>Solid shapes that swirl in a dark room | And You Thought | `bareup_trip` 60 s<br>and 3 older versions |
| <a href="designs/midnight/README.md"><img src="designs/midnight/preview.jpg" width="110" alt="midnight"></a> | **[midnight](designs/midnight/README.md)**<br>New Year's Eve over the city | Guv Lang Syne | `midnight_solo` 54 s<br>`midnight_rave` 54 s<br>`midnight_trip` 54 s<br>and 1 older version |
| <a href="designs/computer_trip/README.md"><img src="designs/computer_trip/preview.jpg" width="110" alt="computer_trip"></a> | **[computer_trip](designs/computer_trip/README.md)**<br>The ball is the drums, the houses are the notes | Fuck My Computer (Frost Children Remix) | `computer_trip` 60 s |
| <a href="designs/computer_flight/README.md"><img src="designs/computer_flight/preview.jpg" width="110" alt="computer_flight"></a> | **[computer_flight](designs/computer_flight/README.md)**<br>One flight over Tórshavn, until the town folds up | Fuck My Computer (Frost Children Remix) | `computer_flight_v2_steady` 60 s<br>`computer_flight` 60 s |
| <a href="designs/computer_rave/README.md"><img src="designs/computer_rave/preview.jpg" width="110" alt="computer_rave"></a> | **[computer_rave](designs/computer_rave/README.md)**<br>The old houses on Tinganes as loudspeakers | Fuck My Computer (Frost Children Remix) | `computer_rave_v1_tinganes` 60 s |
| <a href="designs/comedown_trip/README.md"><img src="designs/comedown_trip/preview.jpg" width="110" alt="comedown_trip"></a> | **[comedown_trip](designs/comedown_trip/README.md)**<br>One ride through the groove of a giant record | If you come down | `comedown_trip_v2_record_ride` 60 s<br>and 1 older version |
| <a href="designs/comedown_rave/README.md"><img src="designs/comedown_rave/preview.jpg" width="110" alt="comedown_rave"></a> | **[comedown_rave](designs/comedown_rave/README.md)**<br>A mothership over the harbour, its belly a loudspeaker | If you come down | `comedown_rave_v1_mothership` 60 s |
| <a href="designs/comedown_flight/README.md"><img src="designs/comedown_flight/preview.jpg" width="110" alt="comedown_flight"></a> | **[comedown_flight](designs/comedown_flight/README.md)**<br>Tunnel under the sea, wild islands, space | If you come down | `comedown_flight_v1_undersea_to_space` 60 s |
| <a href="designs/greeting_hackfo/README.md"><img src="designs/greeting_hackfo/preview.jpg" width="110" alt="greeting_hackfo"></a> | **[greeting_hackfo](designs/greeting_hackfo/README.md)**<br>A computer draws a town, then writes "Happy new year from hack.fo" | Fuck My Computer (Frost Children Remix) | `greeting_happy_new_year_from_hackfo` 60 s<br>and 1 older version |
| <a href="designs/greeting_happy_2027/README.md"><img src="designs/greeting_happy_2027/preview.jpg" width="110" alt="greeting_happy_2027"></a> | **[greeting_happy_2027](designs/greeting_happy_2027/README.md)**<br>Cliffs that breathe, burst and melt, then "Happy 2027!" | If you come down | `greeting_happy_2027` 60 s<br>and 1 older version |

### JÓLABASS, promos for a rave in Tórshavn

Flight engine: needed for all.

| | Design | Song | Films |
|---|---|---|---|
| <a href="designs/jolabass_computer/README.md"><img src="designs/jolabass_computer/preview.jpg" width="110" alt="jolabass_computer"></a> | **[jolabass_computer](designs/jolabass_computer/README.md)**<br>Big words over `computer_trip`, line-up, loop for a post | Fuck My Computer (Frost Children Remix) | `jolabass_computer` 60 s<br>`jolabass_computer_lineup` 60 s<br>`jolabass_computer_loop_for_post` 32 s<br>and 2 older versions |
| <a href="designs/jolabass_comedown/README.md"><img src="designs/jolabass_comedown/preview.jpg" width="110" alt="jolabass_comedown"></a> | **[jolabass_comedown](designs/jolabass_comedown/README.md)**<br>Big words, the ride through the record, line-up, loop for a post | If you come down | `jolabass_comedown` 60 s<br>`jolabass_comedown_lineup` 60 s<br>`jolabass_comedown_loop_for_post` 29 s |
| <a href="designs/jolabass_short1_arcade_red/README.md"><img src="designs/jolabass_short1_arcade_red/preview.jpg" width="110" alt="jolabass_short1_arcade_red"></a> | **[jolabass_short1_arcade_red](designs/jolabass_short1_arcade_red/README.md)**<br>The town in red blocks, bulbs of an arcade machine | Fuck My Computer (Frost Children Remix) | `jolabass_short1_arcade_red_v1` 18 s |
| <a href="designs/jolabass_short2_nfo_purple/README.md"><img src="designs/jolabass_short2_nfo_purple/preview.jpg" width="110" alt="jolabass_short2_nfo_purple"></a> | **[jolabass_short2_nfo_purple](designs/jolabass_short2_nfo_purple/README.md)**<br>Graffiti letters like the head of an NFO file | And You Thought | `jolabass_short2_nfo_purple_v2_23s` 23 s<br>`jolabass_short2_nfo_purple_v2_loop` 22 s<br>`jolabass_short2_nfo_purple_v1` 15 s |
| <a href="designs/jolabass_short3_snow_violet/README.md"><img src="designs/jolabass_short3_snow_violet/preview.jpg" width="110" alt="jolabass_short3_snow_violet"></a> | **[jolabass_short3_snow_violet](designs/jolabass_short3_snow_violet/README.md)**<br>A quiet glide over the harbour in the snow | If you come down | `jolabass_short3_snow_violet_v1` 16 s |
| <a href="designs/jolabass_short4_copper/README.md"><img src="designs/jolabass_short4_copper/preview.jpg" width="110" alt="jolabass_short4_copper"></a> | **[jolabass_short4_copper](designs/jolabass_short4_copper/README.md)**<br>Every word is a window onto copper bars | Fuck My Computer (Frost Children Remix) | `jolabass_short4_copper_v1` 17 s |
| <a href="designs/jolabass_short5_ascii_vector/README.md"><img src="designs/jolabass_short5_ascii_vector/preview.jpg" width="110" alt="jolabass_short5_ascii_vector"></a> | **[jolabass_short5_ascii_vector](designs/jolabass_short5_ascii_vector/README.md)**<br>Words as solid plates that turn in the wind | If you come down | `jolabass_short5_ascii_vector_v1` 18 s |
| <a href="designs/jolabass_short6_mirror_sea/README.md"><img src="designs/jolabass_short6_mirror_sea/preview.jpg" width="110" alt="jolabass_short6_mirror_sea"></a> | **[jolabass_short6_mirror_sea](designs/jolabass_short6_mirror_sea/README.md)**<br>Names on a wave, and again in the sea | And You Thought | `jolabass_short6_mirror_sea_v1` 15 s |

### Christmas

Flight engine: not needed.

| | Design | Song | Films |
|---|---|---|---|
| <a href="designs/santadan/README.md"><img src="designs/santadan/preview.jpg" width="110" alt="santadan"></a> | **[santadan](designs/santadan/README.md)**<br>A Christmas tree: alone, at a rave, coming apart | Santadan | `santadan_solo` 50 s<br>`santadan_rave` 48 s<br>`santadan_trip` 50 s |
| <a href="designs/lastchristmas/README.md"><img src="designs/lastchristmas/preview.jpg" width="110" alt="lastchristmas"></a> | **[lastchristmas](designs/lastchristmas/README.md)**<br>The tree turns into a beating heart | Last Christmas | `lastchristmas_solo` 48 s<br>`lastchristmas_rave` 48 s<br>`lastchristmas_trip` 48 s |
| <a href="designs/rocking/README.md"><img src="designs/rocking/preview.jpg" width="110" alt="rocking"></a> | **[rocking](designs/rocking/README.md)**<br>Tree, wreath and gingerbread | Rocking Round the Christmas Tree | `rocking_solo` 54 s<br>`rocking_rave` 51 s<br>`rocking_trip` 51 s |
| <a href="designs/sleighbells/README.md"><img src="designs/sleighbells/preview.jpg" width="110" alt="sleighbells"></a> | **[sleighbells](designs/sleighbells/README.md)**<br>A silver tree in the cold | Sleigh Bells | `sleighbells_solo` 59 s<br>`sleighbells_rave` 59 s<br>`sleighbells_trip` 59 s |
| <a href="designs/guvlangsyne/README.md"><img src="designs/guvlangsyne/preview.jpg" width="110" alt="guvlangsyne"></a> | **[guvlangsyne](designs/guvlangsyne/README.md)**<br>A green tree with gold, a star, candles | Guv Lang Syne | `guvlangsyne_solo` 60 s<br>`guvlangsyne_rave` 54 s<br>`guvlangsyne_trip` 54 s |
| <a href="designs/christmas_greeting/README.md"><img src="designs/christmas_greeting/preview.jpg" width="110" alt="christmas_greeting"></a> | **[christmas_greeting](designs/christmas_greeting/README.md)**<br>A greeting with a name you choose | Last Christmas, Rocking Round the Christmas Tree, Sleigh Bells, Guv Lang Syne | `christmas_greeting_lastchristmas` 52 s<br>`christmas_greeting_rocking` 53 s<br>`christmas_greeting_sleighbells` 60 s<br>`christmas_greeting_guvlangsyne` 55 s |

## Requirements

| | |
|---|---|
| System | Linux, Windows 10/11 64-bit, macOS 12 or newer on Apple silicon |
| Python | 3.12, 3.13 or 3.14 |
| Python packages | NumPy, Numba, llvmlite, Pillow, fontTools (`requirements.txt`) |
| ffmpeg | with libx264 |
| C++ compiler | g++ or clang++, only for the flight engine |
| FriBidi | Optional. Without it spacing differs by up to 0.3%, in two Christmas greetings 2.5%. |
| Processor | 64 bit. AVX2 (Intel 2013, AMD 2015 or newer): faster flight engine. On Windows the engine needs it. |
| Memory | 3 GB free, about 1.2 GB more for every further picture drawn at the same time |
| Disk | Install 0.8 GB, `cache/` up to about 2 GB |
| Disk, finished films | 20 to 250 MB each, all 57 about 8.5 GB |
| Free disk to start a film | 1.6 GB, Christmas greetings 3.2 GB |

| System | Tested |
|---|---|
| Linux (Ubuntu 24.04, x86-64), Python 3.13 | From a fresh copy: install, engine, pictures of all 57 films, five whole films with sound, compared with the finished films |
| The same, Python 3.12 and 3.14 | A few pictures |
| Python 3.13 for Windows in Wine 9 on Linux | Pictures of two films, one whole film with sound: like on Linux. Engine compiled on Linux with MinGW g++ |
| Windows Server 2025, macOS 26 on Apple silicon, Ubuntu 24.04 (GitHub's machines), Python 3.13 | [After changes](.github/workflows/test-films.yml): packages, flight engine, pictures of two films, two seconds of film. Pictures of `bareup_trip` like on Linux; `bareup_solo`: some other letters |
| The `winget` and `brew` lines, WSL | Not tested |

## Install

`setup_engine.py` unpacks the map and compiles the flight engine, about a minute. Skip it for films without the flight engine.

### Linux

1. Programs on Debian, Ubuntu:

   ```bash
   sudo apt install git ffmpeg g++ python3-venv
   ```

   Fedora (not tested; its ffmpeg has no libx264, see step 4):

   ```bash
   sudo dnf install git gcc-c++ fribidi python3.13
   ```

   Arch (not tested):

   ```bash
   sudo pacman -S --needed git ffmpeg gcc python
   ```

2. Code:

   ```bash
   git clone --depth 1 https://github.com/hack-fo/artscii
   cd artscii
   ```

3. Python environment. If `python3 --version` is not 3.12, 3.13 or 3.14: `python3.13` in the first line.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

4. Only if ffmpeg with libx264 is missing:

   ```bash
   python -m pip install imageio-ffmpeg==0.8.2
   ```

5. Flight engine, then the list of all films and what they still need:

   ```bash
   python setup_engine.py
   python render.py list
   ```

In every new terminal, in the folder: `source .venv/bin/activate`.

### Windows

**Recommended: WSL**, because the Linux steps are tested on Ubuntu 24.04. In PowerShell as administrator:

```powershell
wsl --install -d Ubuntu-24.04
```

Restart, open "Ubuntu", follow the Linux steps.

**Without WSL**, in PowerShell (the last line is the C++ compiler; Python also from [python.org](https://www.python.org/downloads/windows/)):

```powershell
winget install Git.Git
winget install Python.Python.3.13
winget install Gyan.FFmpeg
winget install BrechtSanders.WinLibs.POSIX.UCRT
```

In a new PowerShell window:

```powershell
git clone --depth 1 https://github.com/hack-fo/artscii
cd artscii
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python setup_engine.py
.venv\Scripts\python render.py list
```

In all commands below: `.venv\Scripts\python` instead of `python`.

### macOS

Apple silicon only: Numba has no packages for Intel Macs. Needs [Homebrew](https://brew.sh).

```bash
xcode-select --install
brew install git ffmpeg fribidi python@3.13
```

Then [Linux](#linux) steps 2, 3 (first line with `python3.13`) and 5.

## Songs

- Put your own copies into `songs/`. File names, exact versions and lengths: [songs/README.md](songs/README.md).
- The films fit only these versions, with the first beat at 0.00 s. How to check: [docs/SONGS.md](docs/SONGS.md#is-my-copy-the-right-one).
- Songs in another folder: `export XMAS_SONGS=/path/to/songs`, in PowerShell `$env:XMAS_SONGS = "C:\path\to\songs"`, in every new terminal.

## Draw

```bash
python render.py                                      # menu
python render.py list                                 # all films
python render.py picture computer_trip 100 850 12.5s  # pictures, by number or time
python render.py test computer_trip                   # two seconds with sound, and the time for the whole film
python render.py film computer_trip                   # whole film with sound
python render.py film jolabass_short4_copper_v1 jolabass_short6_mirror_sea_v1
python render.py film all
```

- Pictures go to `pictures/`. Films go to `films/`: H.264, AAC, 30 pictures a second (Christmas greetings: 60).
- Ctrl+C stops. The same command goes on from there (not with `test` or `--part`).
- A film that is already in `films/` is not drawn again. Move or delete it first.

## Options

| Option | For | |
|---|---|---|
| `--cores 4` | film, test | Pictures drawn at the same time. Default: as many as processor and memory allow. |
| `--part 10-14` | film | Only second 10 to 14: `films/computer_trip_300_420.mp4` (numbers of the pictures) |
| `my_film.mp4` | film | Own file name: `python render.py film lastchristmas_solo my_film.mp4` |
| `--name "Ada"` | [greetings](designs/christmas_greeting/README.md) | Name in the film, up to 24 letters. Default: "Everyone". |
| `--out stills` | picture | Folder for the pictures |
| `--like finished.mp4` | picture | Compares with a finished film, in dB. 30 and more: the same to the eye. |
| `--pair` | picture | With `--like`: saves both side by side. |

| Environment variable | |
|---|---|
| `XMAS_SONGS` | Folder with the songs |
| `XMAS_CACHE` | Folder instead of `cache/` |
| `FFMPEG` | The ffmpeg to use |
| `CXX` | C++ compiler for `setup_engine.py` |

## How long it takes

Measured on 4 cores of a server (x86-64, AVX2) that also ran other programs. On your computer: `python render.py test <film>`.

| Film | Pictures | Minutes |
|---|---:|---:|
| `jolabass_short4_copper_v1` | 513 | 6 |
| `jolabass_short6_mirror_sea_v1` | 448 | 8 |
| `lastchristmas_solo` | 1429 | 20 |
| `computer_trip` | 1794 | 38 (processor time: 15) |

The first picture of a design takes up to 5 minutes: the song is analysed, the code is compiled. Both are kept in `cache/`.

## Flashing light

**Warning:** the films flash with the drums. This can be dangerous for people with photosensitive epilepsy.

- Usual limit: three flashes of the whole picture in any second. Counted in the finished films with `tools/flash.py`: 42 films keep it, 15 reach four in their worst second:
  `bareup_solo`, `bareup_rave`, `bareup_trip`, `bareup_trip_first_version`, `computer_rave_v1_tinganes`, `computer_trip`, `jolabass_computer`, `jolabass_computer_lineup` and the first versions of both, `midnight_trip`, `lastchristmas_trip`, `santadan_trip`, `sleighbells_trip`, `christmas_greeting_sleighbells`.
- This is a count, not a medical test. Bright things that move can add more.
- `render.py` holds back flashes only in films with the flight engine, and measures less exactly than `tools/flash.py`: four in a second are possible. Count before you publish a film:

```bash
python tools/flash.py films/computer_trip.mp4
```

## Troubleshooting

`render.py` and `setup_engine.py` say what is missing and what to do. Other problems:

| Problem | What to do |
|---|---|
| `No matching distribution found for numpy==2.5.5` | Python is too old. Use 3.12, 3.13 or 3.14. |
| `too little memory` | Close other programs, or use `--cores 1`. |
| Pictures do not fit the music | Other version of the song, or silence at its start: [docs/SONGS.md](docs/SONGS.md). |
| A film fails | The full error is in `error.txt`. |
| Something odd after an update; `cache/` too big | Delete `cache/`. It is made again. |

## What is where

| | |
|---|---|
| `render.py`, `setup_engine.py` | Draws the films; prepares the flight engine |
| `designs/` | One folder per design: code, `film.json` (settings), README, preview |
| `engine/xmas/` | Drawing code of all films |
| `engine/drone/` | Flight engine in C++ |
| `engine/films.py` | Finds the films, lists all settings of `film.json` |
| `engine/fonts/` | Fonts |
| `engine/heard/` | Loudness of voice, melody, bass, drums (`computer`, `comedown`), pitch of some sounds (`computer`) |
| `data/` | [Map](data/README.md) of Tórshavn and the Faroe Islands, packed |
| `docs/` | [Making a film](docs/MAKING_A_FILM.md), [reference](docs/REFERENCE.md), [songs](docs/SONGS.md), bar tables |
| `tools/` | Contact sheets, flash counter, sync check, measuring a song. Usage: first lines of each file |
| `songs/`, `films/`, `pictures/`, `work/`, `cache/` | Your songs, and what your computer makes. Git ignores them. |

## Your own design

New film: a folder in `designs/` with `film.json` and a Python file. Example, scenes, camera, own song: [docs/MAKING_A_FILM.md](docs/MAKING_A_FILM.md). All scenes: [docs/REFERENCE.md](docs/REFERENCE.md).

## Credits and licences

- **Code:** MIT, [LICENSE](LICENSE).
- **Map:** Contains information from OpenStreetMap, which is made available under the Open Database License (ODbL) 1.0. © OpenStreetMap contributors, https://www.openstreetmap.org/copyright
- **Terrain:** ArcticDEM, CC BY 4.0. DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685. Full citation: [LICENSES/DATA.md](LICENSES/DATA.md).
- **Fonts:** DejaVu Sans Mono (Bitstream Vera licence), seven fonts under the SIL Open Font License: [LICENSES/fonts](LICENSES/fonts/README.md).
- **Programs and libraries:** [LICENSES/THIRD_PARTY.md](LICENSES/THIRD_PARTY.md).
- **Songs:** belong to the artists. To publish a film with a song you need their permission.

Put this next to every published film or picture that shows the town or the islands:

> Map data © OpenStreetMap contributors, openstreetmap.org/copyright. DEM(s) courtesy of the Polar Geospatial Center.

artscii by hack.fo
