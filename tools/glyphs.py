"""Packs the outlines of the letters '!' to '~' and of the Faroese ones into src/glyphs.h (about 5 KB).   python tools/glyphs.py DejaVuSansMono-Bold.ttf

A letter is: number of contours, then for every contour its number of points and the points, two bytes each:
x * 2 + 1 if the point lies on the curve, and y + 25. The grid is 20 font units: 62 steps across a letter, 102 to an em;
at 3840x2160 a step is half a pixel. A grid of 10 costs 460 bytes more in the packed program.
Both are stored as the way from the point before (modulo 128 and 256; every contour starts at 0, 0): that packs 400 bytes better.
Needs fontTools; only for making the file, never for building the demo."""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

font = TTFont(sys.argv[1])
glyphs, names = font["glyf"], font.getBestCmap()
out, where = [], []
for code in [*range(33, 127), *map(ord, "ÐÆØÁÍÓÚÝðæøáíóúý")]:
    xy, ends, flags = glyphs[names[code]].getCoordinates(glyphs)
    where.append(len(out))
    out.append(len(ends))
    a = 0
    for e in ends:
        q = []
        for (x, y), on in zip(xy[a:e + 1], flags[a:e + 1]):
            p = (max(0, min(127, round(x / 20))) * 2 + (on & 1), round(y / 20) + 25)
            if not q or p != q[-1]:
                q.append(p)
        assert all(0 <= b < 256 for p in q for b in p) and len(q) < 256
        out.append(len(q))
        x = y = 0
        for p in q:
            out += [p[0] - x & 255, p[1] - y & 255]
            x, y = p[0] & 254, p[1]
        a = e + 1
rows = "\n".join("    " + "".join(f"{b}," for b in out[i:i + 48]) for i in range(0, len(out), 48))
text = f"""// Made by tools/glyphs.py from DejaVu Sans Mono Bold (licence: docs/LICENSE-DejaVu.txt). '!' to '~', then ÐÆØÁÍÓÚÝðæøáíóúý, {len(out)} bytes.
static const unsigned char outlines[{len(out)}] = {{
{rows}
}};
"""
root = Path(__file__).resolve().parent.parent
(root / "src/glyphs.h").write_text(text)
licence = next(n.toUnicode() for n in font["name"].names if n.nameID == 13)
(root / "docs/LICENSE-DejaVu.txt").write_text(licence.replace("\r\n", "\n").replace("\r", "\n") + "\n")
print(len(out), "bytes")
