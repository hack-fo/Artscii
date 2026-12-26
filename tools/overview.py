"""One picture for every second of a finished film on one sheet, with the second written on it.

    python tools/overview.py films/bareup_rave.mp4 sheet.jpg [every how many seconds: 1]"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import REPO, fps, frames, run


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, out, every = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.
    w, h, cols, rate = 240, 426, 10, fps(path)
    a = frames(path, w, h, grey=False)
    n = max(1, int(len(a) / rate / every))
    sheet = Image.new("RGB", (cols * (w + 4), -(-n // cols) * (h + 4)), (40, 40, 40))
    font = ImageFont.truetype(str(REPO / "engine" / "fonts" / "DejaVuSansMono-Bold.ttf"), 20)
    for j in range(n):
        im = Image.fromarray(np.array(a[min(len(a) - 1, round((j * every + .15) * rate))]))
        d, t = ImageDraw.Draw(im), f"{j * every:g} s"
        d.rectangle((0, 0, 14 + 12 * len(t), 26), fill=(0, 0, 0))
        d.text((6, 2), t, fill=(255, 235, 90), font=font)
        sheet.paste(im, ((j % cols) * (w + 4), (j // cols) * (h + 4)))
    sheet.save(out, quality=88)
    print(f"{out}: {n} pictures, {sheet.width} x {sheet.height}")


if __name__ == "__main__":
    run(main)
