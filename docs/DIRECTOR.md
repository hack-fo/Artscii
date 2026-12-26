# How a song gets its show

`src/director.c` makes the show for a song from what `src/listen.c` heard in it ([LISTEN.md](LISTEN.md)). It uses the scenes of the built-in show.
The built-in track plays the plan of `src/show.c` as it was composed.

| In | Out |
|---|---|
| parts, how strong, high point, beats, bars, how sure | the plan: scene, first bar, how many bars, colours (`Act`, as in `show.c`) |
| loudness every 10 ms | speed of every scene (`act_time`), light at the beginning and end (`engine_light`) |
| kick, snare, highs every 10 ms | list of strokes for `stage_drums()` in `stage.c` |
| song number, from the loudness of the song | which of the fitting scenes, which colours |

Same file, same show, on any number of cores. At another rate of the sound card: the same scenes and colours, movements up to a few ms apart.

## Three ways, by how sure the bars are

| | Scenes change | Scenes move | Strokes | Cube | Tunnel |
|---|---|---|---|---|---|
| bars and parts | on the first bar of a part | bar by bar | hard and soft, on sixteenths | yes | yes |
| beat only | on the beat next to the greatest change of loudness, 2 s around the border at most | beat by beat | hard and soft, where they are heard | no | yes |
| no beat | at the greatest change of loudness; out of the dark and back into it | slowly, on a guessed count | all soft | no | no |

No part found, or under about two seconds: the composed plan.

## 1. Where it changes

All ways through the borders of the parts are weighed; the best sum wins.

| | Worth |
|---|---|
| border of a part | 4.5 x change of loudness (0..1), less .35 |
| .. with a drop | + .8 |
| .. of the high point | + 2 |
| 8, 16, 24 .. bars inside a part | -.6 |
| length of an act | -1.3 (x + 1/x - 2), x = seconds / 20 when loud, / 30 when quiet |
| more than 16 bars after the high point, if the cube can play | -6 |
| under 8 s | never |

## 2. Which scene

| Act | When |
|---|---|
| strong | begins with a drop, or more than .8 of the strongest act |
| build | before an act with a drop |
| middle | more than .5 of the strongest act |
| calm | else |

Points, 0 to 9, times .35:

| Scene | Calm | Middle | Build | Strong |
|---|---:|---:|---:|---:|
| cube | 0 | 0 | 1 | 8 |
| knot, then tunnel | 1 | 4 | 2 | 7 |
| tower | 4 | 6 | 3 | 6 |
| whirlpool and flower | 4 | 5 | 3 | 6 |
| mirrors over water | 8 | 4 | 7 | 1 |

| | |
|---|---|
| luck | + 0 to 1.2, from the song number |
| seen n acts ago | - 10 / n³ |
| high point | the cube: it winds up in the act before and comes back with the drop. Needs even bars of .92 to 2.8 s and at most 16 of them |
| knot and tunnel | one ride: the knot swallows the camera half way. Acts over 15 s with a beat |
| speed | a scene fills its act, never faster than in the built-in show; in calm acts down to .55 of that. Too little time: it stops before its end |
| with a title | the title scene for about four seconds, up to the next bar |
| end | the light goes out in the last second of sound |

## 3. Colours

A song has two of three moods: one for strong acts and the cube, one for the rest. Mood 0 is as painted; for 1 and 2 every scene has its own order of
red, green and blue (`kinds`, `moods` in `director.c`; `order` in `light_and_choose()`, `engine.c`), chosen by eye.

| Mood | Cube | Knot, tunnel | Tower | Whirlpool | Mirrors |
|---|---|---|---|---|---|
| 0 | night blue | yellow, violet | turquoise, violet | pink, yellow flower | gold, red |
| 1 | neon on violet | green, magenta | orange, pink | purple, blue flower | blue, red |
| 2 | neon on violet | yellow, blue | blue, pink | blue-green, violet flower | violet, green |

## Flashes

`hold()` in `engine.c` counts flashes in 28 fields before the picture is shown. A fourth one within 1.05 s is held back by less light, whatever the song does.
A flash: a quarter of the picture gets brighter by a tenth or more, after it was darker by as much.

## One composed show for one song

`DEFS="-DCOMPOSED=60.5" ./build.sh all`: the program plays the plan of `show.c` for a song. Second 60.5 of the file is the drop, bar 8 of the plan; the show begins
eight bars earlier, and after the last second the file goes on with its beginning.

## Checked

134 songs, 2 s to 60 min: house, techno, trance, drum & bass, jungle, dubstep, hip-hop, rock, metal, jazz, waltz, piano, ambient, speech, noise, silence.

| Rule | Result |
|---|---|
| acts fill the song without a gap; never the same scene twice in a row | 134 of 134 |
| bars sure: change on the first bar of a part, or 8, 16 .. bars into it | all changes in 98 songs |
| bars not sure: change at most 2.4 s from there, on the beat if there is one | all; half of them within .7 s |
| high point: a new, strong scene | 98 of 98; the cube in 59 |
| length of a scene, seconds: shortest 10 %, middle, longest 10 % | 11, 20, 33 |
| .. knot and tunnel as one | 15, 25, 35; shortest 7.7, longest 62 |
| different songs, different scenes or colours | 133 shows for 134 songs |
| same plan again, and with 1 and 4 threads | 10 of 10 |
| same scenes and colours at 44.1 and 48 kHz | 10 of 10 |
| full-picture flashes in any second | at most 3, counted from the finished pixels. 540x960: 25 songs, 11 to 140 s each. 1920x1080: 5 songs. 1080x1920: 7 songs, the built-in show, the composed show with 3 songs |
| Linux and Windows (Wine), 5 moments of 2 songs | same scenes, colours and moment; not the same pixels, the card rates differ |
| 1 s, 2.5 s, 40 s of silence, constant level, 480 strokes a minute, broken samples: address and overflow checks | no errors |

| Time, one core of a 2.3 GHz Xeon, busy machine | |
|---|---:|
| once for a song of 3 to 5 min | 2 to 5 ms |
| once for 60 min | 45 ms |
| every picture | .001 ms |
| every picture of the 60 minutes, average; worst | .008 ms; .065 ms |

## What it cannot do

| | |
|---|---|
| a wrong beat or bar in `listen.c` | is wrong in the show too |
| tempo that changes | no cube |
| 3/4 | beats right, bars of the scenes run across |
| taste | the points in the table were set by eye on 16 songs |
