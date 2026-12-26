# The songs

The songs belong to the artists and are **not** in this repository. Put your own copies into `songs/` or [another folder](../README.md#songs). Every film fits one exact version.

## File names

Only the name before the dot counts. Endings: `.flac`, `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.aiff`, `.aif`.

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

Artist and title are from the tags or names of the files. The four songs with an ISRC were looked up by that number: title, artist and length (to the second) fit.

## Is my copy the right one?

1. **Length:**

   ```bash
   ffprobe -v error -show_entries format=duration -of csv=p=0 songs/computer.flac
   ```

   A few hundredths of a second more or less are normal; MP3 and M4A are often a little longer. Seconds: another version.

   Without `ffprobe`: `python tools/newsong.py songs/computer.flac`. The first line has the length, in tenths of a second.
2. **Beginning:** bar 0 begins at 0.00 s, with less than a hundredth of a second of silence before it. If your copy starts later, cut it. Do not check this with `tools/newsong.py`: it guesses the first beat of a bar, and can be some beats off.
3. **Mark:** listen at the time in the column "Mark" below. The change must be there, not half a second before or after.

## Where the bars are

Bar `b` begins at `b` x length of a bar. A bar has four beats. All numbers in the code are bars.

| File | Beats a minute | Length of a bar | Mark | Films use |
|---|---|---|---|---|
| `computer` | 137 | 1.751825 s | bar 64 = 1:52.12, the drop; bar 80 = 2:20.15, the second drop | 1:36.3 to 2:36.1 |
| `comedown` | 134 | 1.791045 s | bar 32 = 0:57.31, the drop; bar 64 = 1:54.63, the beat stops | 0:55.5 to 1:55.4 |
| `bareup` | 175 | 1.371429 s | bar 64 = 1:27.77, the drop; bar 80 = 1:49.71, the second drop | 1:13.7 to 2:13.6 |
| `guvlangsyne` | 176 | 1.363636 s | bar 47 = 1:04.09, the drop; bar 60 = 1:21.82, the second drop | 0:05.5 to 1:46.4 |
| `santadan` | 175 | 1.371429 s | bar 50 = 1:08.57, full beat and bass come in | 1:04.1 to 1:54.5, 2:53.8 to 3:42.2 |
| `lastchristmas` | 175 | 1.371429 s | bar 23 = 0:31.54, drum roll; bar 24 = 0:32.91, the deep bass comes in | 0:31.2 to 1:23.1 |
| `rocking` | 174 | 1.379310 s | bar 33 = 0:45.52 and bar 89 = 2:02.76, the full beat comes in after a short gap | 0:39.7 to 1:30.3, 1:58.3 to 2:51.9 |
| `sleighbells` | 175 | 1.371429 s | bar 29 = 0:39.77, the bass comes in and swells | 0:40.8 to 1:41.1 |

Measured on our files: where drums play, the beats lie mostly 0 to 3 thousandths of a second after these times. One picture of a film with 30 pictures a second lasts 33 thousandths.

Bar tables: [bareup](bars_bareup.txt), [computer](bars_computer.txt), [comedown](bars_comedown.txt).

## Which film uses which song

See the tables in the [main README](../README.md#the-films), or `python render.py list`.

## Another song, your own films

- With another song the pictures still come, but they do not fit the music. A film for your song: [MAKING_A_FILM.md](MAKING_A_FILM.md#a-song-of-your-own).
- You may draw films for yourself with songs you own. To publish a film with a song you need the permission of its owners, or a platform that has it (for example the music library of the app). This repository gives you no right to the songs.
