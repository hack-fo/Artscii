# The songs

The songs are **not** in this repository. They belong to the artists. Buy or download them where the artists offer them, and put them into the folder `songs/` (or into any folder and set `XMAS_SONGS` to it).

Every film is timed to one exact version of a song. This page tells you how to see whether your copy is the right one.

## File names

Only the name before the dot counts. The ending may be `.flac`, `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus` or `.aiff`.

| File | Artist | Title and version | Release | Length of our file | Our file |
|---|---|---|---|---|---|
| `computer.*` | Ninajirachi | Fuck My Computer (Frost Children Remix) | 2025, NLV Records, ISRC QMFME2546626 | 197.972 s (3:17.97) | FLAC, 44.1 kHz, 24 bit, stereo |
| `comedown.*` | Ilya Gadaev, It Alone, safetypleace | If you come down | 2024, STVOL, ISRC RUAGV2406800 | 236.426 s (3:56.43) | FLAC, 44.1 kHz, 24 bit, stereo |
| `bareup.*` | Bare Up | And You Thought (EP "Let You Go", track 4) | 2020, Radar Records, ISRC BEN582001222 | 309.497 s (5:09.50) | FLAC, 44.1 kHz, 24 bit, stereo |
| `guvlangsyne.*` | Shere Kahnn | Guv Lang Syne | on the artist's own pages, 1:46 | 106.372 s (1:46.37) | MP3, 44.1 kHz, stereo |
| `santadan.*` | Dream Scheme | Santadan (Extended Mix) | not found in a public list | 255.086 s (4:15.09) | WAV, 44.1 kHz, 16 bit, stereo |
| `lastchristmas.*` | BLVCK CROWZ | Last Christmas (written by George Michael) | 2022, Future House Cloud, ISRC DEPI82219958 | 211.204 s (3:31.20) | FLAC, 44.1 kHz, 16 bit, stereo |
| `rocking.*` | Brenda Lee | Rocking Round the Christmas Tree (CLIQUES Edit) | not found in a public list | 175.214 s (2:55.21) | Opus in OGG, 48 kHz, stereo |
| `sleighbells.*` | Outline & Accolade | Sleigh Bells | 2018, The Skank Bank, given away for free by them | 264.004 s (4:24.00) | WAV, 44.1 kHz, 16 bit, stereo |

Artist and title are from the tags or the names of the files. The four songs with an ISRC were also looked up by that number: title, artist and length (to the second) fit.

## Is my copy the right one?

1. **Length.** Show it with

   ```bash
   ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
   ```

   No `ffprobe`? `python tools/newsong.py songs/computer.flac` prints the length in its first line.

   A difference of a few hundredths of a second is normal, an MP3 or M4A is often a little longer. A difference of seconds means another version (radio edit, other mix).
2. **The beginning.** In every file bar 0 begins at 0.00 s, with less than a hundredth of a second of silence before it. If your copy has silence at the start, or starts later, cut it so that the first beat is at 0.00. Do not use `tools/newsong.py` for this check: which beat is the first of a bar is a guess there, and it can be some beats off.
3. **The mark.** Go to the time in the last column but one of the next table. The change must be there, not half a second before or after.

## Where the bars are

Bar `b` begins at `b x length of a bar`. All numbers in the code are bars. A bar has four beats.

| File | Beats a minute | Length of a bar | A mark to check | Films use |
|---|---|---|---|---|
| `computer` | 137 | 1.751825 s | bar 64 = 1:52.12, the drop; bar 80 = 2:20.15, the second drop | 1:36.3 to 2:36.1 |
| `comedown` | 134 | 1.791045 s | bar 32 = 0:57.31, the drop; bar 64 = 1:54.63, the beat stops | 0:55.5 to 1:55.4 |
| `bareup` | 175 | 1.371429 s | bar 64 = 1:27.77, the drop; bar 80 = 1:49.71, the second drop | 1:13.7 to 2:13.6 |
| `guvlangsyne` | 176 | 1.363636 s | bar 47 = 1:04.09, the drop; bar 60 = 1:21.82, the second drop | 0:05.5 to 1:46.4 |
| `santadan` | 175 | 1.371429 s | bar 50 = 1:08.57, the full beat and the bass come in | 1:04.1 to 1:54.5, 2:53.8 to 3:42.2 |
| `lastchristmas` | 175 | 1.371429 s | bar 24 = 0:32.91, the deep bass comes in; the drum roll before it starts at 0:31.54 | 0:31.2 to 1:23.1 |
| `rocking` | 174 | 1.379310 s | bar 33 = 0:45.52 and bar 89 = 2:02.76, after a short gap the full beat comes in | 0:39.7 to 1:30.3, 1:58.3 to 2:51.9 |
| `sleighbells` | 175 | 1.371429 s | bar 29 = 0:39.77, the bass comes in and swells | 0:40.8 to 1:41.1 |

Measured on our files: where drums play, the beats lie mostly 0 to 3 thousandths of a second after these times. One picture of a film lasts 33 thousandths.

## Which film uses which song

| File | Films |
|---|---|
| `computer` | computer_trip, computer_flight (two versions), computer_rave, greeting "Happy new year from hack.fo", JÓLABASS (computer) with line-up and loop, short 1 red, short 4 copper |
| `comedown` | comedown_rave, comedown_flight, comedown_trip, greeting "Happy 2027!", JÓLABASS (comedown) with line-up and loop, short 3 snow, short 5 vector |
| `bareup` | bareup_solo, bareup_rave, bareup_trip, short 2 purple (three versions), short 6 mirror sea |
| `guvlangsyne` | midnight_solo, midnight_rave, midnight_trip, and the Christmas films guvlangsyne_solo, _rave, _trip and christmas_greeting_guvlangsyne |
| `santadan`, `lastchristmas`, `rocking`, `sleighbells` | the Christmas films with the same names: _solo, _rave, _trip; and christmas_greeting_lastchristmas, _rocking, _sleighbells |

## If you want another song

The films are written for these songs, bar by bar. With another song the pictures still come, but they do not fit the music.

## Your own films

You may draw the films for yourself with songs you own. To publish a film with a song in it, you need the permission of the people who own the song, or a platform that has it (for example the music library of the app). This repository does not give you any right to the songs.
