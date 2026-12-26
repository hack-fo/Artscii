# Map and terrain data

This is about the world the drone flies through: the packed file `data/world.tar.xz.part1` + `part2`, and everything that is unpacked from it.
The code has another licence, see `LICENSE` in the main folder.

## What it is

Tórshavn and the Faroe Islands as plain tables of numbers (NumPy files): heights of the land, distance to the coast, the walls and roofs of 6656 buildings, quays, piers, roads as a picture of the ground, 7594 lamps. There are no names, no addresses, no phone numbers and no other personal data in it. This was checked file by file.

| Files | Made from | Licence |
|---|---|---|
| `town_*.npy`, `town.json` | OpenStreetMap (buildings, coast, roads, piers, land use, street lamps) and ArcticDEM (height of the ground and of the houses) | ODbL 1.0 |
| `isles_glow.npy` | OpenStreetMap (where the houses of all islands stand) | ODbL 1.0 |
| `isles_h.npy`, `kallur_h.npy`, `vagar_h.npy`, `lake_h.npy`, `lake_sd.npy`, `places.json` | ArcticDEM only | CC BY 4.0 |

The world as a whole is a database derived from OpenStreetMap. We offer it under the **Open Database License (ODbL) 1.0**: [ODbL-1.0.txt](ODbL-1.0.txt), https://opendatacommons.org/licenses/odbl/1-0/
The terrain in it comes from ArcticDEM, **Creative Commons Attribution 4.0 (CC BY 4.0)**: [CC-BY-4.0.txt](CC-BY-4.0.txt), https://creativecommons.org/licenses/by/4.0/ . That credit must stay, whatever you do with the data.

## Credits, word for word

Keep these lines when you pass the data on, or something you made with it:

> Contains information from OpenStreetMap, which is made available under the Open Database License (ODbL) 1.0.
> © OpenStreetMap contributors, https://www.openstreetmap.org/copyright

> DEMs provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 1542736, 1810976, and 2129685.

> Geospatial support for this work provided by the Polar Geospatial Center under NSF-OPP awards 1043681, 1559691, 2129685, and 2434541.

> Porter, C., Howat, I., Noh, M.J., Husby, E., Khuvis, S., Danish, E., Tomko, K., Gardiner, J., Negrete, A., Yadav, B., Klassen, J., Kelleher, C., Cloutier, M., Bakker, J., Enos, J., Arnold, G., Bauer, G., and Morin, P., 2023, "ArcticDEM – Mosaics, Version 4.1", https://doi.org/10.7910/DVN/3VDC4W, Harvard Dataverse, V1, 25 December 2026. Licence: CC BY 4.0. Changed by us, see below.

For a film or a picture made with it, a short form is enough in the text next to it (for example the description of the post):

> Map data © OpenStreetMap contributors, openstreetmap.org/copyright. DEM(s) courtesy of the Polar Geospatial Center.

## What you may do

- Copy, change and share the world, also for money.
- Say where it comes from (the lines above).
- If you change the parts that come from OpenStreetMap and publish the result as data, publish it under the ODbL too.
- Films and pictures made with it are "produced works". They do not have to be under the ODbL, but they need the credit.

## Where it comes from

- **OpenStreetMap**: three questions to the Overpass server. State of the map: 25 December 2026, 20:01 UTC (town: 61.985 to 62.045 north, 6.845 to 6.715 west; coast a little further) and 20:17 UTC (position of 34 097 buildings on all islands).
- **ArcticDEM** mosaic, version 4.1, tiles 16_59, 16_60, 17_59 and 17_60, 2 m and 10 m grid, fetched on 25 December 2026 from the public store of the Polar Geospatial Center (`pgc-opendata-dems`). Its own description there names the licence: CC-BY-4.0.

## What was changed

- Everything is in metres from the old town (x east, z south), sea level at 0.
- The height model was cut out, moved to sea level, holes were filled and false land in the sea was removed. Under the town the houses were taken out of the ground.
- Houses got simple walls and roofs. Heights come from the map or from the height model. Colours, windows, many roof shapes, boats, ferry and ships are made up. A few well-known buildings were shaped by hand.
- Where the map has no street lamps, lamps were put along the roads.
- So it looks like Tórshavn, but it is no map. Do not use it to find your way.

## Sources of the licence terms, read on 26 December 2026

- https://www.openstreetmap.org/copyright and https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
- https://www.pgc.umn.edu/data/arcticdem/ and https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/
- https://registry.opendata.aws/pgc-arcticdem/ (licence: CC BY 4.0)
