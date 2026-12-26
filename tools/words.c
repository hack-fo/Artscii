// words.c - writes TITLE and SIGN of the environment as a C header: words > build/words.h
// A program does it because the command windows of Windows spoil letters like Á, and % and ! as well.
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <windows.h>
#endif

static void word(const char *name) {
    static char text[4096];
#ifdef _WIN32
    WCHAR wide_name[8], wide[1024];
    MultiByteToWideChar(CP_UTF8, 0, name, -1, wide_name, 8);
    if (GetEnvironmentVariableW(wide_name, wide, 1024) - 1u > 1022) wide[0] = 0;        // there is none, or it is too long
    WideCharToMultiByte(CP_UTF8, 0, wide, -1, text, sizeof text, 0, 0);
#else
    const char *s = getenv(name);
    snprintf(text, sizeof text, "%s", s ? s : "");
#endif
    printf("#define %s \"", name);
    for (const char *p = text; *p; p++) printf("\\%03o", (unsigned char)*p);
    printf("\"\n");
}

int main(void) { word("TITLE"); word("SIGN"); return 0; }
