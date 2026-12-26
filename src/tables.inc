; ------------------------------------------------------------------------------------------------ numbers that are used only once
        align   16
vLight  dd      F(-0.8),F(1.1),F(0.0)   ; where the light comes from, as seen from the camera (on a multiple of 16)
%ifdef SONG
%assign i (7*BARS-5)/2
%defstr s i
%strcat s s,".5"
%deftok s s
c25     dd      F(s)
%assign i (11*BARS-1)/2
%defstr s i
%strcat s s,".5"
%deftok s s
c43     dd      F(s)
%else
c25     dd      F(25.5)
c43     dd      F(43.5)
%endif
cYaw    dd      F(0.19634954)
c60     dd      F(60.0)
cFloor  dd      F(25.6)
cLoud   dd      F(32000.0)
cBar    dd      F(7.25e-8)              ; bars in 100 nanoseconds, at 174 beats a minute
cStepX  dd      F(0.0022222)            ; how far two rays are apart
cLeft   dd      F(-0.0044444)
sStatic db      "static",0
; a small line at the bottom right, only with nasm -DSIGN="'your text'"; counted from the space, the first letter we have
%ifdef SIGN
%strcat LINE " ",SIGN,"  "
%strlen SIGNLEN LINE
%if SIGNLEN > 90
%error the text of SIGN is longer than 87 letters
%endif
sSign:
%assign i 1
%rep SIGNLEN
%substr c LINE i
%if c < 32 || c > 126
%error SIGN: only the letters and signs of ASCII
%endif
        db      c-32
%assign i i+1
%endrep
%endif
; ------------------------------------------------------------------------------------------------ small tables
%ifdef SONG
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29, 8      ; before the first shape comes the last
%else
bRoot   db      48,38,57,43                                     ; F, D flat, A flat, E flat: two bars each
bMelody db      10,15,20,24,30,24,20,12
%endif
; the shapes, twelve bytes each, in quarters
bForm:
;               p   q  R  r    k tw flow dist  size x y z tilt (16ths)
        db      191, 2, 0,16,  0, 0, 0,38,     16,16,16, 5      ; a cloud
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29, 8      ; p = 0: the cube
        db      8,  12, 6, 3,  0,12, 2,31,     34,34, 7, 4      ; a knot, thick as an arm
        db      12, 28, 7, 3,  0, 0, 2,34,     22, 8,19, 8      ; a flat band with seven loops
        db      191, 2, 0, 9,  0, 0, 0,34,     10,36,10, 5      ; a flower
        db      40,  0, 9, 0, 96, 0, 4, 3,     32, 7,36, 0      ; a tunnel
        db      12,  8, 6, 3,  0, 8, 2,32,     26,26, 8, 8      ; another knot
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29, 8      ; the cube again
; the first bytes of a shape, as offsets of rbx
fP      equ     vForm-RB
fQ      equ     vForm-RB+4
fR      equ     vForm-RB+8
fRR     equ     vForm-RB+12
fK      equ     vForm-RB+16
%ifndef SONG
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
vSnare: VOICE   10101010h,11101100b, 11, 48, 0, 26,16,10, 0
vKick:  VOICE   04010401h,11101110b,  6, 20, 0,  0,18,16, 0
VOICEEND:
%endif
