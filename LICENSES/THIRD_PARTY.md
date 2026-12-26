# Programs and libraries

None of these is in this repository. You install them yourself (see the main README). Listed are the versions the films were made with, and the licence of each.

| Program | Version used | Needed for | Licence |
|---|---|---|---|
| [Python](https://www.python.org) | 3.13 | everything | PSF License 2.0 |
| [NumPy](https://numpy.org) | 2.5.5 | everything | BSD 3-Clause (parts: 0BSD, MIT, Zlib, CC0) |
| [Numba](https://numba.pydata.org) | 0.68.1 | makes the drawing code fast | BSD 2-Clause |
| [llvmlite](https://github.com/numba/llvmlite) | 0.50.0 | comes with Numba | BSD 2-Clause, Apache 2.0 with LLVM exception |
| [Pillow](https://python-pillow.org) | 13.0.0 | letters, pictures | MIT-CMU |
| [FFmpeg](https://ffmpeg.org) with [libx264](https://www.videolan.org/developers/x264.html) | 6.1.1 | reads the songs, writes the films | LGPL 2.1 or later; with libx264 the whole program is GPL 2 or later |
| [FriBidi](https://github.com/fribidi/fribidi) | 1.0.13 | exact spacing of words (Pillow uses it through Raqm) | LGPL 2.1 or later |
| [GCC](https://gcc.gnu.org) (g++) | 13.3 | compiles the drone engine | GPL 3 or later, with the runtime library exception |
| [XZ Utils](https://tukaani.org/xz/), tar | 5.x | unpack the world | 0BSD and others, GPL |

Only for some things:

| Library | Version used | Needed for | Licence |
|---|---|---|---|
| [fontTools](https://github.com/fonttools/fonttools) | 4.69.1 | words written as star constellations (`_flat` in `light.py`), a scene of the Christmas films | MIT |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | 0.8.2 | stand-in if no ffmpeg is installed | BSD 2-Clause; brings its own FFmpeg (GPL) |
| SciPy, Rasterio, Shapely, mapbox_earcut | 1.18.1, 1.5.2, 2.2.0, 2.1.0 | only to build the world again from the raw maps | BSD 3-Clause, BSD 3-Clause, BSD 3-Clause, ISC |

Raqm (MIT) and HarfBuzz (MIT) are inside the Pillow packages from PyPI.

Fonts: see [fonts/README.md](fonts/README.md). Map and terrain: see [DATA.md](DATA.md).

## Formulas everybody uses

The code has a few well-known one-line formulas for pseudo-random numbers, for example `sin(a * 12.9898 + b * 78.233) * 43758.5453` and the whole-number hashes with 374761393, 668265263 and 1274126177 or with 73856093, 19349663 and 83492791. They are common knowledge among graphics programmers and have no known owner.

The curve that turns bright light into picture values like film does (`x * (2.51 x + .03) / (x * (2.43 x + .59) + .14)`) is the short formula by Krzysztof Narkowicz, [ACES Filmic Tone Mapping Curve](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/), free under CC0 or MIT. It is in `engine/drone/type.h` and `engine/drone/fly.py`.

## Looked at, not used

[ASCII Lab](https://github.com/sapozhkov/ascii-lab-public) by Aleksandr Sapozhkov (MIT License) was a visual reference. No code of it is in this repository.
