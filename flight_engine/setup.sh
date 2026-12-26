#!/bin/bash
# setup.sh : unpacks the world (once, 58 MB -> 290 MB) and compiles the three versions of the drone engine for this computer (Linux, g++). Under a minute.
cd "$(dirname "$0")" || exit 1
[ -f world/town_v.npy ] || tar -xJf ../world_data/world.tar.xz || exit 1
bad=0
for e in fo fo_fold fo_slices; do
  if (cd $e && ${CXX:-g++} -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC -std=c++17 fpv.cpp -o libfpv.so); then echo "$e/libfpv.so ready"; else echo "$e: could not be compiled"; bad=1; fi
done
exit $bad
