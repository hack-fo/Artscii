# A show set by hand

`--plan FILE` at the start or `PLAN=FILE` at the build. Plain text, one act a line. `data/show.txt`: the built-in show.

```
auto 20s            # up to second 20 as without a plan
cube+16 16
tower 8 gbr
mirrors 4 bgr
whirl * brg
knot 4
tunnel 4
```

## A line

`SCENE+BAR LENGTH COLOURS # comment`. Only SCENE is needed.

| Part | |
|---|---|
| `SCENE` | table below; or `auto`: what plays there without a plan |
| `+BAR` | the scene begins with this bar of its own; whole number, no space. Not with `auto` |
| `LENGTH` | `8`: bars of the song, 1 to 9999, also `6.5`. Song without a sure beat: a bar is 4 s |
| | `12.5s`: seconds, 1 to 9999; ends on the nearest beat, if the song has a beat. The difference counts for the line after it, if that is in seconds, too |
| | `*` or none: up to the next change of the show without a plan, at least 1.9 bars away |
| `COLOURS` | built-in track: `rgb` or none as painted; `brg` `grb` `bgr` `gbr`: table below. Not with `auto` |
| | a song: which of its own colours goes where. `rgb` or none: as in its quiet acts; `brg`: as in the loud ones; `grb`: as in what comes back; `bgr`, `gbr`: two more |

| | |
|---|---|
| first line `auto LENGTH` | says where the plan begins: `auto 60.5s` = second 60.5 |
| after the last line | from the first line on again, up to the end of the song; a first line `auto` is left out then |
| rest of the song by itself | last line `auto 9999` |
| `--title` | lies over the first three bars of the own track, over about the first 4 s of a song |
| wrong line | message with its number and what is allowed; the program ends. With `PLAN=` the build ends |
| `--plan ""` | switches a built-in plan off |
| plan written by `--acts` | same scenes, cuts and colours as without a plan; inside an act of a song the movement can differ |
| file without a line | as without a plan |
| at most | 999 lines |

## Scenes

Colours: built-in track.

| Name | Bars | `rgb` | `brg` | `grb` | `bgr` | `gbr` |
|---|---:|---|---|---|---|---|
| `cube` | 32; `+16`: in pieces, solved at the end | on blue | on green | on violet blue | on brown red | on red violet |
| `knot` | 4 | yellow, violet | magenta, green | yellow green, blue | light blue, red | turquoise, orange |
| `tunnel` | 4 | ochre, violet | violet, green | olive, blue | blue, red | green, orange |
| `whirl` | 8 | pink, violet | light blue, green | turquoise, blue | violet, red | yellow green, red |
| `tower` | 8 | light blue, violet | yellow green, green | violet, blue | ochre, red | pink, orange |
| `mirrors` | 4 | red, light blue | blue, yellow | green, violet | violet, ochre | green, pink |
| `title` | 3 | the words of `--title`; without words an empty room | | | | |
| `torshavn`, `trip` | 32 | only with `EXTRAS=1` | | | | |

| Act | |
|---|---|
| as long as the scene, or shorter | a bar of the scene for every bar of the song |
| longer | slower, down to a seventh, as in the shows the program makes |
| more than seven times as long | several times; what would be shorter than 1.9 bars is added to the time before |

`tunnel` goes on where `knot` ends: `knot 4`, `tunnel 4`.
