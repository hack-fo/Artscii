# Your songs go here

The songs are not part of this repository. Put your own copies into this folder. Only the name before the dot counts; the ending may be `.flac`, `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus` or `.aiff`.

| File | Song |
|---|---|
| `computer.flac` | Ninajirachi - Fuck My Computer (Frost Children Remix) |
| `comedown.flac` | Ilya Gadaev, It Alone, safetypleace - If you come down |
| `bareup.flac` | Bare Up - And You Thought |
| `guvlangsyne.mp3` | Shere Kahnn - Guv Lang Syne |
| `santadan.wav` | Dream Scheme - Santadan (Extended Mix) |
| `lastchristmas.flac` | BLVCK CROWZ - Last Christmas |
| `rocking.ogg` | Brenda Lee - Rocking Round the Christmas Tree (CLIQUES Edit) |
| `sleighbells.wav` | Outline & Accolade - Sleigh Bells |

- You only need the songs of the films you want to draw. `python render.py list` shows which film needs which song.
- The first beat has to be at 0.00 seconds of the file. How to check that, which version is the right one and how long it is: [../docs/SONGS.md](../docs/SONGS.md).
- The songs can also stay in another folder. Say where before you start: `export XMAS_SONGS=/path/to/songs` (Linux, macOS) or `$env:XMAS_SONGS = "C:\path\to\songs"` (Windows PowerShell).
- The first time a song is used it is analysed (about a minute). The result is kept in `cache/`.

Git ignores everything in this folder except this page, so a song cannot be published by mistake.
