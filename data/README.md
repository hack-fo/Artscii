# World data

Map of Tórshavn and the Faroe Islands. `python setup_engine.py` unpacks it into `engine/drone/world/`.

| | |
|---|---|
| `world.tar.xz.part1`, `world.tar.xz.part2` | One file in two parts. Joined: 44 891 704 bytes, two xz streams. |
| `world.sha256` | Checksum of the joined file |
| Unpacked | 287 MB, folder `world/`, 22 files |

By hand, Linux and macOS:

```bash
cat data/world.tar.xz.part* > world.tar.xz
sha256sum -c data/world.sha256          # macOS: shasum -a 256 -c data/world.sha256
tar -xJf world.tar.xz                   # needs xz
```

By hand, any system with Python:

```python
import glob, hashlib, io, tarfile
b = b"".join(open(f, "rb").read() for f in sorted(glob.glob("data/world.tar.xz.part*")))
assert hashlib.sha256(b).hexdigest() == open("data/world.sha256").read().split()[0]
tarfile.open(fileobj=io.BytesIO(b), mode="r:xz").extractall(".", filter="data")
```

Made from OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0) and ArcticDEM (Polar Geospatial Center, CC BY 4.0). Credits to write when you use it: [../LICENSES/DATA.md](../LICENSES/DATA.md).
