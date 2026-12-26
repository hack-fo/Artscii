"""One film's own code. What all films have in common lies in clips/common/xmas and is found there."""
import hashlib
import os
from pathlib import Path

_here = Path(__file__).resolve().parent
_common = _here.parents[1] / "common" / "xmas"
if _here != _common:
    __path__.append(str(_common))


def _file(name):
    return _here / name if (_here / name).exists() else _common / name


# Compiled code bakes in what these files say, so it is kept apart for every version of them.
_tag = hashlib.sha1(b"".join(_file(f).read_bytes() for f in ("ctl.py", "kernels.py", "newyear.py", "drone.py")) + os.environ.get("XMAS_TYPE", "12").encode()).hexdigest()[:8]
os.environ.setdefault("NUMBA_CACHE_DIR", str(_here.parents[2] / "engine" / "cache" / f"compiled_{_tag}"))
