"""How often the rim of a finished film is black. On a phone a black rim looks like a bar.

    python tools/edges.py films/bareup_rave.mp4 [more films]

A rim is 5% of the picture; black means that hardly anything can be seen in it. At the end: when top and bottom are black at the same time (seconds)."""
import sys
from pathlib import Path

import numpy as np

from common import frames, run


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for path in sys.argv[1:]:
        a = frames(path, 108, 192, every=10)
        dark = {k: (v > 14).mean((1, 2)) < .25 for k, v in dict(top=a[:, :9], bottom=a[:, -9:], left=a[:, :, :5], right=a[:, :, -5:]).items()}
        runs = []
        for t in np.flatnonzero(dark["top"] & dark["bottom"]) / 10:
            if runs and t - runs[-1][1] < .35:
                runs[-1][1] = t
            else:
                runs.append([t, t])
        print(f"{Path(path).name}: black rim: " + "  ".join(f"{k} {100 * d.mean():.0f}%" for k, d in dark.items())
              + f"  | top and bottom at once {100 * (dark['top'] & dark['bottom']).mean():.0f}%: " + " ".join(f"{x:.1f}-{y:.1f}" for x, y in runs if y - x > .25))


if __name__ == "__main__":
    run(main)
