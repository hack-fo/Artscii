"""The drawing engine of the ASCII films.

It lies in one place for all films. The code of one film lies in designs/<name>; the files in there join this package while that film is drawn,
so they can say "from .score import Span" as if they lay here."""
import hashlib
import os
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
REPO = ENGINE.parent


def _place(switch, usual):
    return Path(os.environ[switch]).resolve() if os.environ.get(switch) else usual


FONTS = _place("XMAS_FONTS", ENGINE / "fonts")
CACHE = _place("XMAS_CACHE", REPO / "cache")              # what was worked out once: the analysis of the songs, shapes, compiled code
HEARD = ENGINE / "heard"                                  # curves measured in the songs: how loud the voice, the drums and the bass are

OWN = [Path(p).resolve() for p in os.environ.get("XMAS_DESIGN", "").split(os.pathsep) if p]
__path__[:0] = [str(p) for p in OWN]

# Compiled code bakes in what these files say, so it is kept apart for every version of them.
_tag = hashlib.sha1(b"".join((ENGINE / "xmas" / f"{f}.py").read_bytes() for f in ("ctl", "kernels", "newyear", "drone"))
                    + "/".join(os.environ.get(k, d) for k, d in (("XMAS_TYPE", "12"), ("XMAS_PURE", "1"), ("XMAS_FIRST", "0"))).encode()).hexdigest()[:8]
os.environ.setdefault("NUMBA_CACHE_DIR", str(CACHE / f"compiled_{_tag}"))
