// decode_hot.c - the same as decode_hot.asm in plain C: for NOASM=1, and to check the assembler against.
#include "decode.h"

HOT int rice(Bits *b, int32_t *out, int64_t step, int64_t n, int k) {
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

HOT void predict(int32_t *s, int64_t n, const Guess *g, int64_t pairs) {
    for (int side = 0; side < 2; side++)
        for (int64_t i = 0; i < n; i++) {
            int64_t sum = 0;
            uint32_t v = (uint32_t)s[2 * i + side];
            for (int64_t k = 0; k < 2 * pairs && k < i; k++) sum += (int64_t)(int32_t)g->c[k][side] * s[2 * (i - 1 - k) + side];
            s[2 * i + side] = (int32_t)((v >> 1 ^ -(v & 1)) + (uint32_t)((uint64_t)sum >> g->shift[side]));
        }
}

HOT void pairs(Bits *b, float *out, int64_t n, const uint32_t *quick, const Codes *codes, int more) {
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

HOT void mix(float *sum, const float *x, int64_t step, const float *matrix, int64_t rows) {
    for (int i = 0; i < 64; i++) sum[i] = 0;
    for (; rows--; matrix += 64, x = (const float *)((const char *)x + step))
        for (int i = 0; i < 64; i++) sum[i] = __builtin_fmaf(x[i & 1], matrix[i], sum[i]);
}

HOT void fold(float *out, const float *v, const float *window) {
    for (int j = 0; j < 32; j++) {
        float sum = 0;
        for (int i = 0; i < 16; i++) sum = __builtin_fmaf(v[-64 * i + 32 * (i & 1) + j], window[32 * i + j], sum);
        out[j] = sum;
    }
}
