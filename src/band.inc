; ------------------------------------------------------------------------------------------------ small tables in the header of the file
; the band: in which of 32 steps it plays (two bars, the first step is the lowest bit), in which of the 8 parts of the film,
;               then: how short (16ths), how high, how much it bends itself, noise, loudness (16ths), how much the others give way;
;               and which notes of the melody (7: all, 0: only the first)
%macro VOICE 9
        dd      %1
        db      %2,%3,%4,%5,%6,%7,%8,%9
%endmacro
VOICES: VOICE   49244925h,11111111b, 13, 64, 1,  0, 6, 0, 7     ; bells
        VOICE   92492492h,11000001b, 11,128, 1,  0, 5, 0, 7     ; they are answered from above
        VOICE   00000001h,11111111b,  1, 16, 2,  0, 4, 0, 0     ; a carpet
        VOICE   00000001h,11101100b,  4,  8, 0,255, 6, 0, 0     ; a cymbal
        VOICE   55D55555h,11101110b, 32,  8, 0,255, 5, 0, 0     ; hats
        VOICE   04490401h,11101100b,  5,  8, 2,  0,14, 0, 0     ; bass
bSnare: VOICE   10101010h,11101100b, 11, 48, 0, 26,16,10, 0
bKick:  VOICE   04010401h,11101110b,  6, 20, 0,  0,18,16, 0
VOICEEND:
bRoot   db      48,38,57,43                                     ; F, D flat, A flat, E flat: two bars each
bMelody db      10,15,20,24,30,24,20,12
cLoud   dd      F(32000.0)
cBar    dd      F(7.25e-8)              ; bars in 100 nanoseconds, at 174 beats a minute
