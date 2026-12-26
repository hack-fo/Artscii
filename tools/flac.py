# flac.py IN.wav OUT.flac: 16 bits, two channels, as it comes from --wav. Only for tests: differences of the second order, one number of low bits a block
import array, sys
x = array.array('h', open(sys.argv[1], 'rb').read()[44:])
n, B = len(x) // 2, 4096


def crc(b, top, poly):  # the decoder of artscii does not look at them, others do
    c = 0
    for v in b:
        c ^= v << top - 8
        for _ in range(8):
            c = (c << 1 ^ (poly if c >> top - 1 else 0)) & (1 << top) - 1
    return c.to_bytes(top // 8, 'big')


out = [b'fLaC' + bytes([128, 0, 0, 34]) + (B << 16 | B).to_bytes(4, 'big') + bytes(6)
       + (44100 << 44 | 1 << 41 | 15 << 36 | n).to_bytes(8, 'big') + bytes(16)]
for k in range(0, n, B):
    m, i = min(B, n - k), k // B
    num = [i] if i < 128 else [192 | i >> 6, 128 | i & 63]
    head = bytes([255, 0xF8, 0x79, 0x18, *num]) + (m - 1).to_bytes(2, 'big')
    bits = []
    for c in 0, 1:
        s = x[2 * k + c:2 * (k + m) + c:2]
        d = [v * 2 if v >= 0 else -v * 2 - 1 for v in (a - 2 * b + e for a, b, e in zip(s[2:], s[1:], s))]
        low = min(14, max(0, (sum(d) // max(1, len(d))).bit_length() - 1))
        bits += ['00010100'] + [format(v & 65535, '016b') for v in s[:2]] + ['000000', format(low, '04b')]
        bits += ['0' * (v >> low) + format(1 << low | v & (1 << low) - 1, 'b') for v in d]
    b = ''.join(bits)
    b += '0' * (-len(b) % 8)
    f = head + crc(head, 8, 7) + int(b, 2).to_bytes(len(b) // 8, 'big')
    out.append(f + crc(f, 16, 0x8005))
open(sys.argv[2], 'wb').write(b''.join(out))
