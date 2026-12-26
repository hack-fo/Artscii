# makes src/mp3data.inc: python3 tools/mp3data.py decode_tables.h > src/mp3data.inc
# decode_tables.h: src/decode_tables.h of the branch realtime-asm-c, the tables of the MP3 standard.
# An adaptive binary arithmetic coder; the reader is `number` in src/mp3.inc and must ask the same questions.
import re, sys

class Coder:
    def __init__(s): s.seen = {}; s.low = 0; s.range = 1; s.n = 0
    def bit(s, where, b):
        while s.range < 1 << 31: s.range *= 2; s.low *= 2; s.n += 1
        q = s.seen.setdefault(where, [0, 0])
        no = s.range * (q[0] + 1) // (q[0] + q[1] + 2)
        if b: s.low += no; s.range -= no
        else: s.range = no
        q[b] += 1
    def number(s, first, like, sort, value):            # first guess, the number it may be like, which sort
        for n in range(first, value + 1):
            s.bit(sort + max(0, min(6, n - like + 3)) + 8 * (n > first), int(n == value))
    def end(s):                                         # as few bits as possible, whatever follows them
        for k in range(s.n + 31, -1, -1):
            v = (s.low + (1 << k) - 1) >> k
            if (v + 1 << k) <= s.low + s.range: break
        out = bytearray((s.n - k + 7) // 8)
        for i in range(s.n - k): out[i >> 3] |= (v >> (s.n - k - 1 - i) & 1) << (i & 7)
        return bytes(out)

src = open(sys.argv[1]).read()
given = [int(x) for x in re.findall(r'-?\d+', src[src.index('given[] = {') + 11:])]
LEAVES = 1410
lengths, places, widths = given[:LEAVES], given[LEAVES:2 * LEAVES], given[2 * LEAVES + 254:]
side = [2, 3, 3, 4, 4, 6, 6, 6, 8, 8, 8, 16, 16, 16, 16, 1, 1]

trees, n = [], 0                                        # per tree: length and pair of every code, from 00.. to 11..
for w in side:
    left = [(x, y) for j in range(450, -1, -1) for y in range((w if w > 1 else 16) - 1, -1, -1) for x in range(w) if x * x + y * y == j]
    tree, code, length = [], 0, 0
    while code < 1 << 32:
        length += lengths[n]; tree.append((length, left.pop(places[n]))); n += 1; code += 1 << (32 - length)
    trees.append(tree)
bands, n, p = [], 0, 0                                  # per rate: 22 long widths, 13 short ones
for k in range(7):
    row, sum_ = [], 0
    for i in range(35):
        if i in (21, 34): w = (576 if i == 21 else 192) - sum_; sum_ = 0
        else: n += widths[p]; p += 1; w = 2 * n; sum_ += w
        row.append(w)
    bands.append(row)

c = Coder()
# the small tables, in the order of SMALL in src/songvars.inc
small = [8, 9, 9, 9]
small += [100,5,4,4, 6,5,5,5, 9,9,9,9, 6,9,9,9, 25,5,4,1, 6,5,7,3, 9,9,12,6, 6,9,12,6, 3,3,1,1, 11,10,0,0, 18,18,0,0, 15,18,0,0]
small += [45,6,6,1, 7,7,7,0, 12,12,12,0, 6,15,12,0, 16,4,4,1, 6,6,6,3, 12,9,9,6, 6,12,9,6, 3,3,1,1, 8,8,5,0, 15,12,9,0, 6,18,9,0]
small += [1,2,3,4,6,8,10,13, 4,5,6,7,8,9,11,13]
order = [None, 0, 1, 2, None, 3, 4, 5, 6, 7, 8, 9, 10, 11, None, 12, 13, 14, 15, 16]
for k in order: small += [0, 0] if k is None else [15, 0] if side[k] == 1 else [side[k] - 1] * 2
last = 0
for v in small: c.number(0, last, 64, v); last = v
# the trees. The pairs that are left stand in a list, the largest x x x + y x y first
for k in order:
    if k is None: X = Y = 1; tree = [(0, (0, 0))]
    elif side[k] == 1: X, Y = 16, 1; tree = [(l, (y, 0)) for l, (x, y) in trees[k]]
    else: X = Y = side[k]; tree = trees[k]
    left = sorted(((x, y) for x in range(X) for y in range(Y)), key=lambda q: (-(q[0] ** 2 + q[1] ** 2), -q[1]))
    length = place = at = 0
    for l, pair in tree:
        i = left.index(pair); low = at | 1 << 20
        c.number(19 - ((low & -low).bit_length() - 1) if at else 0, length, 0, l)
        c.number(0, place, 16 if l == length else 32, i)
        left.pop(i); place = i; length = l; at += 1 << (19 - l)
# half the widths of the bands, as differences: 0, -1, 1, -2..
for a, b in ((0, 21), (22, 34)):
    for r in (6, 3, 4, 5, 0, 1, 2):
        z = v = 0
        for w in bands[r][a:b]:
            d = w // 2 - v; v = w // 2; q = 2 * d if d >= 0 else -2 * d - 1
            c.number(0, z, 48, q); z = q
d = c.end()
print('; made by tools/mp3data.py: the numbers of the MP3 standard, packed (see `number`)\nbPacked:')
for i in range(0, len(d), 24): print('        db      ' + ','.join(map(str, d[i:i + 24])))
