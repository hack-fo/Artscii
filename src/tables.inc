; ------------------------------------------------------------------------------------------------ small tables
bRoot   db      48,38,57,43                                     ; F, D flat, A flat, E flat: two bars each
bMelody db      10,15,20,24,30,24,20,12
; the shapes, twelve bytes each, in quarters
bForm:
;               p   q  R  r    k tw flow dist  size x y z tilt (16ths)
        db      191, 2, 0,16,  0, 0, 0,38,     16,16,16, 5      ; a cloud
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29, 8      ; p = 0: the cube
        db      8,  12, 6, 3,  0,12, 2,31,     34,34, 7, 4      ; a knot, thick as an arm
        db      12, 28, 7, 3,  0, 0, 2,34,     22, 8,19, 8      ; a flat band with seven loops
        db      40,  0, 9, 0, 96, 0, 4, 3,     32, 7,36, 0      ; a tunnel
        db      191, 2, 0, 9,  0, 0, 0,34,     10,36,10, 5      ; a flower
        db      12,  8, 6, 3,  0, 8, 2,32,     26,26, 8, 8      ; another knot
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29, 8      ; the cube again
; the first bytes of a shape, as offsets of rbx
fP      equ     vForm-RB
fQ      equ     vForm-RB+4
fR      equ     vForm-RB+8
fRR     equ     vForm-RB+12
fK      equ     vForm-RB+16
; the band: in which of 32 steps it plays (two bars, the first step is the lowest bit), in which of the 8 parts of the film,
;               then: how short (16ths), how high, how much it bends itself, noise, loudness (16ths), how much the others give way;
;               and which notes of the melody (7: all, 0: only the first)
%macro VOICE 9
        dd      %1
        db      %2,%3,%4,%5,%6,%7,%8,%9
%endmacro
VOICES: VOICE   49244925h,11111111b, 13, 64, 1,  0, 6, 0, 7     ; bells
        VOICE   00000001h,11111111b,  1, 16, 2,  0, 4, 0, 0     ; a carpet
        VOICE   55D55555h,11101110b, 32,  8, 0,255, 5, 0, 0     ; hats
        VOICE   04490401h,11101100b,  5,  8, 2,  0,14, 0, 0     ; bass
vSnare: VOICE   10101010h,11101100b, 11, 48, 0, 26,16,10, 0
vKick:  VOICE   04010401h,11101110b,  6, 20, 0,  0,18,16, 0
VOICEEND:
