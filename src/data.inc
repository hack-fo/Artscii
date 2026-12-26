; ------------------------------------------------------------------------------------------------ numbers
%define F(x) __float32__(x)
c125    dd      F(0.008)                ; 1 / 125
cBar    dd      F(7.25e-8)              ; bars in 100 nanoseconds, at 174 beats a minute
cQuarter dd     F(0.25)
cKX     dd      F(0.0022222)            ; how far two samples are apart
c16th   dd      F(0.0625)
c34     dd      F(34.5)
c26     dd      F(26.5)
c18     dd      F(1.8)
c04     dd      F(0.4)
c07     dd      F(0.7)
cNod    dd      F(0.7)
c36     dd      F(36.0)
cYaw    dd      F(0.19634954)
cHalfPi dd      F(1.5707963)
c012    dd      F(0.12)
c64     dd      F(64.0)
c8      dd      F(8.0)
cFloor  dd      F(25.6)
cMirror dd      F(0.22)
cLit    dd      F(0.0625)
cRound  dd      F(6.0)
cHalf   dd      F(0.5)
c16     dd      F(16.0)
c016    dd      F(0.16)
c09     dd      F(0.9)
cAmb    dd      F(0.17)
cFade   dd      F(0.025)
cStep   dd      F(0.000263038)          ; sixteenths in a sample
cKick   dd      F(58.0)
cSnare  dd      F(140.0)
cNoise  dd      F(4.6566e-10)
cTone   dd      F(0.4925)               ; a tone of 48 is an F
cBend   dd      F(3.01)
; ---- these exist eight times each in memory (YK)
kList:
kOne    dd      F(1.0)
kTwo    dd      F(2.0)
kMin    dd      F(0.05)
kY      dd      F(-0.0037037)
kBig    dd      F(200.0)
kAbs    dd      7FFFFFFFh
kLine0  dd      F(0.3)
kLine   dd      F(400.0)                ; how thin a line of the room is
kFar    dd      F(0.035)                ; how quickly it gets dark
kX8     dd      F(0.0177777)
kInk    dd      F(0.7)
kGlow   dd      F(0.72)
kPaper  dd      F(60.0)                 ; how bright the ground behind a letter is
k255    dd      F(255.0)
kGlow2  dd      F(130.0)
kLoud   dd      F(26000.0)
KN      equ     ($-kList)/4
YP      equ     YK+128
; ---- vectors
vLight  dd      F(-0.4),F(0.6),F(0.0)   ; where the light comes from, as seen from the camera
vRoom   dd      F(1.4),F(0.18),F(0.55),0        ; colour of the lines: violet
; ---- drums: 32 steps, two bars, the first step is the lowest bit; and the parts of the film they play in
KICK    equ     04010401h
SNARE   equ     10101010h
HATS    equ     55D55555h
BASS    equ     04490401h
BELLS   equ     49244925h
HATPARTS equ    11101110b
BASSPARTS equ   11101100b
ECHO1   equ     3*3802
ECHO2   equ     4*3802
bRoot   db      48,38,57,43
bBell   db      48,57,72,96,86,72,64,57
KICKPARTS equ   11101110b
SNAREPARTS equ  11101100b
; ---- the shapes, twelve bytes each, in quarters
bForm:
;               p   q  R  r    k tw flow dist  size x y z tilt (sixteenths of that)
        db      191, 2, 0,16,  0, 0, 0,38,     16,16,16,20      ; a cloud
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29,34      ; p = 0: the cube
        db      8,  12, 6, 3,  0,12, 2,31,     34,34, 7,16      ; a knot, thick as an arm
        db      12, 28, 7, 3,  0, 0, 2,34,     22, 8,19,32      ; a flat band with seven loops
        db      40,  0, 9, 0, 96, 0, 4, 3,     32, 7,36, 0      ; a tunnel
        db      191, 2, 0, 9,  0, 0, 0,34,     10,36,10,20      ; a flower
        db      12,  8, 6, 3,  0, 8, 2,32,     26,26, 8,32      ; another knot
        db      0,   0, 0, 0,  0, 0, 0,44,     29,29,29,34      ; the cube again
bPal    db      40,   8, 86, 0                                  ; pink (blue green red), in 64ths
        db      93,   3, 19, 0                                  ; violet
        db      74,  61,  4, 0                                  ; ice
; the first bytes of a shape, as offsets of rbx
fP      equ     vForm-RB
fQ      equ     vForm-RB+4
fR      equ     vForm-RB+8
fRR     equ     vForm-RB+12
fK      equ     vForm-RB+16
