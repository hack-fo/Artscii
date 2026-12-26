# How a song gets its show

`src/director.c` makes the show for a song from what `src/listen.c` heard in it ([LISTEN.md](LISTEN.md)). It uses the scenes of the built-in show.
The built-in track plays the plan of `src/show.c` as it was composed.

| In | Out |
|---|---|
| parts, how strong, high point, beats, bars, how sure | the plan: scene, first bar, how many bars, colours (`Act`, as in `show.c`) |
| loudness every 10 ms | speed of every scene (`act_time`), light at the beginning and end (`engine_light`) |
| kick, snare, highs every 10 ms | list of strokes for `stage_drums()` in `stage.c` |
| song number, from the loudness of the first 20 s | first scene, which of the fitting scenes, which colours |

Same file, same show: on any number of cores, with any rate of the sound card, on Linux and Windows.

## Three ways, by how sure the bars are

| | Scenes change | Scenes move | Strokes | Cube | Tunnel |
|---|---|---|---|---|---|
| bars and parts | on the first bar of a part | bar by bar | hard and soft, on sixteenths | yes | yes |
| beat only | on the beat next to the greatest change of loudness, 2 s around the border at most | beat by beat | hard and soft, where they are heard | no | yes |
| no beat | at the greatest change of loudness; out of the dark and back into it | slowly, on a guessed count | all soft | no | no |

No part found, or under about two seconds: the composed plan.

## Before the whole song is heard

| | |
|---|---|
| the first moment | a scene that needs no plan, chosen by the song number: tower, whirlpool or mirrors over water; a song that begins loud never gets the mirrors |
| after .2 to .5 s, for songs up to 5 min | the plan is ready. Its first act has the same scene and the same colours; where the scene was ahead of the plan is made up for little by little, never backwards |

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

Measured against the borders and bars people hear, 115 blind and new songs, 691 changes: 78 of 100 on a true bar line (90 where the bars are sure), 52 on a
true border, 60 within a bar of one. Of 52 true drops 63 of 100 have a change on them, 85 within a bar.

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

| | |
|---|---|
| Rule | at most three flashes in any second, whatever the song does |
| A flash | within 1/15 s a quarter of the picture gains a tenth of full light or more, in linear light (WCAG 2.3.1, ITU-R BT.1702) |
| How | `hold()` in `engine.c` knows the light of 28 fields before the picture is shown, within .007 of the pixels on the screen. After the third flash the light is held just below the next one until the first is 1.05 s old |

## One composed show for one song

`DEFS="-DCOMPOSED=60.5" ./build.sh all`: the program plays the plan of `show.c` for a song. Second 60.5 of the file is the drop, bar 8 of the plan; the show begins
eight bars earlier, and after the last second the file goes on with its beginning.

## Checked

134 songs, 2 s to 60 min: house, techno, trance, drum & bass, jungle, dubstep, hip-hop, rock, metal, jazz, waltz, piano, ambient, speech, noise, silence.

| Rule | Result |
|---|---|
| acts fill the song without a gap; never the same scene twice in a row | 134 of 134 |
| bars sure: change on the first bar of a part, or 8, 16 .. bars into it | all changes in 93 songs |
| bars not sure: change at most 2.4 s from there, on the beat if there is one | all; half of them within .9 s |
| high point: a new, strong scene | 92 of 93; the cube in 55. The other: the high point begins at second 6, inside the first scene |
| length of a scene, seconds: shortest 10 %, middle, longest 10 % | 11, 20, 33 |
| .. knot and tunnel as one | 14, 25, 35; shortest 7.5, longest 62 |
| different songs, different scenes or colours | 131 shows for 134 songs |
| first scene | whirlpool 64, tower 63, mirrors 7 |
| same plan at 44.1, 48 and 96 kHz | 13 of 13, every act and stroke |
| full-picture flashes in any second, counted from the finished pixels in linear light, in 28 and in 112 fields | at most 3. 540x960: 21 songs, 40 to 50 s each, the built-in show, the beginnings of 7 songs before their plan. 1080x1920 and 1920x1080: 3 songs each, 20 to 25 s of the hardest, half of the built-in show |
| Linux and Windows (Wine) | 13 songs: the same beats, bars, parts to the last digit; 5 moments of 4 songs: every pixel the same |
| 80 broken and strange files (cut, damaged, silent, 1 s, constant level, not a number), whole program with address and overflow checks | no errors |

| Time, one core of a 2.3 GHz Xeon, busy machine | |
|---|---:|
| once for a song of 2 to 5 min, beside the picture | 1 to 4 ms |
| once for 60 min | 32 ms |
| every picture | .0001 ms |

## What it cannot do

| | |
|---|---|
| a wrong beat or bar in `listen.c` | is wrong in the show too: [how often](LISTEN.md#how-good) |
| tempo that changes | no cube |
| 3/4 | beats right, bars of the scenes run across |
| high point in the first seconds | no scene of its own |
| taste | the points in the table were set by eye on 16 songs |
