"""Counts the flashes in finished films. More than three in a second can be dangerous for people with photosensitive epilepsy.

    python tools/flash.py films/bareup_rave.mp4 [more films]
    -v   also says when they are

A flash: at least a quarter of the picture gets brighter by a tenth of full light and was darker than 80% before (after WCAG 2.3.1).
"with movement" also counts what gets brighter only because something moves through the picture. render.py keeps the first number at three or less
for all films with "even_out"."""
import sys
from pathlib import Path

import numpy as np

from common import fps, frames, run


def main():
    from render import events
    paths = [a for a in sys.argv[1:] if a != "-v"]
    if not paths:
        sys.exit(__doc__)
    for path in paths:
        rate, said = fps(path), []
        v = (frames(path, 4, 7).reshape(-1, 28) / 255.) ** 2.2
        both = [e / rate for e in events(v, rate)]
        for name, ev in zip(("flashes", "with movement"), both):
            worst = max([(int(((ev >= t) & (ev < t + 1)).sum()), -t) for t in ev], default=(0, 0))
            said.append(f"{name} {len(ev)}, worst second {worst[0]} (at {-worst[1]:.2f} s)")
        print(f"{Path(path).name}: {'; '.join(said)}")
        if "-v" in sys.argv:
            print("   " + " ".join(f"{t:.2f}" for t in both[0]))


if __name__ == "__main__":
    np.seterr(all="ignore")
    run(main)
