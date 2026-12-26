# Makes src/artscii.ico: 32 x 32 dots, two colours, 326 bytes. A pink A out of scan lines, with a cursor.
import struct, sys

SIZE, INK, PAPER = 32, (0xff, 0x5a, 0xc8), (0x0c, 0x04, 0x18)

def dot(x, y):
    if y % 4 == 3 or not 3 <= y < 30: return 0             # the gaps between the lines
    if 24 <= x < 30: return y >= 26                        # cursor
    half = 1.5 + (y - 3) * .36                             # the legs of the A
    d = abs(x - 11.5)
    return d < half + 1 and (d > half - 4 or 16 <= y < 21)

rows = [[int(bool(dot(x, y))) for x in range(SIZE)] for y in range(SIZE)]
bits = b"".join(struct.pack(">I", int("".join(map(str, r)), 2)) for r in reversed(rows))   # from the bottom up
image = struct.pack("<IiiHHIIiiII", 40, SIZE, SIZE * 2, 1, 1, 0, len(bits) * 2, 0, 0, 2, 0)
for r, g, b in (PAPER, INK): image += bytes((b, g, r, 0))
image += bits + bytes(SIZE * 4)                            # the second half: nothing is see-through
open(sys.argv[1] if len(sys.argv) > 1 else "src/artscii.ico", "wb").write(
    struct.pack("<HHHBBBBHHII", 0, 1, 1, SIZE, SIZE, 2, 0, 1, 1, len(image), 22) + image)
