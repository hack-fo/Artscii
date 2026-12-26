# The map: Tórshavn and the Faroe Islands in 75 KB

`data/world.bin` holds all eighteen islands coarsely and Tórshavn finely: the ground, the coast with its quays and
breakwaters, 219 km of streets, the piers, and 6492 buildings with their place, size, angle and height. The films use
274 MB for the same world. At the start of the program `src/world.c` unpacks it in about 0.07 s on one core and
builds 63 902 flat pieces, 6878 street lamps and two sets of maps from it (44 MB of memory).

## Whose data it is

* Map: **(c) OpenStreetMap contributors**, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/),
  <https://www.openstreetmap.org/copyright>. `world.bin` is made from it, so **`world.bin` itself is under the ODbL too**,
  not under the MIT licence of the code: whoever changes it and passes it on does that under the ODbL and keeps this credit.
* Terrain and heights of the houses: **ArcticDEM, Polar Geospatial Center** (University of Minnesota), CC BY 4.0.
  Porter, Claire, et al., 2023, "ArcticDEM, Version 4.1", <https://doi.org/10.7910/DVN/3VDC4W>, Harvard Dataverse, V1.
  Changed: averaged, quantised, sea and houses taken out.

Invented, not surveyed: colours of most houses, windows, pitches of roofs, places of the lamps (every 27 to 34 m along the
streets), boats, the ships. Set by hand: colours and heights of Tinganes and of the coloured row on the quay, the churches,
the lighthouse.

## What each part costs

| part | how it is stored | KB | how exact |
|---|---|---:|---|
| ground of the town | 448 x 448 heights, 16 m apart | 11.4 | 0.5 m off (rms), 2.8 m at worst |
| islands, land or sea | 525 x 775 yes-or-no dots, 160 m apart | 1.5 | exact |
| islands, height | the same dots | 19.0 | 6 m off (rms), 32 m at worst |
| coast of the town | 5 lines, 689 points | 1.2 | within 1 m of the map, whole metres |
| streets and paths | 2659 lines, 9072 points, 6 classes | 15.4 | within 1.6 m |
| piers | 34 lines and widths | 0.2 | 1 m |
| buildings | 6492, in 8336 boxes | 24.7 | 1 m, 2.8 degrees |
| **together** | 75 228 bytes | **73.5** | |

What it would cost to be coarser or finer (measured, by changing one number in `tools/pack_world.py`):

| change | file |
|---|---:|
| ground and islands half as exact (0.8 m, 11 m) | 61 297 bytes |
| ground and islands twice as exact (0.3 m, 3.4 m) | 97 233 bytes |
| lines within 2 m and 3.2 m | 73 064 bytes |
| lines within 0.5 m and 0.8 m | 77 471 bytes |
| main and residential streets only | 67 695 bytes |
| houses to 2 m | 72 621 bytes |
| houses to 0.5 m | 78 500 bytes |
| angles of houses in steps of 5.6 degrees | 74 534 bytes |
| angles in steps of 1.4 degrees | 75 993 bytes |

So metres are cheap where the map is made of lines and dear where it is made of ground. Zipping the file gains nothing.

## How it is packed

The file is one stream of yes-or-no decisions, written by a binary arithmetic coder. Each kind of question ("how many
houses in this square, if the squares beside it have five?") has a small memory of how it was answered so far; the better
the guess, the less the answer costs, down to a hundredth of a bit. Two memories, one quick and one slow, are averaged.

* **Numbers**: first how many bits, then the bits; the first four of them are learnt too (`num`, `snum`, `tree`).
* **Heights**: a CDF 9/7 wavelet (the one of JPEG 2000) turns the grid into averages and details, one step size for all,
  and the details nearby and one level up tell how big the next one will be. What lies under the sea does not matter, so
  the packer fills it with whatever is cheapest.
* **Land or sea** of the islands: each dot is guessed from ten neighbours that are known already.
* **Lines**: simplified, then only the steps from point to point, guessed from the length of the last step. The lines are
  sorted so that the next one begins near the end of the last.
* **Buildings**: squares of 32 m, how many in each, then place, angle (from the house before: streets are straight),
  width, length, height. Floor plans with corners are cut into up to six boxes; the wings follow the axes of the main one.

The decoder is 2.9 KB of machine code (0.5 KB of it the arithmetic decoder, the rest wavelet and lines).

Order in the stream: the two step sizes (tenths of a metre); ground of the town, first point (-3568, -3424); land mask and
heights of the islands, first point (-49326, -75373); coast; streets by class; piers with width; buildings, square by square from
the south-west. The comments in `src/world.c` say the rest.

## What the program sees

`src/world.h` describes it: metres, x east, y north, z up, (0, 0) in the middle of the old town, the sea at 0.

* `h`: heights in six grids of 512 x 512, from 16 m to 512 m a step. `ground_at(x, y)`.
* `tex`: four grids of 512 x 512 dots of four bytes: metres to the coast, metres to the nearest street, light of the
  street lamps, metres to the nearest wall. Distances, not pictures: the edge of a street stays sharp from any height.
  `shore_at(x, y)`.
* `thing`, `piece`: everything that stands there, as flat pieces with up to five corners. `cell`, `in_cell`: who stands near a point.
* `lamp`, `place`.

## The flight over it

`src/scene_torshavn.c` draws it. `tools/check_flight.py` asks the scene itself for 6401 places of the lens and measures the true
distance to the ground and to each of the pieces: never less than 6.7 m over ground or water, never less than 14 m from any
house, boat or mast, 14 to 35 m/s, at most 18 degrees of turn a second.

## Make it again

1. The questions to the OpenStreetMap server ([Overpass](https://overpass-turbo.eu)), answers saved as `raw/q1.json` and `raw/q2.json`:

       [out:json][timeout:90];
       (way["building"](61.985,-6.845,62.045,-6.715);relation["building"](61.985,-6.845,62.045,-6.715););
       out body geom;

       [out:json][timeout:90];
       (way["highway"](61.985,-6.845,62.045,-6.715);way["natural"="coastline"](61.95,-6.90,62.06,-6.60);way["man_made"](61.985,-6.845,62.045,-6.715););
       out body geom;

2. The terrain and the finished world of the films: the folder `world_engine` of the films (`setup.sh` unpacks the world,
   `build_world/tools/fetch.py town 62.01 -6.77 3600 3600 2 2m` gets `dem_town.npz`).
3. `pip install numpy scipy shapely rasterio`, then `python tools/pack_world.py world raw data/world.bin` (10 s).

The map lives: a newer answer of the server gives a slightly different town. `world.bin` is of 25 December 2026.
