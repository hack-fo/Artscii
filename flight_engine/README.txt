The drone over the real Torshavn and the Faroe Islands (C++, used from Python through fly.py).

  fo/           used by nearly every film
  fo_fold/      the same, and the land can fold over like a book: computer_flight_v2_steady
  fo_slices/    the same, and the town can be bent to a ring and cut into slices: greeting_happy_new_year_from_hackfo
  setup.sh      unpacks ../world_data/world.tar.xz into world/ and compiles all three (Linux)
  build_world/  how the world was made: tools/fetch.py gets the terrain, map_queries/ are the questions to the OpenStreetMap server (overpass-api), then geo.py, places.py, lights.py.
                Needs scipy, rasterio, shapely and mapbox_earcut. Not needed to draw films: the finished world is in world_data/. Not run again here.

Windows (cross-compiled on Linux with MinGW-w64 13, posix threads), in each folder:
  x86_64-w64-mingw32-g++-posix -O3 -march=x86-64-v3 -ffast-math -fno-finite-math-only -shared -static -std=c++17 -s -Wa,-muse-unaligned-vector-move fpv.cpp -o libfpv.dll
  (-march=x86-64-v2 for processors without AVX2; -Wa,-muse-unaligned-vector-move is needed because Windows does not keep the stack aligned for AVX)

Credits: (c) OpenStreetMap contributors (ODbL). ArcticDEM, Polar Geospatial Center.
