// decode_hot.c - the same as decode_hot.asm in plain C: for NOASM=1, and to check the assembler against.
#include "decode.h"

static int rice(Bits *b, int32_t *out, int64_t step, int64_t n, int k) {
    for (; n; n--, out += step) {
        uint32_t zeros = 0;
        while (!(peek(b) >> 32)) {
            if (b->pos > b->bytes * 8) return 0;
            b->pos += 32; zeros += 32;
        }
        int z = (int)_lzcnt_u64(peek(b));
        b->pos += (size_t)z + 1;
        *out = (int32_t)((zeros + (uint32_t)z) << k | get(b, k));
    }
    return b->pos <= b->bytes * 8;
}

static void predict(int32_t *s, int64_t n, const Guess *g, int64_t pairs) {
    for (int side = 0; side < 2; side++)
        for (int64_t i = 0; i < n; i++) {
            int64_t sum = 0;
            uint32_t v = (uint32_t)s[2 * i + side];
            for (int64_t k = 0; k < 2 * pairs && k < i; k++) sum += (int64_t)(int32_t)g->c[k][side] * s[2 * (i - 1 - k) + side];
            s[2 * i + side] = (int32_t)((v >> 1 ^ -(v & 1)) + (uint32_t)((uint64_t)sum >> g->shift[side]));
        }
}

// ---- one frame of a FLAC file ------------------------------------------------------------------------------------------
typedef int32_t __attribute__((may_alias)) Whole;                           // whole numbers in the place of the later floats
// A checksum is the remainder of a division of polynomials: the bits of the data by x^16 + x^15 + x^2 + 1. What stands 128
// places further left has the remainder of itself times x^128, so sixteen bytes are folded onto the next sixteen.
static uint32_t crc_bytes(const uint8_t *p, size_t n, uint32_t c, uint32_t by) {        // the plain way, for a few bytes
    while (n--) {
        c ^= (uint32_t)*p++ << 8;
        for (int i = 0; i < 8; i++) c = c << 1 ^ (c & 0x8000 ? 0x10000 | by : 0);
    }
    return c;
}
static uint32_t crc16(const uint8_t *p, size_t n) {
    __m128i turn = _mm_set_epi8(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15), by = _mm_set_epi64x(0x1666, 0x106), x = _mm_setzero_si128();     // x^192, x^128
    uint8_t rest[16];
    for (; n >= 16; n -= 16, p += 16)
        x = _mm_shuffle_epi8(_mm_loadu_si128((const __m128i *)p), turn) ^ _mm_clmulepi64_si128(x, by, 0x00) ^ _mm_clmulepi64_si128(x, by, 0x11);
    _mm_storeu_si128((__m128i *)rest, _mm_shuffle_epi8(x, turn));
    return crc_bytes(p, n, crc_bytes(rest, 16, 0, 0x8005), 0x8005);
}

static int32_t signed_last(int32_t v) { return (int32_t)((uint32_t)v << 1) ^ v >> 31; }     // 0 -1 1 -2 2 -> 0 1 2 3 4
static int32_t get_signed(Bits *b, int n) { return n ? (int32_t)(get(b, n) << (32 - n)) >> (32 - n) : 0; }

// One channel of a frame: the first samples as they are, then how far each one is from its guess. `side` is its place
// in the guesses for predict(). step = 0: nobody wants to hear it, only find its end.
static int channel(Bits *b, Whole *s, int64_t step, int n, int bits, Guess *g, int side, int *most) {
    static const int8_t simple[4][4] = { { 1 }, { 2, -1 }, { 3, -3, 1 }, { 4, -6, 4, -1 } };
    int kind = (int)get(b, 8), order, first, zeros = 0, i, j;
    if (kind & 1) do zeros++; while (!get(b, 1) && zeros < bits);           // the lowest bits are all 0 and left out
    kind >>= 1;
    bits -= zeros;
    order = kind == 0 ? 1 : kind == 1 ? 0 : kind >= 32 ? kind - 31 : kind - 8;
    first = kind == 1 ? n : order;
    if (kind > 63 || order < 0 || (kind < 32 && order > 4) || first > n || bits < 1) return 0;
    for (i = 0; i < first; i++) s[i * step] = get_signed(b, bits);
    if (kind == 0) for (; i < n; i++) s[i * step] = 0;                      // always the same value: no difference
    if (kind >= 32) {
        int size = (int)get(b, 4) + 1;
        if ((g->shift[side] = get(b, 5)) > 15) return 0;
        for (i = 0; i < order; i++) g->c[i][side] = get_signed(b, size);
    } else for (i = 0; i < 4 && order; i++) g->c[i][side] = simple[order - 1][i];

    if (kind > 1) {                                                         // the differences, in 1, 2, 4.. parts with a k of their own
        int five = (int)get(b, 2), parts = (int)get(b, 4), size = n >> parts, done = order;
        if (five > 1 || size << parts != n || size < order) return 0;
        for (int end = size; end <= n; done = end, end += size) {
            int k = (int)get(b, 4 + five);
            if (k == (five ? 31 : 15)) {                                    // written out plainly
                for (k = (int)get(b, 5); done < end; done++) s[done * step] = signed_last(get_signed(b, k));
            } else if (b->pos > b->bytes * 8 || !rice(b, (int32_t *)s + done * step, step, end - done, k)) return 0;
        }
    }
    if (step) for (i = first; i--; ) {                                      // make the first ones differences, too, from a guess out of silence
        int64_t sum = 0;
        for (j = 0; j < i && j < order; j++) sum += g->c[j][side] * s[(i - 1 - j) * step];
        s[i * step] = signed_last((int32_t)((uint32_t)s[i * step] - (uint32_t)(sum >> g->shift[side])));
    }
    g->waste[side] = zeros;
    if (*most < order) *most = order;
    return b->pos <= b->bytes * 8;
}

// Whole numbers, left right left right.., become floats, and the difference of two channels becomes two channels again.
// left' = (left if A) + (right if B, turned round if S, plus K, by H places)
static void finish(Whole *s, int n, int mode, const int64_t *waste, float scale) {
    static const int8_t how[6][5][2] = {        // A, B, S, K, H for left and right
        { { -1, -1 }, {  0,  0 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // one channel
        { { -1,  0 }, {  0, -1 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // two
        { { -1, -1 }, {  0, -1 }, { 0, -1 }, { 0, 1 }, { 0, 0 } },          // left and difference
        { { -1,  0 }, { -1, -1 }, { 0,  0 }, { 0, 0 }, { 0, 0 } },          // difference and right
        { { -1, -1 }, { -1, -1 }, { 0, -1 }, { 1, 2 }, { 1, 1 } },          // middle and difference
    };
    const int8_t (*h)[2] = how[mode < 8 ? mode > 0 : mode - 6];
    __m256i part[6];
    for (int i = 0; i < 5; i++) part[i] = _mm256_broadcastq_epi64(_mm_cvtepi8_epi32(_mm_loadu_si32(h[i])));
    part[5] = _mm256_set_epi32((int)waste[1], (int)waste[0], (int)waste[1], (int)waste[0], (int)waste[1], (int)waste[0], (int)waste[1], (int)waste[0]);
    for (Whole last[8]; n > 0; n -= 4, s += 8) {
        Whole *p = s;
        if (n < 4) { for (int i = 0; i < 2 * n; i++) last[i] = s[i]; p = last; }                // what comes after belongs to another core
        __m256i x = _mm256_sllv_epi32(_mm256_loadu_si256((__m256i *)p), part[5]);
        __m256i a = _mm256_shuffle_epi32(x, 0xa0) & part[0], b = _mm256_shuffle_epi32(x, 0xf5) & part[1];
        b = _mm256_srav_epi32(_mm256_add_epi32(b ^ part[2], part[3]), part[4]);
        _mm256_storeu_ps((float *)p, _mm256_mul_ps(_mm256_cvtepi32_ps(_mm256_add_epi32(a, b)), _mm256_set1_ps(scale)));
        if (n < 4) for (int i = 0; i < 2 * n; i++) s[i] = last[i];
    }
}

size_t frame(const Flac *f, size_t at, int64_t want, int64_t spot[2]) {
    const uint8_t *h = f->file + at;
    if (h[0] != 0xff || (h[1] & 0xfe) != 0xf8) return 0;
    Bits b = { f->file, f->bytes, at * 8 + 32 };
    int size = h[2] >> 4, rate = h[2] & 15, mode = h[3] >> 4, more, n, c;
    if (!size || rate == 15 || mode > 10 || h[3] & 1) return 0;
    uint64_t number = get(&b, 8);                                           // written like a letter in UTF-8
    more = (int)_lzcnt_u32(~(uint32_t)(number << 24));
    if (more == 1 || more > 7) return 0;
    for (number &= 0x7fu >> more; more > 1; more--) number = number << 6 | (get(&b, 8) & 63);
    n = size == 1 ? 192 : size < 6 ? 144 << size : size < 8 ? (int)get(&b, 8 * size - 40) + 1 : 1 << size;
    if (rate > 11) get(&b, rate == 12 ? 8 : 16);
    uint32_t check = crc_bytes(h, (b.pos >> 3) - at, 0, 0x700) >> 8;
    if (check != get(&b, 8)) return 0;
    spot[0] = (int64_t)(h[1] & 1 ? number : number * (uint64_t)f->block);   // counted in samples or in frames
    spot[1] = n;
    if (want >= 0 && (spot[0] != want || want + n > f->total)) return 0;

    Whole nowhere[1], *out = want < 0 ? nowhere : (Whole *)f->out + 2 * want;
    Guess g[2] = { 0 };                                                     // the second one for what is not heard
    int good = 1, channels = mode < 8 ? mode + 1 : 2, side, most = 0;
    for (c = 0; c < channels && good; c++) {
        side = want < 0 || c > 1;                                           // the third and more are not heard
        good = channel(&b, side ? nowhere : out + c, side ? 0 : 2, n, (int)f->bits + (mode == 9 ? !c : mode > 7 && c), g + side, c & 1, &most);
    }
    b.pos = (b.pos + 7) & ~(size_t)7;
    size_t end = b.pos >> 3;
    good = good && end + 2 <= f->bytes && crc16(h, end - at) == get(&b, 16);
    if (want >= 0) {
        predict((int32_t *)out, n, g, (most + 1) / 2 + !most);
        finish(out, n, mode, g->waste, good ? 1.f / (float)(1u << (f->bits - 1)) : 0);
    }
    return good ? end + 2 - at : 0;
}

void pairs(Bits *b, float *out, int64_t n, const uint32_t *quick, const Codes *codes, int more) {
    for (; n--; out += 2) {
        uint64_t w = peek(b);
        uint32_t e = quick[w >> 55];
        if (e >> 31) {
            const uint64_t *leaf = codes->leaf + (e & 0xffff);
            while ((w | 0xffffffff) > leaf[1]) leaf++;
            e = (uint32_t)*leaf;
        }
        b->pos += e >> 12 & 63;
        for (int i = 0; i < 2; i++) {
            uint32_t v = e >> (22 - 4 * i) & 15;
            if (v == 15 && e >> 30) v += get(b, more);
            out[i] = v && get(b, 1) ? -codes->power[v] : codes->power[v];
        }
    }
}

void mix(float *sum, const float *x, int64_t step, const float *matrix, int64_t rows) {
    for (int i = 0; i < 64; i++) sum[i] = 0;
    for (; rows--; matrix += 64, x = (const float *)((const char *)x + step))
        for (int i = 0; i < 64; i++) sum[i] = __builtin_fmaf(x[i & 1], matrix[i], sum[i]);
}

void fold(float *out, const float *v, const float *window) {
    for (int j = 0; j < 32; j++) {
        float sum = 0;
        for (int i = 0; i < 16; i++) sum = __builtin_fmaf(v[-64 * i + 32 * (i & 1) + j], window[32 * i + j], sum);
        out[j] = sum;
    }
}
