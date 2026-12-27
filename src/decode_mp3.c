// decode_mp3.c - MPEG 1, 2 and 2.5 Layer III, after ISO 11172-3 and 13818-3.
//
// An MP3 is a row of frames of 1152 moments (576 at the low rates), cut into granules of 576. A granule holds the
// strength of 576 tones, from low to high. On the way back to sound:
//   huffman()   the bits become 576 small whole numbers, those become loudness: power 4/3, times the gain of their band
//   stereo()    middle and difference become left and right; or one channel with a direction
//   sound()     18 tones at a time become 18 moments of one of 32 bands (IMDCT), and the 32 bands become sound
//
// The last two are done the plain way, as matrices of cosines: a processor that adds up 16 products in one step does not
// need the clever short cuts, and the program gets short. All tables but the standard's own are worked out at the start.
//
// A frame does not know where it stands and may borrow bits from the frames before it. So all frames are listed first,
// and their bits put in one long row. Then every core can start anywhere: two granules earlier, and everything that
// carries over from one to the next is there.
#include "decode.h"
#include "decode_tables.h"
double sin(double), cos(double);
#define PI 3.14159265358979323846

enum { TREES = 17, QUICK = 9, GROUP = 32, SILENCE = 8192, DELAY = 529 };    // DELAY: moments the filters need until the first one comes out

static struct {
    Codes codes;
    float back[2][4][18][64], wave[16][64], window[16][32];
    uint8_t band[7][35];                        // widths: 22 long bands, 13 short ones
} t;

static void tables(void) {
    static const uint8_t sides[TREES] = { 2, 3, 3, 4, 4, 6, 6, 6, 8, 8, 8, 16, 16, 16, 16, 1, 1 };       // x is below this; y too, but 0 to 15 for the fours
    const int8_t *p = given;
    uint8_t left[257];
    int i, j, k, n = 0;
    for (k = 0; k < TREES; k++) {
        uint32_t code = 0;
        int length = 0, x, y, side = sides[k], high = side > 1 ? side : 16;
        for (i = 0, j = 2 * 15 * 15; j >= 0; j--) for (y = high; y--; ) for (x = 0; x < side; x++) if (x * x + y * y == j) left[i++] = (uint8_t)(x << 4 | y);
        do {
            length += *p;
            i = p++[LEAVES];
            y = left[i];
            for (; i < 256; i++) left[i] = left[i + 1];
            x = y >> 4; y &= 15;
            uint32_t second = (uint32_t)(length + !!x), more = k > 12 && k < 15 && (x == 15 || y == 15);
            uint32_t answer = second + !!y + (second << 6) + ((uint32_t)length << 12) + ((uint32_t)y << 18) + ((uint32_t)x << 22) + (more << 30);
            t.codes.leaf[n] = (uint64_t)code << 32 | answer;
            for (i = (int)((code + (1u << (32 - QUICK)) - 1) >> (32 - QUICK)); i < 1 << QUICK; i++) t.codes.quick[k][i] = length > QUICK ? 1u << 31 | (uint32_t)n : answer;
            n++;
            code += 1u << (32 - length);
        } while (code);
        t.codes.leaf[n++] = ~0ull;
    }
    p += LEAVES;
    int value = 0, d1 = -1, d2 = 1;                                         // the window, mirrored in the middle
    for (i = 0; i <= 256; i++) {
        float x = (float)value / 65536;
        t.window[i / 32][i % 32] = i & 64 ? -x : x;
        t.window[(512 - i) / 32 & 15][(512 - i) % 32] = (512 - i) & 64 ? -x : x;
        value += d1; d1 += d2;
        if (i < 254) d2 += *p++;
    }
    for (k = n = 0; k < 7; k++) for (i = j = 0; i < 35; i++) {
        int last = i == 21 ? 576 : i == 34 ? 192 : 0;
        j += t.band[k][i] = (uint8_t)(last ? last - j : 2 * (n += *p++));
        if (last) j = 0;
    }
    double root = 1;
    for (i = 1; i < 8207; i++) {
        for (k = 0; k < 8; k++) root += (i / (root * root) - root) / 3;     // the cube root, after Newton
        t.codes.power[i] = (float)(i * root);
    }
    for (k = 0; k < 4; k++) for (j = 0; j < 18; j++) for (i = 0; i < 36; i++) {
        // k: 0 = long, 1 = from long to short, 2 = three short ones, 3 = from short to long
        double w = 0;
        int m = k == 3 ? 35 - i : i, at = i - 6 - 6 * (j % 3);
        if (k != 2) w = (k == 0 || m < 18 ? sin(PI / 36 * (m + .5)) : m < 24 ? 1 : m < 30 ? sin(PI / 12 * (m - 18 + .5)) : 0) * cos(PI / 72 * (2 * i + 19) * (2 * j + 1));
        else if (at >= 0 && at < 12) w = sin(PI / 12 * (at + .5)) * cos(PI / 24 * (2 * at + 7) * (2 * (j / 3) + 1));
        float *to = &t.back[0][k][j][i + (i > 17) * 14];
        to[0] = (float)w;
        to[4 * 18 * 64] = (float)(i & 1 ? -w : w);                          // the filter bank wants every other band turned round in time
    }
    for (j = 0; j < 16; j++) for (i = 0; i < 64; i++) t.wave[j][i] = (float)cos(PI / 64 * ((16 + i) * (2 * j + 1)));
}

// ---- one granule ----------------------------------------------------------------------------------------------------
typedef struct { uint32_t head, bits; } Frame;                              // where in the file; where in the row of bits
typedef struct {
    const uint8_t *file, *row;
    const Frame *frame;
    float *out;
    long skip, total;
    int count, low, size;                                                   // low: MPEG 2, one granule a frame; size: 576 or 1152
    const uint8_t *band;
} Music;
typedef struct {                                                            // one channel of a granule
    int kind, mixed, fine, longs, bands, start;                                   // so many of the bands are long; the first tone of the others
    uint8_t width[40], scale[40], none[40];                                 // none: the value of scale that means "no direction"
} Part;
typedef struct {
    Part part[2];
    float x[2][576 + 8], over[2][32 * 24], v[2][33 * 64], pcm[2][576];
} State;

static __attribute__((noinline)) float quarter(int e) {                                               // 2 to the power of e / 4
    static const float root[4] = { 1, 1.1892071f, 1.4142136f, 1.6817928f };
    union { int i; float f; } u = { (127 + (e >> 2)) << 23 };
    return root[e & 3] * u.f;
}

// Reads one channel: `side` stands at its description, `b` at its bits.
static void huffman(const Music *m, Bits *side, Bits *b, State *s, int c, int again, int right) {
    static const uint8_t slen[16] = { 0, 1, 2, 3, 48, 17, 18, 19, 33, 34, 35, 49, 50, 51, 66, 67 };     // MPEG 1: the length in the first bands * 16 + in the last ones
    static const uint8_t bends[22] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 2, 0 };
    static const uint8_t which[32] = {          // which of the trees a table number means, + 16 * how many more bits follow a 15; 255 = all is 0
        255, 0, 1, 2, 255, 3, 4, 5, 6, 7, 8, 9, 10, 11, 255, 12, 29, 45, 61, 77, 109, 141, 173, 221, 78, 94, 110, 126, 142, 158, 190, 222 };
    static const uint8_t many[6][3][4] = {      // MPEG 2: how many scales have the 1st, 2nd.. length; long, short, mixed bands
        { { 6, 5, 5, 5 }, { 9, 9, 9, 9 }, { 6, 9, 9, 9 } },     { { 6, 5, 7, 3 }, { 9, 9, 12, 6 }, { 6, 9, 12, 6 } },
        { { 11, 10, 0, 0 }, { 18, 18, 0, 0 }, { 15, 18, 0, 0 } }, { { 7, 7, 7, 0 }, { 12, 12, 12, 0 }, { 6, 15, 12, 0 } },
        { { 6, 6, 6, 3 }, { 12, 9, 9, 6 }, { 6, 12, 9, 6 } },   { { 8, 8, 5, 0 }, { 15, 12, 9, 0 }, { 6, 18, 9, 0 } } };
    static const uint8_t digits[6][3] = { { 5, 4, 4 }, { 5, 4, 1 }, { 3, 1, 1 }, { 6, 6, 1 }, { 4, 4, 1 }, { 3, 1, 1 } };

    Part *p = &s->part[c];
    float *x = s->x[c];
    int bits = (int)get(side, 12), count = 2 * (int)get(side, 9), gain = (int)get(side, 8) - 210, code = (int)get(side, m->low ? 9 : 4);
    int table[3] = { 0 }, end[3] = { 576, 576, 576 }, less[3] = { 0 }, i, j, k, n;
    size_t last = b->pos + (size_t)bits;
    if (count > 576) count = 576;
    p->kind = p->mixed = 0;
    int first = 8, second = 22;
    if (get(side, 1)) {
        p->kind = (int)get(side, 2);
        p->mixed = (int)get(side, 1);
        for (i = 0; i < 2; i++) table[i] = (int)get(side, 5);
        for (i = 0; i < 3; i++) less[i] = 8 * (int)get(side, 3);
    } else {
        for (i = 0; i < 3; i++) table[i] = (int)get(side, 5);
        first = (int)get(side, 4) + 1; second = first + (int)get(side, 3) + 1;
    }
    for (i = n = 0; i < 22; n += m->band[i++]) {
        if (i == first) end[0] = n;
        if (i == second) end[1] = n;
    }
    if (p->kind == 2) end[0] = 9 * m->band[22];
    int bend = m->low ? 0 : (int)get(side, 1), step = 1 + (int)get(side, 1), fours = 15 + (int)get(side, 1);

    // the bands: 22 long ones, or 13 short ones for each of three moments, or a few long and then short ones
    p->longs = p->kind != 2 ? 22 : !p->mixed ? 0 : m->low ? 6 : 8;
    for (i = p->start = 0; i < p->longs; i++) p->start += p->width[i] = m->band[i];
    if (p->kind == 2) for (j = 9 * p->mixed; j < 39; j++) p->width[i++] = m->band[22 + j / 3];
    p->bands = i;

    // the scale of every band, in four groups with a length each
    int line = 0, size[4];
    if (m->low) {
        static const uint16_t from[7] = { 0, 400, 500, 0, 180, 244 };       // the ranges of `code`, each with another way to cut it up
        if (right) { p->fine = code & 1; code >>= 1; line = 3; }            // the right channel holds directions, no loudness
        while (line % 3 < 2 && code >= from[line + 1]) line++;
        code -= from[line];
        bend = line == 2;
        for (i = 3; i; i--) { size[i] = code % digits[line][i - 1]; code /= digits[line][i - 1]; }
        size[0] = code;
    } else { size[0] = size[1] = slen[code] >> 4; size[2] = size[3] = slen[code] & 15; }
    for (i = k = 0; k < 4; k++) {
        int same = again >> (3 - k) & 1 && p->kind != 2;                    // the second granule may use the scales of the first
        n = many[line][p->kind != 2 ? 0 : 1 + p->mixed][k] + (!m->low && !k && p->kind == 2 && p->mixed) * 2;
        for (; n--; i++) {
            if (!same) p->scale[i] = (uint8_t)get(b, size[k]);
            p->none[i] = (uint8_t)(m->low ? (1 << size[k]) - 1 - !size[k] : 7);
        }
    }
    for (; i < 40; i++) p->scale[i] = 0, p->none[i] = 7;

    // the numbers: pairs from up to three tables, then fours of 0 and 1
    __builtin_memset(x, 0, 576 * sizeof *x);
    for (i = k = 0; k < 3; k++) {
        int until = end[k] < count ? end[k] : count, tree = which[table[k]];
        if (until <= i) continue;
        if (tree < 255) pairs(b, x + i, (until - i) / 2, t.codes.quick[tree & 15], &t.codes, tree >> 4);
        i = until;
    }
    for (; i < 573 && b->pos < last; i += 4) {
        uint64_t w = peek(b);
        uint32_t e = t.codes.quick[fours][w >> (64 - QUICK)], used = e >> 12 & 63;
        for (k = 0; k < 4; k++) if (e >> (21 - k) & 1) x[i + k] = w << used++ >> 63 ? -1 : 1;
        b->pos += used;
        if (b->pos > last) __builtin_memset(x + i, 0, 4 * sizeof *x);       // these were not meant any more
    }
    b->pos = last;

    for (i = 0; i < p->bands; i++) {                                        // the gain of every band
        int e = p->scale[i], low = 0;
        if (i < p->longs) e += bend ? bends[i] : 0; else low = less[(i - p->longs) % 3];
        float g = quarter(gain - low - (e << step));
        for (n = p->width[i]; n--; ) *x++ *= g;
    }
}

// joint: 1 = above what the right channel holds, one channel and a direction for every band; 2 = middle and difference
static void stereo(const Music *m, State *s, int joint) {
    Part *p = &s->part[1];
    int at = 576, i, k, heard = 0, step = p->longs == p->bands ? 1 : 3;     // heard: bit 0..2 = the right channel has something at this short moment
    for (i = p->bands; i--; ) {
        int n = p->width[i], moment = i < p->longs ? 7 : 1 << (i - p->longs) % 3, from = i < p->bands - step ? i : i - step, way = p->scale[from];
        float l = .70710678f, r = l, *x = s->x[0] + (at -= n), *y = s->x[1] + at;
        for (k = 0; k < n; k++) if (y[k] != 0) heard |= moment;
        if (joint & 1 && !(heard & moment) && (m->low ? way != p->none[from] : way < 7)) {
            if (m->low) {
                l = r = 1;
                *(way & 1 ? &l : &r) = quarter(-(((way + 1) >> 1) << p->fine));
            } else {
                static const float part[7] = { 0, .21132487f, .3660254f, .5f, .6339746f, .78867513f, 1 };       // tan(way * 15 degrees) = l / r, and l + r = 1
                l = part[way]; r = 1 - l;
            }
        } else if (!(joint & 2)) continue;
        for (k = 0; k < n; k++) {
            float a = x[k], b = y[k] * .70710678f;
            x[k] = a * l + b;
            y[k] = a * r - b;
        }
    }
}

static void sound(State *s, int c) {
    static const float keep[8] = { 0.857492926f, 0.881741997f, 0.949628649f, 0.983314592f, 0.995517816f, 0.999160558f, 0.999899195f, 0.999993155f };
    static const float leak[8] = { -0.514495755f, -0.471731969f, -0.313377454f, -0.1819132f, -0.0945741925f, -0.0409655829f, -0.0141985686f, -0.00369997467f };
    Part *p = &s->part[c];
    float *x = s->x[c], line[32][24], twice[18][2], both[16][48], sum[64], *v, sorted[576], *to = sorted;
    int i, j, k;
    // short: the same tone at three moments goes side by side
    for (i = p->longs; i < p->bands; i += 3) for (k = 0; k < p->width[i]; k++, to += 3)
        for (j = 0; j < 3; j++) to[j] = x[p->start + (to - sorted) - 2 * k + j * p->width[i]];
    __builtin_memcpy(x + p->start, sorted, (size_t)(to - sorted) * sizeof *x);
    for (i = 1; i < (p->kind != 2 ? 32 : p->longs ? 2 : 1); i++)            // neighbouring bands leak into each other: undo it
        for (k = 0; k < 8; k++) {
            float *u = x + 18 * i - 1 - k, *d = x + 18 * i + k, a = *u, b = *d;
            *u = a * keep[k] - b * leak[k];
            *d = b * keep[k] + a * leak[k];
        }
    for (i = 0; i < 32; i++) {
        for (k = 0; k < 18; k++) twice[k][0] = twice[k][1] = x[18 * i + k];
        mix(sum, twice[0], 8, t.back[i & 1][p->mixed && i < 2 ? 0 : p->kind][0], 18);
        float *over = s->over[c] + 24 * i;
        for (k = 0; k < 24; k += 8) {                                       // half of it came with the last granule, half is still to come
            _mm256_storeu_ps(line[i] + k, _mm256_add_ps(_mm256_loadu_ps(sum + k), _mm256_loadu_ps(over + k)));
            _mm256_storeu_ps(over + k, _mm256_loadu_ps(sum + 32 + k));
        }
    }
    // The cosines of band 31 - i are those of band i, every other one negative. So half the rows will do: with the sum
    // of the two bands and with their difference.
    for (i = 0; i < 16; i++) for (k = 0; k < 24; k += 8) {
        __m256 a = _mm256_loadu_ps(line[i] + k), b = _mm256_loadu_ps(line[31 - i] + k), add = _mm256_add_ps(a, b), sub = _mm256_sub_ps(a, b);
        add = (__m256)_mm256_permute4x64_epi64((__m256i)add, 0xd8);         // unpack works on the two halves of a register by themselves
        sub = (__m256)_mm256_permute4x64_epi64((__m256i)sub, 0xd8);
        _mm256_storeu_ps(both[i] + 2 * k, _mm256_unpacklo_ps(add, sub));
        _mm256_storeu_ps(both[i] + 2 * k + 8, _mm256_unpackhi_ps(add, sub));
    }
    v = s->v[c];                                                            // the filter bank looks 16 steps back
    __builtin_memmove(v, v + 18 * 64, 15 * 64 * sizeof *v);
    for (i = 0; i < 18; i++) {
        mix(v + (15 + i) * 64, both[0] + 2 * i, sizeof both[0], t.wave[0], 16);
        fold(s->pcm[c] + 32 * i, v + (15 + i) * 64, t.window[0]);
    }
}

// ---- all of them ------------------------------------------------------------------------------------------------------
static void group(void *ctx, int number) {
    const Music *m = ctx;
    State s;
    __builtin_memset(&s, 0, sizeof s);
    int first = number * GROUP, f = first - 1 - m->low, g, c, i;
    for (f = f < 0 ? 0 : f; f < first + GROUP && f < m->count; f++) {
        const uint8_t *h = m->file + m->frame[f].head;
        int channels = h[3] >> 6 == 3 ? 1 : 2, joint = h[3] >> 6 == 1 ? h[3] >> 4 & 3 : 0;
        Bits side = { h + 4 + 2 * !(h[1] & 1), 64, 0 }, b = { m->row, ~(size_t)0 >> 4, 0 };
        long begin = (long)m->frame[f].bits - (long)get(&side, m->low ? 8 : 9);
        get(&side, m->low ? channels : channels == 1 ? 5 : 3);
        int again = m->low ? 0 : (int)get(&side, 4 * channels);
        b.pos = (size_t)begin * 8;
        for (g = 0; g < m->size; g += 576) {
            for (c = 0; c < channels; c++) {
                if (begin < 0) {                                            // it borrows bits from a frame that is not there
                    __builtin_memset(s.x, 0, sizeof s.x); __builtin_memset(s.part, 0, sizeof s.part);
                    joint = 0;
                    continue;
                }
                huffman(m, &side, &b, &s, c, g ? again >> (4 * (channels - 1 - c)) : 0, joint & 1 && c);
            }
            if (joint && channels == 2) stereo(m, &s, joint);
            for (c = 0; c < channels; c++) sound(&s, c);
            if (f < first) continue;                                        // only to warm up
            long at = (long)f * m->size + g - m->skip;
            for (i = 0; i < 576; i++, at++) if (at >= 0 && at < m->total) {
                m->out[2 * at] = s.pcm[0][i];
                m->out[2 * at + 1] = s.pcm[channels - 1][i];
            }
        }
    }
}

#define KIND 0xfffe0c00                         // what is the same in the head of every frame: version, layer, rate
static uint32_t head(const uint8_t *p) { return (uint32_t)(next64(p) >> 32); }
// 0 to 2 = 44100, 48000, 32000, then the same for half (MPEG 2) and a quarter (2.5) of it.
static int which_rate(uint32_t h) { return (int)(h >> 10 & 3) + 3 * (int)(2 - (((h >> 19 & 3) + 1) >> 1)); }
static int hertz(int r) { return (r % 3 ? r % 3 == 1 ? 48000 : 32000 : 44100) >> r / 3; }

// The length of the frame at byte `at`, if there is one, of the kind `like` (0 = any), and n more behind it: the pattern may
// stand anywhere by chance, but not three times in a row.
static int frame_size(const uint8_t *file, size_t bytes, size_t at, uint32_t like, int n) {
    static const uint8_t speed[2][16] = { { 0, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80 }, { 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20 } };
    if (at + 4 >= bytes) return 0;
    uint32_t h = head(file + at);
    int size = speed[~h >> 19 & 1][h >> 12 & 15] * 576000;
    if ((h & 0xffe60000) != 0xffe20000 || (h >> 19 & 3) == 1 || (h >> 10 & 3) == 3 || !size || (like && (h & KIND) != like)) return 0;
    size = size / hertz(which_rate(h)) + (int)(h >> 9 & 1);
    return n && !frame_size(file, bytes, at + (size_t)size, h & KIND, n - 1) ? 0 : size;
}

int decode_mp3(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate) {
    Music m = { .file = file };
    if (bytes >> 31) return 0;
    uint8_t *row = take(bytes * 2 + SILENCE + 64);                          // the bits of all frames without the heads; then the list of frames
    if (!row) return 0;
    Frame *list = (Frame *)(row + ((bytes + SILENCE + 7) & ~(size_t)7));
    size_t at = 0, filled = 0, seen = 0;
    uint32_t h = 0, late = 0, early = 0;
    int size, known = 0, first = 1, r;
    m.row = row; m.frame = list;
    while (at + 4 < bytes) {
        size = frame_size(file, bytes, at, h & KIND, known ? 0 : 2);
        if (!size || at + (size_t)size > bytes) { known = 0; at++; continue; }
        const uint8_t *p = file + at, *q;
        h = head(p);
        at += (size_t)size;
        known = 1;
        m.low = ~h >> 19 & 1;
        int one = (h >> 6 & 3) == 3, side = 4 + (m.low ? one ? 9 : 17 : one ? 17 : 32);
        if (first) {
            // The first frame of many files is none: it tells how many follow and what the encoder has put before and after
            // the music to fill up the first and the last frame.
            uint32_t name = head(p + side), flags = p[side + 7];
            first = 0;
            if (name == 0x58696e67 || name == 0x496e666f) {                 // "Xing", "Info"
                q = p + side + 8 + __builtin_popcount(flags & 11) * 4 + (flags & 4) * 25;
                if (q + 24 <= p + size && q[0] == 'L') {                    // "LAME", or "Lavf", "Lavc"
                    uint32_t both = head(q + 21) >> 8;
                    late = (both >> 12) + DELAY; early = both & 4095;
                }
                continue;
            }
            if (head(p + 36) == 0x56425249) continue;                       // "VBRI"
        }
        side += 2 * !(h >> 16 & 1);                                         // a checksum
        list[m.count].head = (uint32_t)(p - file);
        list[m.count++].bits = (uint32_t)filled;
        seen += (size_t)size;
        while (side < size) row[filled++] = p[side++];
    }
    r = which_rate(h);
    *rate = hertz(r);
    m.size = 1152 >> m.low;
    m.band = t.band[r == 8 ? 6 : r > 5 ? 5 : r];
    m.skip = (long)late;
    m.total = (long)m.count * m.size - m.skip - (early > DELAY ? (long)early - DELAY : 0);
    // a song, if from the first to the last frame at least a quarter is frames: around them may lie pictures of any size
    if (m.count && seen > (list[m.count - 1].head - list[0].head) / 4 && m.total > 0 && m.total <= LONGEST && (m.out = take((size_t)m.total * 8))) {
        tables();
        in_order((m.count + GROUP - 1) / GROUP, group, &m, m.out, m.total, *rate);
    }
    give(row);
    *stereo = m.out;
    *frames = m.total;
    return !!m.out;
}
