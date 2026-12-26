# artscii

Music videos made of characters. Python code draws every picture of 57 short films (1080x1920, upright, for a phone) in time with drum & bass songs. Many of them fly through a real 3D map of Tórshavn and the Faroe Islands.

![Twelve pictures from the films](docs/overview.jpg)

- One command draws a single picture or a whole film. The processor does the work, no graphics card is needed.
- The songs are not included. You need your own copies, see [Songs](#songs).
- The films flash. See [Flashing light](#flashing-light) before you show them to people.

[The films](#the-films) · [Requirements](#requirements) · [Install](#install) · [Songs](#songs) · [Draw](#draw) · [Options](#options) · [How long it takes](#how-long-it-takes) · [Troubleshooting](#troubleshooting) · [What is where](#what-is-where) · [Your own design](#your-own-design) · [Credits and licences](#credits-and-licences)

## The films

Every design has its own folder with its code and a README. Older versions of a film are listed in the README of its folder.

### New Year's

| | Design | Song | Films | Engine |
|---|---|---|---|---|
| <a href="designs/bareup/README.md"><img src="designs/bareup/preview.jpg" width="110" alt="bareup"></a> | **[bareup](designs/bareup/README.md)**<br>Rockets, a mirror ball and a party on the roofs | And You Thought | `bareup_solo` 60 s<br>`bareup_rave` 60 s | no |
| <a href="designs/bareup_trip/README.md"><img src="designs/bareup_trip/preview.jpg" width="110" alt="bareup_trip"></a> | **[bareup_trip](designs/bareup_trip/README.md)**<br>Solid shapes that swirl in a room with depth | And You Thought | `bareup_trip` 60 s<br>and 3 older versions | yes |
| <a href="designs/midnight/README.md"><img src="designs/midnight/preview.jpg" width="110" alt="midnight"></a> | **[midnight](designs/midnight/README.md)**<br>New Year's Eve over the city | Guv Lang Syne | `midnight_solo` 54 s<br>`midnight_rave` 54 s<br>`midnight_trip` 54 s<br>and 1 older version | only `midnight_trip` |
| <a href="designs/computer_trip/README.md"><img src="designs/computer_trip/preview.jpg" width="110" alt="computer_trip"></a> | **[computer_trip](designs/computer_trip/README.md)**<br>Inside the machine: the ball is the drums, the houses are the notes | Fuck My Computer (Frost Children Remix) | `computer_trip` 60 s | yes |
| <a href="designs/computer_flight/README.md"><img src="designs/computer_flight/preview.jpg" width="110" alt="computer_flight"></a> | **[computer_flight](designs/computer_flight/README.md)**<br>One long flight over Tórshavn, until the town folds up | Fuck My Computer (Frost Children Remix) | `computer_flight_v2_steady` 60 s<br>`computer_flight` 60 s | yes |
| <a href="designs/computer_rave/README.md"><img src="designs/computer_rave/preview.jpg" width="110" alt="computer_rave"></a> | **[computer_rave](designs/computer_rave/README.md)**<br>The old houses on Tinganes are a wall of loudspeakers | Fuck My Computer (Frost Children Remix) | `computer_rave_v1_tinganes` 60 s | yes |
| <a href="designs/comedown_trip/README.md"><img src="designs/comedown_trip/preview.jpg" width="110" alt="comedown_trip"></a> | **[comedown_trip](designs/comedown_trip/README.md)**<br>One ride through the groove of a giant record | If you come down | `comedown_trip_v2_record_ride` 60 s<br>and 1 older version | yes |
| <a href="designs/comedown_rave/README.md"><img src="designs/comedown_rave/preview.jpg" width="110" alt="comedown_rave"></a> | **[comedown_rave](designs/comedown_rave/README.md)**<br>A mothership over the harbour, its belly is a loudspeaker | If you come down | `comedown_rave_v1_mothership` 60 s | yes |
| <a href="designs/comedown_flight/README.md"><img src="designs/comedown_flight/preview.jpg" width="110" alt="comedown_flight"></a> | **[comedown_flight](designs/comedown_flight/README.md)**<br>Through the tunnel under the sea, over the wild islands, into space | If you come down | `comedown_flight_v1_undersea_to_space` 60 s | yes |
| <a href="designs/greeting_hackfo/README.md"><img src="designs/greeting_hackfo/preview.jpg" width="110" alt="greeting_hackfo"></a> | **[greeting_hackfo](designs/greeting_hackfo/README.md)**<br>A computer draws itself and a town, then writes "Happy new year from hack.fo" | Fuck My Computer (Frost Children Remix) | `greeting_happy_new_year_from_hackfo` 60 s<br>and 1 older version | yes |
| <a href="designs/greeting_happy_2027/README.md"><img src="designs/greeting_happy_2027/preview.jpg" width="110" alt="greeting_happy_2027"></a> | **[greeting_happy_2027](designs/greeting_happy_2027/README.md)**<br>Cliffs that breathe, burst and melt, then "Happy 2027!" | If you come down | `greeting_happy_2027` 60 s<br>and 1 older version | yes |

### JÓLABASS, promos for a rave in Tórshavn

| | Design | Song | Films | Engine |
|---|---|---|---|---|
| <a href="designs/jolabass_computer/README.md"><img src="designs/jolabass_computer/preview.jpg" width="110" alt="jolabass_computer"></a> | **[jolabass_computer](designs/jolabass_computer/README.md)**<br>Big words over computer_trip, line-up, loop for a post | Fuck My Computer (Frost Children Remix) | `jolabass_computer` 60 s<br>`jolabass_computer_lineup` 60 s<br>`jolabass_computer_loop_for_post` 32 s<br>and 2 older versions | yes |
| <a href="designs/jolabass_comedown/README.md"><img src="designs/jolabass_comedown/preview.jpg" width="110" alt="jolabass_comedown"></a> | **[jolabass_comedown](designs/jolabass_comedown/README.md)**<br>Big words and the ride through the record, line-up, loop for a post | If you come down | `jolabass_comedown` 60 s<br>`jolabass_comedown_lineup` 60 s<br>`jolabass_comedown_loop_for_post` 29 s | yes |
| <a href="designs/jolabass_short1_arcade_red/README.md"><img src="designs/jolabass_short1_arcade_red/preview.jpg" width="110" alt="jolabass_short1_arcade_red"></a> | **[jolabass_short1_arcade_red](designs/jolabass_short1_arcade_red/README.md)**<br>The town in red blocks behind the bulbs of an arcade machine | Fuck My Computer (Frost Children Remix) | `jolabass_short1_arcade_red_v1` 18 s | yes |
| <a href="designs/jolabass_short2_nfo_purple/README.md"><img src="designs/jolabass_short2_nfo_purple/preview.jpg" width="110" alt="jolabass_short2_nfo_purple"></a> | **[jolabass_short2_nfo_purple](designs/jolabass_short2_nfo_purple/README.md)**<br>Graffiti letters like the head of an NFO file | And You Thought | `jolabass_short2_nfo_purple_v2_23s` 23 s<br>`jolabass_short2_nfo_purple_v2_loop` 22 s<br>`jolabass_short2_nfo_purple_v1` 15 s | yes |
| <a href="designs/jolabass_short3_snow_violet/README.md"><img src="designs/jolabass_short3_snow_violet/preview.jpg" width="110" alt="jolabass_short3_snow_violet"></a> | **[jolabass_short3_snow_violet](designs/jolabass_short3_snow_violet/README.md)**<br>A quiet glide over the harbour in the snow | If you come down | `jolabass_short3_snow_violet_v1` 16 s | yes |
| <a href="designs/jolabass_short4_copper/README.md"><img src="designs/jolabass_short4_copper/preview.jpg" width="110" alt="jolabass_short4_copper"></a> | **[jolabass_short4_copper](designs/jolabass_short4_copper/README.md)**<br>Every word is a window onto copper bars | Fuck My Computer (Frost Children Remix) | `jolabass_short4_copper_v1` 17 s | yes |
| <a href="designs/jolabass_short5_ascii_vector/README.md"><img src="designs/jolabass_short5_ascii_vector/preview.jpg" width="110" alt="jolabass_short5_ascii_vector"></a> | **[jolabass_short5_ascii_vector](designs/jolabass_short5_ascii_vector/README.md)**<br>Words as solid plates that turn in the wind | If you come down | `jolabass_short5_ascii_vector_v1` 18 s | yes |
| <a href="designs/jolabass_short6_mirror_sea/README.md"><img src="designs/jolabass_short6_mirror_sea/preview.jpg" width="110" alt="jolabass_short6_mirror_sea"></a> | **[jolabass_short6_mirror_sea](designs/jolabass_short6_mirror_sea/README.md)**<br>Names on a wave, and again in the sea | And You Thought | `jolabass_short6_mirror_sea_v1` 15 s | yes |

### Christmas

| | Design | Song | Films | Engine |
|---|---|---|---|---|
| <a href="designs/santadan/README.md"><img src="designs/santadan/preview.jpg" width="110" alt="santadan"></a> | **[santadan](designs/santadan/README.md)**<br>A Christmas tree: alone, at a rave, and coming apart | Santadan | `santadan_solo` 50 s<br>`santadan_rave` 48 s<br>`santadan_trip` 50 s | no |
| <a href="designs/lastchristmas/README.md"><img src="designs/lastchristmas/preview.jpg" width="110" alt="lastchristmas"></a> | **[lastchristmas](designs/lastchristmas/README.md)**<br>The tree turns into a beating heart | Last Christmas | `lastchristmas_solo` 48 s<br>`lastchristmas_rave` 48 s<br>`lastchristmas_trip` 48 s | no |
| <a href="designs/rocking/README.md"><img src="designs/rocking/preview.jpg" width="110" alt="rocking"></a> | **[rocking](designs/rocking/README.md)**<br>Tree, wreath and gingerbread | Rocking Round the Christmas Tree | `rocking_solo` 54 s<br>`rocking_rave` 51 s<br>`rocking_trip` 51 s | no |
| <a href="designs/sleighbells/README.md"><img src="designs/sleighbells/preview.jpg" width="110" alt="sleighbells"></a> | **[sleighbells](designs/sleighbells/README.md)**<br>A silver tree in the cold | Sleigh Bells | `sleighbells_solo` 59 s<br>`sleighbells_rave` 59 s<br>`sleighbells_trip` 59 s | no |
| <a href="designs/guvlangsyne/README.md"><img src="designs/guvlangsyne/preview.jpg" width="110" alt="guvlangsyne"></a> | **[guvlangsyne](designs/guvlangsyne/README.md)**<br>A green tree with gold, a star and a lot of light | Guv Lang Syne | `guvlangsyne_solo` 60 s<br>`guvlangsyne_rave` 54 s<br>`guvlangsyne_trip` 54 s | no |
| <a href="designs/christmas_greeting/README.md"><img src="designs/christmas_greeting/preview.jpg" width="110" alt="christmas_greeting"></a> | **[christmas_greeting](designs/christmas_greeting/README.md)**<br>A greeting with a name you choose, four songs | Last Christmas, Rocking Round the Christmas Tree, Sleigh Bells, Guv Lang Syne | `christmas_greeting_lastchristmas` 52 s<br>`christmas_greeting_rocking` 53 s<br>`christmas_greeting_sleighbells` 60 s<br>`christmas_greeting_guvlangsyne` 55 s | no |

"Engine" says whether you need the flight engine, that is a C++ compiler and one run of `python setup_engine.py`.

## Requirements

| | |
|---|---|
| System | Linux (tested), Windows 10/11 64-bit, macOS 12 or newer on Apple silicon |
| Python | 3.12, 3.13 or 3.14. Not 3.11 or older. |
| Python packages | NumPy, Numba, llvmlite, Pillow, fontTools: `pip` installs them from `requirements.txt` |
| ffmpeg | with libx264. Reads the songs and writes the films. |
| C++ compiler | g++ or clang++. Only for the flight engine. |
| FriBidi | Optional. Without it the spacing of words is slightly different: up to 0.3% in the films, up to 2.5% in two of the Christmas greetings. |
| Processor | 64 bit. More cores draw faster. With AVX2 (Intel since 2013, AMD since 2015) the flight engine is faster, but it also works without. |
| Memory | 3 GB free. Every further picture that is drawn at the same time takes about 1.2 GB more; `render.py` draws fewer at once if memory is short. |
| Disk | 1 GB to install (code 0.1 GB, Python packages 0.3 GB, unpacked map 0.3 GB, first cache 0.1 GB). The cache grows to about 2 GB if you draw all films. A film has 20 to 250 MB, all 57 together about 8.5 GB. To start a film, 1.6 GB have to be free (3.2 GB for a Christmas greeting). |

What was tested:

| System | State |
|---|---|
| Linux (Ubuntu 24.04, x86-64) | Tested from a fresh copy: install, engine, pictures of all 57 films and five whole films with sound, compared with the finished films. Python 3.13; a few pictures also with 3.12 and 3.14. |
| Windows | Not tested on a real Windows PC. In Wine 9 on Linux, with Python 3.13 for Windows: pictures of two films and one whole film with sound came out like on Linux. The engine for that was compiled on Linux with MinGW g++; the install steps below and compiling on Windows were not tested. |
| macOS | Not tested. |

## Install

### Linux

1. Install the programs.

   Debian, Ubuntu:

   ```bash
   sudo apt install git ffmpeg g++ python3-venv
   ```

   Fedora (not tested). The ffmpeg of Fedora itself has no libx264, so ffmpeg comes with `pip` in step 3:

   ```bash
   sudo dnf install git gcc-c++ fribidi python3.13
   ```

   Arch (not tested):

   ```bash
   sudo pacman -S --needed git ffmpeg gcc python
   ```

2. Get the code.

   ```bash
   git clone https://github.com/hack-fo/artscii
   cd artscii
   ```

3. Make an environment for Python and install the packages. `python3 --version` has to say 3.12, 3.13 or 3.14; if not, use for example `python3.13` in the first line.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

   If you have no ffmpeg with libx264, this brings one along:

   ```bash
   python -m pip install imageio-ffmpeg==0.8.2
   ```

4. Make the flight engine ready. This unpacks the map and compiles the engine, about a minute. Films marked "no" in the table above do not need it.

   ```bash
   python setup_engine.py
   ```

5. See what is there and what is missing.

   ```bash
   python render.py list
   ```

In a new terminal, go to the folder and type `source .venv/bin/activate` again before you use it.

### Windows

None of the commands in this section was run on a real Windows PC.

**Recommended: Linux inside Windows (WSL)**, because the Linux steps were tested on Ubuntu 24.04. Open PowerShell as administrator, install it, restart the computer, open "Ubuntu" and follow the Linux steps for Ubuntu:

```powershell
wsl --install -d Ubuntu-24.04
```

**Without WSL**, in PowerShell:

```powershell
winget install Git.Git
winget install Python.Python.3.13
winget install Gyan.FFmpeg
winget install BrechtSanders.WinLibs.POSIX.UCRT
```

The last one is the C++ compiler, only for the flight engine. Close PowerShell and open a new window, then:

```powershell
git clone https://github.com/hack-fo/artscii
cd artscii
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python setup_engine.py
.venv\Scripts\python render.py list
```

Everywhere below, write `.venv\Scripts\python` instead of `python`. Python can also come from [python.org](https://www.python.org/downloads/windows/).

### macOS

Not tested. Only for Apple silicon (M1 and newer): Numba has no packages for Intel Macs any more. You need [Homebrew](https://brew.sh).

```bash
xcode-select --install
brew install git ffmpeg fribidi python@3.13
git clone https://github.com/hack-fo/artscii
cd artscii
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_engine.py
python render.py list
```

## Songs

The songs belong to the artists and are not in this repository. Get your own copies and put them into `songs/`. Only the name before the dot counts; the ending may be `.flac`, `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus` or `.aiff`.

| File | Song | Length |
|---|---|---|
| `computer` | Ninajirachi - Fuck My Computer (Frost Children Remix) | 3:17.97 |
| `comedown` | Ilya Gadaev, It Alone, safetypleace - If you come down | 3:56.43 |
| `bareup` | Bare Up - And You Thought | 5:09.50 |
| `guvlangsyne` | Shere Kahnn - Guv Lang Syne | 1:46.37 |
| `santadan` | Dream Scheme - Santadan (Extended Mix) | 4:15.09 |
| `lastchristmas` | BLVCK CROWZ - Last Christmas | 3:31.20 |
| `rocking` | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit) | 2:55.21 |
| `sleighbells` | Outline & Accolade - Sleigh Bells | 4:24.00 |

You only need the songs of the films you want to draw.

**Is it the right version?** The films are timed to these exact versions. Look at the length:

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
```

No `ffprobe`? `python tools/newsong.py songs/computer.flac` prints the length in its first line.

A few hundredths of a second more or less are fine. If it is seconds, you have another version. The first beat has to be at 0.00 s. More checks and the tempo of every song: [docs/SONGS.md](docs/SONGS.md).

The songs can stay in another folder. Say where, in every new terminal:

```bash
export XMAS_SONGS=/path/to/songs
```

```powershell
$env:XMAS_SONGS = "C:\path\to\songs"
```

## Draw

**Pictures**, by number or by time. They go to `pictures/`:

```bash
python render.py picture computer_trip 100 850 12.5s
```

**A test**: two seconds of a film with sound, and an estimate of how long the whole film takes on your computer:

```bash
python render.py test computer_trip
```

The two seconds go to `films/computer_trip_717_777.mp4`. The numbers are pictures, not seconds. You can delete the file.

**A film**, with sound. It goes to `films/computer_trip.mp4`:

```bash
python render.py film computer_trip
```

Ctrl+C stops it. The same command goes on from there. A film that is there already is not drawn again; move or delete it first.

**Several films, or all of them:**

```bash
python render.py film jolabass_short4_copper_v1 jolabass_short6_mirror_sea_v1
python render.py film all
```

**A menu** for all of this:

```bash
python render.py
```

The finished films are H.264 with AAC sound, 30 pictures a second (the Christmas greetings: 60).

## Options

| Option | For | What it does |
|---|---|---|
| `--cores 4` | film, test | How many pictures are drawn at the same time. Without it: as many as processor and memory allow. |
| `--part 10-14` | film | Only from second 10 to second 14. The numbers in the file name are pictures, not seconds: `films/computer_trip_300_420.mp4`. |
| `my_film.mp4` | film | A file name of your own, after the name of one film: `python render.py film lastchristmas_solo my_film.mp4` |
| `--name "Ada"` | greetings | The name in a film of [christmas_greeting](designs/christmas_greeting/README.md), up to 24 letters. Without it: "Everyone". |
| `--out stills` | picture | The folder for the pictures. |
| `--like finished.mp4` | picture | Compares the picture with a finished film, in dB. 30 and more: the same to the eye. |
| `--pair` | picture | With `--like`: also saves both next to each other. |

| Environment variable | What it does |
|---|---|
| `XMAS_SONGS` | The folder with the songs. |
| `XMAS_CACHE` | The folder for what was worked out once. Without it: `cache/`. |
| `FFMPEG` | The ffmpeg to use. |
| `CXX` | The C++ compiler for `setup_engine.py`. |

## How long it takes

Measured from a fresh copy on 4 cores of a server (x86-64 with AVX2). Other programs were using the same cores, so a free computer with 4 cores is faster. `python render.py test <film>` tells you the time on yours.

| Film | Pictures | Minutes |
|---|---:|---:|
| `jolabass_short4_copper_v1` | 513 | 6 |
| `jolabass_short6_mirror_sea_v1` | 448 | 8 |
| `lastchristmas_solo` | 1429 | 20 |
| `computer_trip` | 1794 | 38 (15 minutes of processor time, all cores added up) |

The first picture of a design takes up to 5 minutes, because the song is analysed and the code is compiled. The results are kept in `cache/`. If you change a lot, `cache/` grows. You can delete it at any time; it is made again.

## Flashing light

The films flash with the drums. This can be dangerous for people with photosensitive epilepsy. `tools/flash.py` counted the finished films: never more than three flashes of the whole picture in one second. That is a count, not a medical test. Bright things that move can add more.

For most films `render.py` keeps that limit by itself. These are drawn without it, so count again if you change them: `bareup_solo`, `bareup_rave`, `bareup_trip_first_version`, `midnight_solo`, `midnight_rave`, `midnight_trip_first_version` and all Christmas films. To count:

```bash
python tools/flash.py films/computer_trip.mp4
```

## Troubleshooting

| What you see | What to do |
|---|---|
| `The song "computer" is missing` | Put the song where the message says, or set `XMAS_SONGS`. |
| `This film flies over the town, and the flight engine is not ready` | `python setup_engine.py` |
| `The program ffmpeg was not found`, `it was made without libx264` | `python -m pip install imageio-ffmpeg==0.8.2` |
| `No C++ compiler was found` | Install g++ or clang++, see [Install](#install). |
| `The Python package numpy is missing` | Switch the environment on (`source .venv/bin/activate`), or run `python -m pip install -r requirements.txt`. |
| `No matching distribution found for numpy==2.5.5` | Your Python is too old. Use 3.12, 3.13 or 3.14. |
| `There is no film "..."` | `python render.py list` shows all names. |
| It stops with "too little memory" | Close other programs, or use `--cores 1`. |
| The pictures do not fit the music | Another version of the song, or silence at its start: [docs/SONGS.md](docs/SONGS.md). |
| The first picture takes minutes | Normal: the song is analysed and the code is compiled. The next one is faster. |
| A film fails | The full error is in `error.txt`. |
| Something odd after an update | Delete `cache/`. It is made again. |

## What is where

| | |
|---|---|
| `render.py` | Draws pictures and films. |
| `setup_engine.py` | Unpacks the map and compiles the flight engine. |
| `designs/` | One folder per design: its code, `film.json` with the settings, README, preview. |
| `engine/xmas/` | The drawing code all films share. |
| `engine/drone/` | The flight engine in C++. |
| `engine/films.py` | Finds the films, explains all settings of `film.json`. |
| `engine/fonts/`, `engine/heard/` | Fonts; how loud voice, drums and bass are, measured in two songs, and the pitch of a few short sounds in one of them. |
| `data/` | The map of Tórshavn and the Faroe Islands, packed. |
| `docs/` | [Making a film](docs/MAKING_A_FILM.md), [reference](docs/REFERENCE.md), [songs](docs/SONGS.md), bar tables. |
| `tools/` | Contact sheets, flash counter, sync check, measuring a new song. Each file explains itself in its first lines. |
| `songs/` | Your songs. Git ignores them. |
| `films/`, `pictures/`, `work/`, `cache/` | Made on your computer. Git ignores them. |

## Your own design

A folder in `designs/` with a `film.json` and a Python file is a new film; `render.py` finds it by itself. A complete small example, the way the camera and the scenes work, and how to use a song of your own: [docs/MAKING_A_FILM.md](docs/MAKING_A_FILM.md). All scenes: [docs/REFERENCE.md](docs/REFERENCE.md).

## Credits and licences

- **Code:** MIT, see [LICENSE](LICENSE).
- **Map:** Contains information from OpenStreetMap, which is made available under the Open Database License (ODbL) 1.0. © OpenStreetMap contributors, https://www.openstreetmap.org/copyright
- **Terrain:** ArcticDEM, CC BY 4.0. DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685. Full citation: [LICENSES/DATA.md](LICENSES/DATA.md).
- **Fonts:** DejaVu Sans Mono (Bitstream Vera licence) and seven fonts under the SIL Open Font License: [LICENSES/fonts](LICENSES/fonts/README.md).
- **Programs and libraries:** [LICENSES/THIRD_PARTY.md](LICENSES/THIRD_PARTY.md).
- **Songs:** belong to the artists and are not included. To publish a film with a song you need their permission.

If you publish a film or picture that shows the town or the islands, put this next to it:

> Map data © OpenStreetMap contributors, openstreetmap.org/copyright. DEM(s) courtesy of the Polar Geospatial Center.

artscii by [hack.fo](https://hack.fo)
