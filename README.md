# artscii, real time: assembler and C

A demo in ASCII art that runs live. Everything is drawn by the processor: no graphics card, no engine, no library. The loops that do the heavy work are hand-written x86-64 assembler (AVX2), the rest is plain C.

**Status: being written.** This page gets build steps, real speed and real size as soon as there is a program to measure.

Goals: 60 pictures a second in full HD on an ordinary 4-core processor, one small `.exe` for Windows that starts with a double click, own drum & bass track made by code, or your own song.

The films this comes from are on the [main branch](../../tree/main). The other two versions: [C#](../../tree/realtime-csharp), [assembler only](../../tree/realtime-asm).
