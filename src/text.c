// text.c - see text.h.
#include "text.h"
#include "demo.h"

Text text_title, text_sign;
enum { BREAK = '|' - ' ' };

static const uint8_t second[8] = { 0x90, 0x86, 0x98, 0x81, 0x8d, 0x93, 0x9a, 0x9d };     // of the two bytes of Ð Æ Ø Á Í Ó Ú Ý; small letters have 0x20 more

void text_read(Text *t, int large, const char *s) {
    for (t->n = 0; *s && t->n < (large ? TITLE_MAX : SIGN_MAX); s++) {
        int c = (uint8_t)*s, accent;
        c = c >= ' ' && c < 127 ? c - ' ' : -1;
        if ((uint8_t)*s == 0xc3) for (int i = 0; i < 16; i++) if ((uint8_t)s[1] == second[i & 7] + (i & 8) * 4) { c = 95 + i; s++; break; }
        if (c < 0 || (large && c && c != BREAK && !text_dots(c, &accent))) continue;
        t->letter[t->n++] = (uint8_t)c;
    }
}

// From '!' to Z, then Ð Æ Ø. Those that are 0 are left out.
static const uint32_t dots[61] = {
    0x318c6018, 0x37b00000, 0x15f52bea, 0x00000000, 0x33a22e60, 0x19a66f4d, 0x31800000, 0x198c630c, 0x30c63198, 0x2aefbaa0,
    0x00cf7980, 0x00000198, 0x000f7800, 0x00000318, 0x06333318, 0x3fbdef7f, 0x19c6319e, 0x3c37631f, 0x3c370c7e, 0x37bdfc63,
    0x3f8f0c7e, 0x1d8f6f6e, 0x3e3198c6, 0x1db76f6e, 0x1dbdbc6e, 0x018c0318, 0x00c60198, 0x00000000, 0x01f003e0, 0x00000000,
    0x3c331806, 0x1d1bde0f, 0x1dbdff7b, 0x3dbf6f7e, 0x1f8c630f, 0x3dbdef7e, 0x3f8f631f, 0x3f8f6318, 0x1f8c6f6f, 0x37bfef7b,
    0x318c6318, 0x06318f6e, 0x37bf7b7b, 0x318c631f, 0x37ffd631, 0x33dfde73, 0x1dbdef6e, 0x3dbdfb18, 0x1dbdedc3, 0x3dbdfb7b,
    0x1f870c7e, 0x3ff318c6, 0x37bdef6e, 0x37bdedc4, 0x231afffb, 0x37b73b7b, 0x37b718c6, 0x3e33331f, 0x1cdeb5ae, 0x1f4fd297,
    0x1fbad77e };

uint32_t text_dots(int c, int *accent) {
    if (c >= 95 + 8) c -= 8;
    if (c > 'Z' - ' ' && c < 95) c = c >= 'a' - ' ' && c <= 'z' - ' ' ? c - 32 : 0;
    *accent = c >= 95 + 3;
    if (*accent) c = "AIOUY"[c - 95 - 3] - ' ';
    return !c ? 0 : c < 95 ? dots[c - 1] : dots[c - 95 + 58];
}

int text_wide(int c) {
    int accent, wide = 5;
    uint32_t d = text_dots(c, &accent);
    if (!d) return 2;                                           // a space
    while (!(d & 0x02108421u << (5 - wide))) wide--;
    return wide;
}

int text_lines(const Text *t, float most, int cut, float (*wide)(int), Line *l) {
    int lines = 0;
    for (int i = 0; i < t->n; lines++) {
        int end = i, space = -1;
        float all = 0, before = 0;
        for (; end < t->n && !(wide && t->letter[end] == BREAK); end++) {
            float w = wide ? wide(t->letter[end]) : 1;
            if (!t->letter[end]) space = end, before = all;
            else if (all + w > most && end > i) {               // full: back to the last space
                if (space >= 0) end = space, all = before;
                else if (!cut) return 0;
                break;
            }
            all += w;
        }
        *l++ = (Line){ (short)i, (short)end, all };
        i = end + (end < t->n && (!t->letter[end] || (wide && t->letter[end] == BREAK)));
    }
    return lines;
}
