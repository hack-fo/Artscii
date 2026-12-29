# How a song gets its show

`src/Director.cs` makes the show for a song from what `src/Listen.cs` heard in it ([LISTEN.md](LISTEN.md)). It uses the scenes of the own track.
The own track plays the plan of `src/Show.cs`. A show set by hand: [PLAN.md](PLAN.md).

| In | Out |
|---|---|
| parts, how strong, high point, beats, bars, how sure | the plan: scene, first bar, how many bars, colours (`Act`) |
| loudness every 10 ms | speed of every scene (`pace`, `age`), light at the beginning and end (`engine_light`) |
| kick, snare, highs every 10 ms | list of strokes for `stage_drums()` in `Stage.cs` |
| song number, from the loudness of the first 20 s without the highs | first scene, which scenes it likes, long or short acts, colours, room: `vary()`, `wishes()` |
| five things measured in the song | how much each of them sets: `vary()` with `OWN_BASS` .. `OWN_LEAD` |

Same file, same show: on any number of cores, with any rate of the sound card, on Linux and Windows.

## Three ways, by how sure the bars are

| | Scenes change | Scenes move | Strokes | Cube | Tunnel |
|---|---|---|---|---|---|
| bars and parts | on the first bar of a part | bar by bar | hard and soft, on sixteenths | yes | yes |
| beat only | on the beat next to the greatest change of loudness, 2 s around the border at most | beat by beat | hard and soft, where they are heard | no | yes |
| no beat | at the greatest change of loudness; out of the dark and back into it | slowly, on a guessed count | all soft | no | no |

## Before the whole song is heard

| | |
|---|---|
| the first moment | a scene that needs no plan, chosen by the song number: tower, whirlpool or mirrors over water, the one the song likes best; a song that begins loud has the knot instead of the mirrors |
| when all of the song is heard ([times](LISTEN.md#time-and-memory)) | the plan is ready. Its first act has the same scene and the same colours; where the scene was ahead of the plan is made up for little by little, never backwards. What is measured in the first 30 s stays in force for the whole first act |

## 1. Where it changes

All ways through the borders of the parts are weighed; the best sum wins.

| | Worth |
|---|---|
| border of a part | 4.5 x change of loudness (0..1), less .35 |
| .. with a drop | + .8 |
| .. of the high point | + 2 |
| 8, 16, 24 .. bars inside a part | -.6 |
| length of an act | -1.3 (x + 1/x - 2), x = seconds / 20 when loud, / 30 when quiet; both times .65 to 1.6, another one for every song: + .35 with few strokes, + 0 to .6 luck |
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
| what the song likes | + 0 to 4.5, from the song number, for the whole show |
| what the song has | + 0 to 1.5: cube many strokes, knot bass, tower treble, whirlpool strokes, mirrors melody or voice |
| luck | + 0 to 1.2, from the song number, another one for every act |
| seen n acts ago | - 10 / n³ |
| high point | the cube: it winds up in the act before and comes back with the drop. Needs even bars of .92 to 2.8 s and at most 16 of them |
| knot and tunnel | one ride: the knot swallows the camera half way. Acts over 15 s with a beat |
| speed | a scene fills its act, never faster than in the own track; in calm acts down to .55 of that. Too little time: it stops before its end |
| with a title | the title scene for about four seconds, up to the next bar |
| end | the light goes out in the last second of sound |

## 3. Colours

A song has six colours of its own, `colours_of()` in `Director.cs`. They come from a wheel of eight: 0 turquoise, 1 ice, 2 blue, 3 violet, 4 pink, 5 ruby, 6 fire, 7 gold.
The middle of a song lies between 1.9 and 4.1.

| | Where on the wheel | Light |
|---|---|---:|
| `PINK`: grounds, wires, half of a pair | .6 to 1.1 beside the middle: ice to ruby | .8 to 1.1 |
| `VIOLET`: room, dark half of a pair | as far on its other side | .5 to .8 |
| `ICE`, `GOLD`, the sixth (the fifth as `GOLD`): what stands out | opposite the middle, up to .5 off; one there, the others .4 to 1.4 to its sides | .8 to 1.1 |
| `sides`, for the cube | every 1.6, light and dark in turn; the sixth a cold white; any of them first | 1, .6 |

| | |
|---|---|
| never | between ruby and fire (salmon), between gold and turquoise (olive); a ground in fire, gold or turquoise |
| in the shade | the darker, the more green goes over into red in fire and gold, into blue in turquoise and ice: no brown. `stage_rows()` in `Stage.cs` |
| wires in gold and fire | become pink and red |
| three orders in a show | `PINK` and `VIOLET` change sides, the other three change places. 0: quiet acts. 1: loud ones and the cube. 2: a scene that comes back would have the same as before |
| hand-made plan | the colour words are these orders, see [PLAN.md](PLAN.md) |
| own track | as painted; the colour words change red, green and blue |

## 4. Room

`stage_look()`, `stage_show()` in `Stage.cs`. One room for the whole show.

| | From | To | Own track |
|---|---:|---:|---:|
| sky and floor glow, of the deep colour | .02 | .06 | dark blue |
| wires across, distance | .7 | 2 | 1 |
| wires along, distance | .7 | 3 | 1 |
| how thick | .012 | .028 | .018 |
| roof, higher by .. of the room | 0 | .5 | 0 |
| light from left .. right | -.8 | .8 | -.55 |
| floor mirrors, times | .7 | 1.4 | 1 |
| floor of tiles instead of wires | 3 songs in 10 | | no |

Many thick wires are fainter: all together never brighter than in the show of the own track. The cube and the whirlpool have a light of their own.

## 5. Shapes

Every scene asks for what is measured in the song, table below, and for luck out of the song number: `vary()`, `wishes()`. Own track: always the values it was composed with.

| | Cube | Knot, tunnel | Tower | Whirlpool, flower | Mirrors |
|---|---|---|---|---|---|
| much bass | fewer, larger pieces | thicker | wrung harder | thicker columns | larger mirrors, camera lower |
| much treble | more pieces | tunnel and cubes shine more | more bellies | | |
| many strokes | cut beside its middle | faster through the tunnel | slabs thicker, further apart | | more rays, faster turns |
| quiet and loud parts far apart | the snare bursts it wider | knot from closer, with a wider lens | strands further out | flower opens and shuts wider | they fly out wider |
| much melody or voice | rounder | tunnel bends more | one tower goes round like a corkscrew | | they tip over further |
| luck of the song | 2, 3 or 4 pieces along an edge; ball, cube or with points; plates and holes; on a side or on a corner | 3 to 6 corners; pearls or notches; twist; two of the colours; in the tunnel a whole cube or loose pieces | 2 to 5 strands; narrow slabs, one board or two crossed; two of the colours; which way and how fast it turns | columns in rings, or with 3 to 6 corners; how narrow the waves | |
| luck of every return | which layers turn; where the camera is; how the loose pieces fly | one of 12 knots; how it turns | when it splits; camera | flower, ball, two cones or galaxy; 3 to 6 arms; how tightly they wind; petals 13, 18 or 23 | five of 11 figures; a twist |

## What is measured

Each one 0 to 1: 1 / (1 + (half / x) ^ steep). Half of 136 songs are below .5, and the rest is spread evenly.

| | x | Half | Steep |
|---|---|---:|---:|
| `OWN_BASS` | bass, share of the loudness | .370 | 11 |
| `OWN_BRIGHT` | treble, share of the loudness | .270 | 5.4 |
| `OWN_BUSY` | strokes of kick and snare in 10 ms | .032 | 4 |
| `OWN_WIDE` | loudness of one second against that of the song | .220 | 3 |
| `OWN_LEAD` | melody or voice against the loudness | .314 | 6.5 |

## Flashes

| | |
|---|---|
| Rule | at most three flashes in any second |
| A flash | within 1/15 s, a quarter of 28 fields, or of 112, more gain a tenth of full light than lose as much, in linear light (after WCAG 2.3.1, ITU-R BT.1702). What only moves is not counted |
| How | `hold()` in `Engine.cs` knows the light of the fields before the picture is shown. After the third flash the light is held just below the next one. It goes below .3 of itself only while the picture would still be brighter than the one before |
| Light comes back | at most 3 % in 1/60 s, at any picture rate |
| Key, other song | the last second is one of the clock of the computer, not of the music |
| Counted in three ways | 1: after a flash, counting goes on 1/15 s later. 2: the next flash counts only after a quarter of the fields has lost a tenth. 3: as 1; a rise without a break counts once |

## Checked

The 139 songs are the 136 of [LISTEN.md](LISTEN.md#how-good) and three more. "Same": as the assembler + C version of 29 December 2026.

| | Result |
|---|---|
| `--acts`: scenes, bars, orders of colours, seconds | same text in 139 of 139 |
| song number | same in 139 of 139 |
| the ten measured values (five for the first act, five for the others) | same to the last digit in 132 of 139; furthest .005, one song: a tie in rounding in `Listen.cs` |
| first act before and after the whole song is heard: scene, order | the same in 139 of 139 |
| pictures (`--shot`), 12 songs and own track, 10 moments each: pixels within 8 of 255 | 540x960: 99.97 %, worst 99.2 %; 960x540: 99.98 %, worst 99.4 %; own track alone 99.996 % |
| .. 38 more songs, 7 moments each, 540x960 | 99.93 %; 263 of 266 pictures over 99 %, the other 3 (96.0 to 96.8 %) in the song whose measured values are .005 apart |
| .. what differs elsewhere | single letters at edges |
| the same show with the sound card at 44,100, 48,000 and 96,000 Hz | 4 of 4 songs |
| flashes in any second, linear light of every pixel, in 28 and in 112 fields, counted in one way, 60 pictures a second: own track and 3 whole songs, 540x960; two of them, 960x540; 15 songs, 60 s round the middle, 540x960 | at most 3 |
| single pictures darker than .6 of the ones before and after, the same runs | 3 in 2 songs |
| 2,448 broken files, 1,449 of them heard and shown | no crash, no access outside the memory of the file, all memory given back |

## What it cannot do

| | |
|---|---|
| a wrong beat or bar in `Listen.cs` | is wrong in the show too: [how often](LISTEN.md#how-good) |
| tempo that changes | no cube |
| 3/4 | beats right, bars of the scenes run across |
| high point in the first seconds | no scene of its own |
| the same song as another file | one bit of the song number can differ, then it is another show. Counted with the assembler + C version, which has the same number: 3 of 139 songs as 128 kbit/s MP3; of 28 songs 0 as 192, 1 as 160 at 48 kHz, 2 as 96 kbit/s |
