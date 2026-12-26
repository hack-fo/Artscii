// text.h - words in the picture. There are none unless somebody asks for them: --title and --sign, or TITLE and SIGN when building.
//
// A letter is a number here: 0 to 94 are ASCII from the space on, then come the eight Faroese capitals and the eight small letters.
#ifndef TEXT_H
#define TEXT_H
#include <stdint.h>

enum { ALPHABET = 95 + 16, TITLE_MAX = 80, SIGN_MAX = 240 };
typedef struct { int n; uint8_t letter[SIGN_MAX]; } Text;
extern Text text_title, text_sign;
void text_read(Text *, int large, const char *utf8);            // large: it will be shown with text_dots(). What cannot be shown is left out

// For large letters: 6 rows of 5 dots, the highest of 30 bits is the first one. Small letters look like large ones.
uint32_t text_dots(int letter, int *accent);
int text_wide(int letter);                                      // how many of the 5 columns it needs

// Breaks a text into lines not wider than `most`, between words. A longer word is cut if `cut` is set; otherwise the answer is 0.
// wide: what a letter needs; then '|' is the end of a line too. 0 = always 1. There is room for one Line more than there are letters.
typedef struct { short from, to; float wide; } Line;            // letters from .. to-1
int text_lines(const Text *, float most, int cut, float (*wide)(int letter), Line *);
#endif
