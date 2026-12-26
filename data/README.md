# World data

`world.tar.xz.part1` and `part2` are one packed file, cut in two because of the size limits of GitHub. Joined: 44 891 704 bytes. Unpacked: 287 MB, one folder `world/` with 22 files.

`world.sha256` is the checksum of the joined file.

Linux, macOS:

```bash
cat data/world.tar.xz.part* > world.tar.xz
sha256sum -c data/world.sha256          # macOS: shasum -a 256 -c data/world.sha256
tar -xJf world.tar.xz                   # needs xz
```

Any system, only Python:

```python
import glob, hashlib, io, tarfile
b = b"".join(open(f, "rb").read() for f in sorted(glob.glob("data/world.tar.xz.part*")))
assert hashlib.sha256(b).hexdigest() == open("data/world.sha256").read().split()[0]
tarfile.open(fileobj=io.BytesIO(b), mode="r:xz").extractall(".", filter="data")
```

The packed file is made of two xz streams one after the other. `xz`, `tar` with xz and Python read that without help.

The data is made from OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0) and ArcticDEM (Polar Geospatial Center, CC BY 4.0). What you must write when you use it: [../LICENSES/DATA.md](../LICENSES/DATA.md).
