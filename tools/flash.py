"""Counts the flashes in finished films. More than three in a second can be dangerous for people with photosensitive epilepsy.

    python tools/flash.py films/bareup_rave.mp4 [more films]
    -v   also says when they are

A flash: at least a quarter of the picture gets brighter by a tenth of full light and was darker than 80% before (after WCAG 2.3.1).
Light is the relative luminance of WCAG, added up over every pixel of 4 x 7 fields. (render.py adds up the pixel values instead, which
makes bright letters on black darker than they are: a film it kept at three can have four here.)
"with movement" also counts what gets brighter only because something moves through the picture. About 30 seconds for a film of a minute."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from numba import njit

from common import films, fps, run

W, H = 1080, 1920
_c = np.arange(256) / 255.
LIGHT = np.where(_c <= .04045, _c / 12.92, ((_c + .055) / 1.055) ** 2.4).astype(np.float32)


@njit(fastmath=True, cache=True)
def _fields(a, light, out):
    h, w, _ = a.shape
    for y in range(h):
        for x in range(w):
            out[y * 7 // h * 4 + x * 4 // w] += .2126 * light[a[y, x, 0]] + .7152 * light[a[y, x, 1]] + .0722 * light[a[y, x, 2]]


def light(path):
    """How bright the 28 fields of every picture are, 0 to 1."""
    p = subprocess.Popen([films.ffmpeg(), "-nostdin", "-v", "error", "-i", str(path), "-vf", f"scale={W}:{H}:flags=neighbor,format=rgb24", "-f", "rawvideo", "-"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, bufsize=W * H * 3)
    all_ = []
    while len(raw := p.stdout.read(W * H * 3)) == W * H * 3:
        all_.append(np.zeros(28))
        _fields(np.frombuffer(raw, np.uint8).reshape(H, W, 3), LIGHT, all_[-1])
    return np.array(all_).reshape(-1, 28) / (W * H / 28)


def main():
    from render import events
    paths = [a for a in sys.argv[1:] if a != "-v"]
    if not paths:
        sys.exit(__doc__)
    for path in paths:
        rate, said = fps(path), []
        both = [e / rate for e in events(light(path), rate)]
        for name, ev in zip(("flashes", "with movement"), both):
            worst = max([(int(((ev >= t) & (ev < t + 1)).sum()), -t) for t in ev], default=(0, 0))
            said.append(f"{name} {len(ev)}, worst second {worst[0]} (at {-worst[1]:.2f} s)")
        print(f"{Path(path).name}: {'; '.join(said)}", flush=True)
        if "-v" in sys.argv:
            print("   " + " ".join(f"{t:.2f}" for t in both[0]))


if __name__ == "__main__":
    np.seterr(all="ignore")
    run(main)
