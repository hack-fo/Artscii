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
double sin(double), cos(double), sqrt(double);
#define PI 3.14159265358979323846

enum { TREES = 17, QUICK = 9, GROUP = 32, SILENCE = 8192, DELAY = 529 };    // DELAY: moments the filters need until the first one comes out

static struct {
    Codes codes;
    float back[2][4][18][64], wave[16][64], window[16][32], leans[2][8];
    uint8_t band[7][35];                        // widths: 22 long bands, 13 short ones
} t;

static void tables(void) {
    Bits b = { packed, sizeof packed, 0 };
    int i, j, k, n = 0;
    for (k = 0; k < TREES; k++) {
        uint32_t code = 0;
        do {
            int length = code ? 32 - __builtin_ctz(code) : 0;               // where the way branches off from the last one
            while (get(&b, 1)) length++;
            uint32_t xy = get(&b, 8), x = xy >> 4, y = xy & 15, second = (uint32_t)length + !!x, more = k > 12 && k < 15 && (x == 15 || y == 15);
            uint32_t answer = second + !!y + (second << 6) + ((uint32_t)length << 12) + (y << 18) + (x << 22) + (more << 30);
            t.codes.leaf[n] = (uint64_t)code << 32 | answer;
            for (i = (int)((code + (1u << (32 - QUICK)) - 1) >> (32 - QUICK)); i < 1 << QUICK; i++) t.codes.quick[k][i] = length > QUICK ? 1u << 31 | (uint32_t)n : answer;
            n++;
            code += length ? 1u << (32 - length) : 0;
        } while (code);
        t.codes.leaf[n++] = ~0ull;
    }
    int value = 0, d1 = -1, d2 = 1;                                         // the window, mirrored in the middle
    for (i = 0; i <= 256; i++) {
        float x = (float)value / 65536;
        t.window[i / 32][i % 32] = i & 64 ? -x : x;
        if (i) t.window[(512 - i) / 32 & 15][i ? (512 - i) % 32 : 0] = (512 - i) & 64 ? -x : x;
        value += d1; d1 += d2;
        if (i < 254) d2 += (int)get(&b, 4) - 8;
    }
    for (k = 0; k < 7; k++) for (i = j = 0; i < 35; i++) {
        int last = i == 21 ? 576 : i == 34 ? 192 : 0;
        j += t.band[k][i] = (uint8_t)(last ? last - j : 2 * (int)get(&b, 6));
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
        t.back[0][k][j][i + (i > 17) * 14] = (float)w;
        t.back[1][k][j][i + (i > 17) * 14] = (float)(i & 1 ? -w : w);        // the filter bank wants every other band turned round in time
    }
    for (j = 0; j < 16; j++) for (i = 0; i < 64; i++) t.wave[j][i] = (float)cos(PI / 64 * ((16 + i) * (2 * j + 1)));
    static const float c[8] = { -.6f, -.535f, -.33f, -.185f, -.095f, -.041f, -.0142f, -.0037f };
    for (i = 0; i < 8; i++) { t.leans[0][i] = 1 / (float)sqrt(1 + c[i] * c[i]); t.leans[1][i] = c[i] * t.leans[0][i]; }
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
    int kind, mixed, longs, bands;                                          // so many of the bands are long
    uint8_t width[40], scale[40], none[40];                                 // none: the value of scale that means "no direction"
    int top;                                                                // above this tone all is silent
} Part;
typedef struct {
    Part part[2];
    float x[2][576 + 8], over[2][32 * 24], v[2][33 * 64], pcm[2][576];
    int used[2];
} State;

static float quarter(int e) {                                               // 2 to the power of e / 4
    static const float root[4] = { 1, 1.1892071f, 1.4142136f, 1.6817928f };
    union { int i; float f; } u = { (127 + (e >> 2)) << 23 };
    return root[e & 3] * u.f;
}

// Reads one channel: `side` stands at its description, `b` at its bits. Returns the number of its bits.
static int huffman(const Music *m, Bits *side, Bits *b, Part *p, float *out, int again, int right) {
    float x[576 + 8];
    static const uint8_t slen[2][16] = { { 0, 0, 0, 0, 3, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4 }, { 0, 1, 2, 3, 0, 1, 2, 3, 1, 2, 3, 1, 2, 3, 2, 3 } };
    static const uint8_t bends[22] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 2, 0 };
    static const uint8_t extra[2][8] = { { 1, 2, 3, 4, 6, 8, 10, 13 }, { 4, 5, 6, 7, 8, 9, 11, 13 } };
    static const uint8_t many[6][3][4] = {      // MPEG 2: how many scales have the 1st, 2nd.. length; long, short, mixed bands
        { { 6, 5, 5, 5 }, { 9, 9, 9, 9 }, { 6, 9, 9, 9 } },     { { 6, 5, 7, 3 }, { 9, 9, 12, 6 }, { 6, 9, 12, 6 } },
        { { 11, 10, 0, 0 }, { 18, 18, 0, 0 }, { 15, 18, 0, 0 } }, { { 7, 7, 7, 0 }, { 12, 12, 12, 0 }, { 6, 15, 12, 0 } },
        { { 6, 6, 6, 3 }, { 12, 9, 9, 6 }, { 6, 12, 9, 6 } },   { { 8, 8, 5, 0 }, { 15, 12, 9, 0 }, { 6, 18, 9, 0 } } };
    static const uint8_t digits[6][3] = { { 5, 4, 4 }, { 5, 4, 1 }, { 3, 1, 1 }, { 6, 6, 1 }, { 4, 4, 1 }, { 3, 1, 1 } };

    int bits = (int)get(side, 12), count = 2 * (int)get(side, 9), gain = (int)get(side, 8) - 210, code = (int)get(side, m->low ? 9 : 4);
    int table[3] = { 0 }, end[3] = { 576, 576, 576 }, less[3] = { 0 }, i, j, k, n;
    size_t last = b->pos + (size_t)bits;
    if (count > 576) count = 576;
    p->kind = p->mixed = 0;
    if (get(side, 1)) {
        p->kind = (int)get(side, 2);
        p->mixed = (int)get(side, 1);
        for (i = 0; i < 2; i++) table[i] = (int)get(side, 5);
        for (i = 0; i < 3; i++) less[i] = 8 * (int)get(side, 3);
        for (end[0] = i = 0; i < 8; i++) end[0] += m->band[i];
        if (p->kind == 2) end[0] = 9 * m->band[22];
    } else {
        for (i = 0; i < 3; i++) table[i] = (int)get(side, 5);
        int first = (int)get(side, 4) + 1, second = first + (int)get(side, 3) + 1;
        for (i = n = 0; i < 22; i++) {
            if (i == first) end[0] = n;
            if (i == second) end[1] = n;
            n += m->band[i];
        }
    }
    int bend = m->low ? 0 : (int)get(side, 1), step = 1 + (int)get(side, 1), fours = 15 + (int)get(side, 1);

    // the bands: 22 long ones, or 13 short ones for each of three moments, or a few long and then short ones
    p->longs = p->kind != 2 ? 22 : !p->mixed ? 0 : m->low ? 6 : 8;
    for (i = 0; i < p->longs; i++) p->width[i] = m->band[i];
    if (p->kind == 2) for (j = p->mixed ? 3 : 0; j < 13; j++) for (k = 0; k < 3; k++) p->width[i++] = m->band[22 + j];
    p->bands = i;

    // the scale of every band, in four groups with a length each
    int line = 0, size[4];
    if (m->low) {
        if (right) line = (code >>= 1) < 180 ? 3 : code < 244 ? 4 : 5; else line = code < 400 ? 0 : code < 500 ? 1 : 2;
        code -= (int[]){ 0, 400, 500, 0, 180, 244 }[line];
        bend = line == 2;
        for (i = 3; i; i--) { size[i] = code % digits[line][i - 1]; code /= digits[line][i - 1]; }
        size[0] = code;
    } else { size[0] = size[1] = slen[0][code]; size[2] = size[3] = slen[1][code]; }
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
    __builtin_memset(x, 0, sizeof x);
    for (i = k = 0; k < 3; k++) {
        int until = end[k] < count ? end[k] : count, tree = table[k], more = 0;
        if (until <= i) continue;
        if (tree > 15) { more = extra[(tree - 16) >> 3][tree & 7]; tree = 13 + ((tree - 16) >> 3); }
        else tree -= tree > 4 ? tree > 14 ? 3 : 2 : 1;
        if (table[k] != 4 && table[k] != 14 && table[k]) pairs(b, x + i, (until - i) / 2, t.codes.quick[tree], &t.codes, more);      // 0, 4 and 14: nothing
        i = until;
    }
    for (; i < 573 && b->pos < last; i += 4) {
        uint64_t w = peek(b);
        uint32_t e = t.codes.quick[fours][w >> (64 - QUICK)], used = e >> 12 & 63;
        for (k = 0; k < 4; k++) if (e >> (21 - k) & 1) x[i + k] = w << used++ >> 63 ? -1 : 1;
        b->pos += used;
        if (b->pos > last) { for (k = 0; k < 4; k++) x[i + k] = 0; break; }                 // these were not meant any more
    }
    p->top = i;
    b->pos = last;

    const float *from = x;
    for (i = 0; i < p->bands; i++) {                                        // the gain of every band
        int e = i < p->longs ? p->scale[i] + (bend ? bends[i] : 0) : p->scale[i];
        __m256 g = _mm256_set1_ps(quarter(gain - (e << step) - (i < p->longs ? 0 : less[(i - p->longs) % 3])));
        for (n = 0; n < p->width[i]; n += 8) _mm256_storeu_ps(out + n, _mm256_mul_ps(g, _mm256_loadu_ps(from + n)));      // too far, but the next band writes there after
        from += p->width[i]; out += p->width[i];
    }
    return bits;
}

// joint: 1 = above what the right channel holds, one channel and a direction for every band; 2 = middle and difference
static void stereo(const Music *m, State *s, int joint, int fine) {
    Part *p = &s->part[1];
    int at = 576, i, k, heard = 0, step = p->longs == p->bands ? 1 : 3;     // heard: bit 0..2 = the right channel has something at this short moment
    for (i = p->bands; i--; ) {
        int n = p->width[i], moment = i < p->longs ? 7 : 1 << (i - p->longs) % 3, from = i < p->bands - step ? i : i - step, way = p->scale[from];
        float l = .70710678f, r = l, *x = s->x[0] + (at -= n), *y = s->x[1] + at;
        for (k = 0; k < n; k++) if (y[k] != 0) heard |= moment;
        if (joint & 1 && !(heard & moment) && (m->low ? way != p->none[from] : way < 7)) {
            if (m->low) {
                l = r = 1;
                *(way & 1 ? &l : &r) = quarter(-(((way + 1) >> 1) << fine));
            } else {
                l = (float)sin(PI / 12 * way); r = (float)sin(PI / 12 * (6 - way));
                float sum = l + r;
                l /= sum; r /= sum;
            }
        } else if (!(joint & 2)) continue;
        for (k = 0; k < n; k++) {
            float a = x[k], b = y[k] * .70710678f;
            x[k] = a * l + b;
            y[k] = a * r - b;
        }
    }
    int top = p->top > s->part[0].top ? p->top : s->part[0].top;
    p->top = s->part[0].top = top;
}

static void sound(State *s, int c) {
    Part *p = &s->part[c];
    float *x = s->x[c], line[32][24], twice[18][2], both[16][48], sum[64], *v, sorted[576];
    int i, j, k, n, at;
    if (p->longs < p->bands) {                                              // short: the same tone at three moments goes side by side
        for (i = at = 0; i < p->longs; i++) at += p->width[i];
        for (n = at; i < p->bands; i += 3)
            for (j = 0; j < 3; j++) for (k = 0; k < p->width[i]; k++) sorted[at + 3 * k + j] = x[n++], at += j == 2 && k == p->width[i] - 1 ? 3 * k + 3 : 0;
        for (i = 0, n = 0; i < p->longs; i++) n += p->width[i];
        for (; n < 576; n++) x[n] = sorted[n];
        p->top = 576;
    }
    for (i = 1; i < (p->kind != 2 ? 32 : p->longs ? 2 : 1); i++)            // neighbouring bands leak into each other: undo it
        for (k = 0; k < 8; k++) {
            float *u = x + 18 * i - 1 - k, *d = x + 18 * i + k, a = *u, b = *d;
            *u = a * t.leans[0][k] - b * t.leans[1][k];
            *d = b * t.leans[0][k] + a * t.leans[1][k];
        }
    int now = (p->top + 17) / 18 + 1, bands = now > s->used[c] ? now : s->used[c];     // nothing above these
    if (bands > 32) bands = 32;
    s->used[c] = now;
    __builtin_memset(line, 0, sizeof line);
    for (i = 0; i < bands; i++) {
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
        _mm256_storeu_ps(both[i] + 2 * k, _mm256_unpacklo_ps(add, sub));    // moments 0 1 4 5 | 2 3 6 7 of eight
        _mm256_storeu_ps(both[i] + 2 * k + 8, _mm256_unpackhi_ps(add, sub));
    }
    v = s->v[c];                                                            // the filter bank looks 16 steps back
    __builtin_memmove(v, v + 18 * 64, 15 * 64 * sizeof *v);
    for (i = 0; i < 18; i++) {
        mix(v + (15 + i) * 64, both[0] + 2 * ((i & ~6) | (i & 2) << 1 | (i & 4) >> 1), sizeof both[0], t.wave[0], 16);
        fold(s->pcm[c] + 32 * i, v + (15 + i) * 64, t.window[0]);
    }
}

// ---- all of them ------------------------------------------------------------------------------------------------------
static void group(void *ctx, int number) {
    const Music *m = ctx;
    State s;
    float both[2 * 576];
    __builtin_memset(&s, 0, sizeof s);
    int first = number * GROUP, f = first - 1 - m->low, g, c, i;
    for (f = f < 0 ? 0 : f; f < first + GROUP && f < m->count; f++) {
        const uint8_t *h = m->file + m->frame[f].head;
        int channels = h[3] >> 6 == 3 ? 1 : 2, joint = h[3] >> 6 == 1 ? h[3] >> 4 & 3 : 0, fine = 0;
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
                fine = m->low && joint & 1 && c ? side.data[(side.pos + 37) >> 3] >> (7 - ((side.pos + 37) & 7)) & 1 : 0;      // the lowest bit of `code`
                huffman(m, &side, &b, &s.part[c], s.x[c], g ? again >> (4 * (channels - 1 - c)) : 0, joint & 1 && c);
            }
            if (joint && channels == 2) stereo(m, &s, joint, fine);
            for (c = 0; c < channels; c++) sound(&s, c);
            long at = (long)f * m->size + g - m->skip;
            long from = at < 0 ? -at : 0, to = m->total - at < 576 ? m->total - at : 576;
            if (f < first || from >= to) continue;                          // only to warm up, or before and after the music
            for (i = 0; i < 576; i += 8) {
                __m256 l = _mm256_loadu_ps(s.pcm[0] + i), r = _mm256_loadu_ps(s.pcm[channels - 1] + i), a = _mm256_unpacklo_ps(l, r), b = _mm256_unpackhi_ps(l, r);
                _mm256_storeu_ps(both + 2 * i, _mm256_permute2f128_ps(a, b, 0x20));
                _mm256_storeu_ps(both + 2 * i + 8, _mm256_permute2f128_ps(a, b, 0x31));
            }
            __builtin_memcpy(m->out + 2 * (at + from), both + 2 * from, (size_t)(to - from) * 8);
        }
    }
}

static int frame_size(const uint8_t *h, uint32_t like, int *rate) {         // 0 = no frame begins here
    static const uint8_t speed[2][15] = { { 0, 4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40 }, { 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20 } };
    static const uint16_t hertz[3] = { 44100, 48000, 32000 };
    int v = h[1] >> 3 & 3, low = v != 3, fast = h[2] >> 4, r = h[2] >> 2 & 3;
    if (h[0] != 0xff || h[1] >> 5 != 7 || v == 1 || (h[1] >> 1 & 3) != 1 || fast == 0 || fast == 15 || r == 3) return 0;
    if (like && ((h[1] & 0xfeu) << 8 | (h[2] & 12)) != like) return 0;
    *rate = hertz[r] >> (v == 3 ? 0 : v == 2 ? 1 : 2);
    return speed[low][fast] * (low ? 576000 : 1152000) / *rate + (h[2] >> 1 & 1);
}

int decode_mp3(const uint8_t *file, size_t bytes, float **stereo, long *frames, int *rate) {
    Music m = { .file = file };
    if (bytes >> 31) return 0;
    uint8_t *row = take(bytes * 2 + SILENCE + 64);                          // the bits of all frames without the heads; then the list of frames
    if (!row) return 0;
    Frame *list = (Frame *)(row + ((bytes + SILENCE + 7) & ~(size_t)7));
    size_t at = 0, filled = 0, seen = 0;
    uint32_t like = 0, late = 0, early = 0;
    int size, known = 0, i, r;
    m.row = row; m.frame = list;
    while (at + 4 < bytes) {
        size = frame_size(file + at, like, &r);
        if (size && !known) {                                               // the pattern may stand there by chance: three frames in a row are none
            size_t next = at + (size_t)size;
            uint32_t mine = (file[at + 1] & 0xfeu) << 8 | (file[at + 2] & 12);
            for (i = 0; i < 2 && size; i++) {
                int more = next + 4 < bytes ? frame_size(file + next, mine, &r) : 0;
                if (!more) size = 0;
                next += (size_t)more;
            }
            if (size) like = mine;
        }
        if (!size || at + (size_t)size > bytes) { known = 0; at++; continue; }
        const uint8_t *h = file + at;
        int v = h[1] >> 3 & 3, one = h[3] >> 6 == 3, side = 4 + (v == 3 ? one ? 17 : 32 : one ? 9 : 17);
        if (!m.count && !known) {
            m.low = v != 3; m.size = m.low ? 576 : 1152; *rate = r;
            r = (h[2] >> 2 & 3) + 3 * (v == 3 ? 0 : v == 2 ? 1 : 2);
            i = r == 8 ? 6 : r > 5 ? 5 : r;
            // The first frame of many files is none: it tells how many follow and what the encoder has put before and after
            // the music to fill up the first and the last frame.
            uint32_t name = (uint32_t)(next64(h + side) >> 32);
            known = 1;
            if (name == 0x58696e67 || name == 0x496e666f) {                 // "Xing", "Info"
                const uint8_t *q = h + side + 8;
                q += (h[side + 7] & 1) * 4 + (h[side + 7] >> 1 & 1) * 4 + (h[side + 7] >> 2 & 1) * 100 + (h[side + 7] >> 3 & 1) * 4;
                if (q + 24 <= h + size && q[0] == 'L') {                    // "LAME", or "Lavf", "Lavc"
                    late = (uint32_t)(q[21] << 4 | q[22] >> 4) + DELAY;
                    early = (uint32_t)(q[22] & 15) << 8 | q[23];
                }
                at += (size_t)size;
                continue;
            }
            if (next64(h + 36) >> 32 == 0x56425249) { at += (size_t)size; continue; }       // "VBRI"
        }
        known = 1;
        side += 2 * !(h[1] & 1);                                            // a checksum
        list[m.count].head = (uint32_t)at;
        list[m.count++].bits = (uint32_t)filled;
        for (i = side; i < size; i++) row[filled++] = h[i];
        at += (size_t)size; seen += (size_t)size;
    }
    m.skip = (long)late;
    m.total = (long)m.count * m.size - m.skip - (early > DELAY ? (long)early - DELAY : 0);
    if (seen > bytes / 4 && m.total > 0 && m.total <= LONGEST && (m.out = take((size_t)m.total * 8))) {
        tables();
        r = file[list[0].head + 1] >> 3 & 3;
        i = (file[list[0].head + 2] >> 2 & 3) + 3 * (r == 3 ? 0 : r == 2 ? 1 : 2);
        m.band = t.band[i == 8 ? 6 : i > 5 ? 5 : i];
        par_for((m.count + GROUP - 1) / GROUP, group, &m);
    }
    give(row);
    *stereo = m.out;
    *frames = m.total;
    return !!m.out;
}
