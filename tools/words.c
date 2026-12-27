// words.c - writes TITLE, SIGN, SONG and the text of the file PLAN of the environment as a C header: words > build/words.h
// A program does it because the command windows of Windows spoil letters like Á, and % and ! as well.
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#endif

static char text[1000];
static FILE *file;                              // of that name

static void get(const char *name) {
#ifdef _WIN32
    WCHAR wide_name[8], wide[1024];
    MultiByteToWideChar(CP_UTF8, 0, name, -1, wide_name, 8);
    if (GetEnvironmentVariableW(wide_name, wide, 1024) - 1u > 1022) wide[0] = 0;        // there is none, or it is too long
    if (!WideCharToMultiByte(CP_UTF8, 0, wide, -1, text, sizeof text, 0, 0)) text[0] = 0;
    file = name[0] == 'P' && text[0] ? _wfopen(wide, L"rb") : 0;
#else
    const char *s = getenv(name);
    snprintf(text, sizeof text, "%s", s ? s : "");
    file = name[0] == 'P' && text[0] ? fopen(text, "rb") : 0;
#endif
}
static void letter(int c) { printf("\\%03o", (unsigned char)c); }

static void word(const char *name) {
    get(name);
    if (!text[0]) return;
    printf("#define %s \"", name);
    for (const char *p = text; *p; p++) letter(*p);
    printf("\"\n");
}

int main(void) {
    word("TITLE"); word("SIGN"); word("SONG");
    get("PLAN");
    if (!text[0]) return 0;
    printf("#define PLAN \"");
    for (int c, blank = 0, comment = 0, begun = 0; file && (c = getc(file)) != EOF; ) {         // without comments and what is only there for the eye; the lines keep their numbers
        if (c == '\n') { letter(c); blank = comment = begun = 0; continue; }
        if (c == '#') comment = 1;
        if (comment) continue;
        if (c <= ' ' || c > 127) { blank = begun; continue; }
        if (blank) letter(' ');
        letter(c);
        blank = 0; begun = 1;
    }
    printf("\"\n");
    if (!file || ferror(file)) { fprintf(stderr, "PLAN: cannot read %s\n", text); return 1; }      // not there, or a folder
    return 0;
}
