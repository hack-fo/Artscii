// Text.cs - words in the picture. There are none unless somebody asks for them: --title and --sign, or TITLE and SIGN when building.
//
// A letter is a number here: 0 to 94 are ASCII from the space on, then come the eight Faroese capitals and the eight small letters.
unsafe struct Words { public int n; public fixed byte letter[Demo.SIGN_MAX]; }
struct Line { public short from, to; public float wide; }       // letters from .. to-1

static unsafe partial class Demo
{
    public const int ALPHABET = 95 + 16, TITLE_MAX = 80, SIGN_MAX = 240, BREAK = '|' - ' ';
    static Words title_, sign_;
    public static Words* text_title => at(ref title_);
    public static Words* text_sign => at(ref sign_);

    static void text_read(Words* t, int most, byte* s)          // most: TITLE_MAX will be shown with text_dots(). What cannot be shown is left out
    {
        int accent;
        for (t->n = 0; *s != 0 && t->n < most; s++)
        {
            int c = *s >= ' ' && *s < 127 ? *s - ' ' : -1;
            // the second byte of Ð Æ Ø Á Í Ó Ú Ý; small letters have 0x20 more
            if (*s == 0xc3) for (int i = 0; i < 16; i++) if (s[1] == Table<byte>([0x90, 0x86, 0x98, 0x81, 0x8d, 0x93, 0x9a, 0x9d])[i & 7] + (i & 8) * 4) { c = 95 + i; s++; break; }
            if (c < 0 || (most == TITLE_MAX && c != 0 && c != BREAK && text_dots(c, &accent) == 0)) continue;
            t->letter[t->n++] = (byte)c;
        }
    }

    // For large letters: 6 rows of 5 dots, the highest of 30 bits is the first one. Small letters look like large ones.
    // From '!' to Z, then Ð Æ Ø. Those that are 0 are left out.
    public static uint text_dots(int c, int* accent)
    {
        if (c >= 95 + 8) c -= 8;
        if (c > 'Z' - ' ' && c < 95) c = c >= 'a' - ' ' && c <= 'z' - ' ' ? c - 32 : 0;
        *accent = c >= 95 + 3 ? 1 : 0;
        if (*accent != 0) c = Text("AIOUY"u8)[c - 95 - 3] - ' ';
        return c == 0 ? 0 : Table<uint>([
            0x318c6018, 0x37b00000, 0x15f52bea, 0x00000000, 0x33a22e60, 0x19a66f4d, 0x31800000, 0x198c630c, 0x30c63198, 0x2aefbaa0,
            0x00cf7980, 0x00000198, 0x000f7800, 0x00000318, 0x06333318, 0x3fbdef7f, 0x19c6319e, 0x3c37631f, 0x3c370c7e, 0x37bdfc63,
            0x3f8f0c7e, 0x1d8f6f6e, 0x3e3198c6, 0x1db76f6e, 0x1dbdbc6e, 0x018c0318, 0x00c60198, 0x00000000, 0x01f003e0, 0x00000000,
            0x3c331806, 0x1d1bde0f, 0x1dbdff7b, 0x3dbf6f7e, 0x1f8c630f, 0x3dbdef7e, 0x3f8f631f, 0x3f8f6318, 0x1f8c6f6f, 0x37bfef7b,
            0x318c6318, 0x06318f6e, 0x37bf7b7b, 0x318c631f, 0x37ffd631, 0x33dfde73, 0x1dbdef6e, 0x3dbdfb18, 0x1dbdedc3, 0x3dbdfb7b,
            0x1f870c7e, 0x3ff318c6, 0x37bdef6e, 0x37bdedc4, 0x231afffb, 0x37b73b7b, 0x37b718c6, 0x3e33331f, 0x1cdeb5ae, 0x1f4fd297,
            0x1fbad77e])[c < 95 ? c - 1 : c - 95 + 58];
    }

    public static int text_wide(int c)                          // how many of the 5 columns it needs
    {
        int accent, wide = 5;
        uint d = text_dots(c, &accent);
        if (d == 0) return 2;                                   // a space
        while ((d & 0x02108421u << (5 - wide)) == 0) wide--;
        return wide;
    }

    // Breaks a text into lines not wider than `most`, between words. A longer word is cut if `cut` is set; otherwise the answer is 0.
    // wide: what a letter needs; then '|' is the end of a line too. null = always 1. There is room for one Line more than there are letters.
    public static int text_lines(Words* t, float most, bool cut, delegate*<int, float> wide, Line* l)
    {
        int lines = 0, stop = wide != null ? BREAK : -1;
        for (int i = 0; i < t->n; lines++, l++)
        {
            int end = i, space = -1;
            float all = 0, before = 0;
            for (; end < t->n && t->letter[end] != stop; end++)
            {
                float w = wide != null ? wide(t->letter[end]) : 1;
                if (t->letter[end] == 0) { space = end; before = all; }
                else if (all + w > most && end > i)             // full: back to the last space
                {
                    if (space >= 0) { end = space; all = before; }
                    else if (!cut) return 0;
                    break;
                }
                all += w;
            }
            l->from = (short)i; l->to = (short)end; l->wide = all;
            i = end + (end < t->n && (t->letter[end] == 0 || t->letter[end] == stop) ? 1 : 0);
        }
        return lines;
    }
}
