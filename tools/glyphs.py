"""Packs the outlines of the 94 letters into src/glyphs.h (about 4 KB).   python tools/glyphs.py DejaVuSansMono-Bold.ttf

A letter is: number of contours, then for every contour its number of points and the points, two bytes each:
x * 2 + 1 if the point lies on the curve, and y + 50. The grid is 10 font units: 124 steps across a letter, 205 to an em.
Needs fontTools; only for making the file, never for building the demo."""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

font = TTFont(sys.argv[1])
glyphs, names = font["glyf"], font.getBestCmap()
out, where = [], []
for code in range(33, 127):
    xy, ends, flags = glyphs[names[code]].getCoordinates(glyphs)
    where.append(len(out))
    out.append(len(ends))
    a = 0
    for e in ends:
        q = []
        for (x, y), on in zip(xy[a:e + 1], flags[a:e + 1]):
            p = (max(0, min(127, round(x / 10))) * 2 + (on & 1), round(y / 10) + 50)
            if not q or p != q[-1]:
                q.append(p)
        assert all(0 <= b < 256 for p in q for b in p) and len(q) < 256
        out += [len(q)] + [b for p in q for b in p]
        a = e + 1
rows = "\n".join("    " + "".join(f"{b}," for b in out[i:i + 48]) for i in range(0, len(out), 48))
text = f"""// Made by tools/glyphs.py from DejaVu Sans Mono Bold (licence: docs/LICENSE-DejaVu.txt). '!' to '~', {len(out)} bytes.
static const unsigned char outlines[{len(out)}] = {{
{rows}
}};
"""
root = Path(__file__).resolve().parent.parent
(root / "src/glyphs.h").write_text(text)
licence = next(n.toUnicode() for n in font["name"].names if n.nameID == 13)
(root / "docs/LICENSE-DejaVu.txt").write_text(licence.replace("\r\n", "\n").replace("\r", "\n") + "\n")
print(len(out), "bytes")
