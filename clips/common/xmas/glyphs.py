"""Character images, density ramps and the outline-to-character table."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .ctl import CH, CW, SX, SY

FONT = str(Path(__file__).resolve().parents[2] / "common" / "xmas" / "fonts" / "DejaVuSansMono-Bold.ttf")
ASCII = [chr(c) for c in range(32, 127)]
BLOCKS = [" ", "░", "▒", "▓", "█", "▀", "▄", "▌", "▐"]
EXTRA = ["ø"]
SHEET = ASCII + BLOCKS[1:] + EXTRA

# One density ramp per material, so needles look like needles and glass like glass.
RAMPS = {
    0: " .,'~;/\\|<>YvVX%&W#M",        # needles
    1: " .:|!I[]H#",                   # trunk
    2: " .-~=+*xX#$",                  # tinsel
    3: " .:+x*X%#@",                   # star
    4: " .:=+HE#B@",                   # presents
    5: " .:+oxO*0@",                   # bulbs
    6: " .:coeO08Q@",                  # baubles
    7: " .`'*+*",                      # snow
    8: " .,:~;*oxX#",                   # floor
    9: " .'`:+x*X#",                   # sparks
    10: " .`:-+=*",                    # backdrop
    11: " .:-=+*xX#",                  # light trails
    12: " .:+*%#&@",                   # the crowd
    13: " .:=+xO0%#@",                 # LEDs and painted things
    14: " .':;!|lIH",                   # northern lights
}


@lru_cache(None)
def atlas(k=1):
    """Every character as an image, at k times the normal size."""
    w, h = CW * k, CH * k
    font = ImageFont.truetype(FONT, CH * k)
    foot = CH * 4 // 5 * k
    out = np.zeros((len(SHEET), h, w), np.float32)
    for i, ch in enumerate(ASCII):
        im = Image.new("L", (w, h))
        ImageDraw.Draw(im).text((0, foot), ch, font=font, fill=255, anchor="ls")
        out[i] = np.asarray(im, np.float32) / 255
    y, x = np.mgrid[:h, :w] // k
    bx, by = x // (CW // 3), y // (CW // 3)
    up, dn, lf, rt = CH * 8 // 15 * k, CH * 7 // 15 * k, CW * 5 // 9 * k, CW * 4 // 9 * k
    base = len(ASCII)
    out[base + 0] = np.where((bx + by * 2) % 3 == 0, .72, .10)
    out[base + 1] = np.where((bx + by) % 2 == 0, .90, .22)
    out[base + 2] = np.where((bx + by * 2) % 3 == 1, .45, .98)
    out[base + 3] = 1
    out[base + 4, :up] = 1
    out[base + 5, dn:] = 1
    out[base + 6, :, :lf] = 1
    out[base + 7, :, rt:] = 1
    for i, ch in enumerate(EXTRA):
        im = Image.new("L", (w, h))
        ImageDraw.Draw(im).text((0, foot), ch, font=font, fill=255, anchor="ls")
        out[len(SHEET) - len(EXTRA) + i] = np.asarray(im, np.float32) / 255
    return out


def index(ch):
    return SHEET.index(ch)


@lru_cache(None)
def tile(ch, nx=16, ny=15):
    """Where to dive into a letter: the inked spot, on a grid of nx x ny, nearest its middle."""
    a = atlas(8)[index(ch)]
    h, w = a.shape
    on = np.array([[a[int((j + .5) / ny * h), int((i + .5) / nx * w)] for i in range(nx)] for j in range(ny)]) > .42
    j, i = np.nonzero(on)
    cy, cx = j.mean(), i.mean()
    solid = np.array([on[max(0, b - 1):b + 2, max(0, c - 1):c + 2].mean() for b, c in zip(j, i)])
    k = (np.hypot((i - cx) / nx, (j - cy) / ny) - .35 * solid).argmin()
    return int(i[k]), int(j[k])


@lru_cache(None)
def ramps(levels=20):
    ink = atlas().mean((1, 2))
    table = np.zeros((len(RAMPS), levels), np.int32)
    for k, s in RAMPS.items():
        ids = sorted({index(c) for c in s}, key=lambda i: ink[i])
        d = ink[ids]
        # Even steps of ink rather than even steps through the string.
        want = np.linspace(0, 1, levels) ** 1.15 * d[-1]
        table[k] = [ids[int(np.abs(d - w).argmin())] for w in want]
        table[k][1:] = np.where(table[k][1:] == 0, ids[1], table[k][1:])
    return table


@lru_cache(None)
def shape_lut():
    """Best character for each of the 32768 on/off patterns of a 3 x 5 cell."""
    n = len(ASCII)
    m = 1 if CH % SY == 0 else 5
    a = atlas(m)[:n].reshape(n, SY, CH * m // SY, SX, CW * m // SX).mean((2, 4)).reshape(n, -1)
    g = np.clip(a / .72, 0, 1)
    bits = ((np.arange(1 << 15)[:, None] >> np.arange(15)) & 1).astype(np.float32)
    # Missing light costs a little less than ink outside the outline.
    w_on, w_off = 1.0, 1.25
    cost = ((bits * w_on) @ ((1 - g) ** 2).T.astype(np.float32)) + (((1 - bits) * w_off) @ (g ** 2).T.astype(np.float32))
    cost[1:, 0] = 1e9
    return cost.argmin(1).astype(np.int32)


@lru_cache(None)
def coverage():
    """How much of each of the 3 x 5 parts of its cell every character inks."""
    m = 1 if CH % SY == 0 else 5
    A = atlas(m)
    return np.clip(A.reshape(len(A), SY, CH * m // SY, SX, CW * m // SX).mean((2, 4)).reshape(len(A), -1) / .72, 0, 1).astype(np.float32)


def words(s):
    return np.array([index(c) for c in s], np.int32)
