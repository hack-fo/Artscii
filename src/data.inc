; ------------------------------------------------------------------------------------------------ numbers
        align   4
RP      equ     $+128                   ; rbp points here while blocks and sound are computed: all of them with short addresses
c125    dd      F(0.008)                ; 1 / 125
c04     dd      F(0.4)
cHalfPi dd      F(1.5707963)
c8      dd      F(8.0)
c16th   dd      F(0.0625)
c016    dd      F(0.16)
c01     dd      F(0.01)
cRoll   dd      F(0.0016)
c37     dd      F(37.0)
c12     dd      F(12.8)
cStepU  dd      F(0.001)
c3      dd      F(3.0)
c60     dd      F(60.0)
c13     dd      F(1.3)
cNight  dd      F(44.6)
cAmb    dd      F(0.45)                 ; light that is everywhere
cInk    dd      F(0.0056)               ; from the numbers of the palette to light,
cMirror dd      F(0.002016),F(0.000896),F(0.00252)      ; and in the mirror
%ifdef SONG
cRing   dd      F(0.72),F(0.45),F(0.72) ; light rings of the tunnel: they fill the picture; green is the brightest of the three
cWall   dd      F(1.0),F(0.36),F(1.2)   ; dark walls and the lines of the room: less green, or orange turns to brown
%endif
%ifdef SONG
cTurn   dd      F(2.3283064e-10)        ; 2^-32
cBass   dd      F(1.4e-5)               ; ten notes, three bands: an octave louder than around it pushes the blocks 21 % apart
cShort  dd      F(0.05)                 ; how long a stroke is seen: 20 notes
cTwist  dd      F(0.12)                 ; a turn of the cube is over after 20; and the snare pushes the blocks 12 % apart
c256    dd      F(0.00390625)
cSwift  dd      F(0.03)                 ; the light of a kick is at the end of the rope after 33
%else
c64     dd      F(64.0)
cFade   dd      F(0.016)                ; how long the film fades
cStep   dd      F(0.000131519)          ; sixteenths in a sample, two samples (left and right) at a time
cNoise  dd      F(2.91e-11)
cTone   dd      F(0.00616)              ; the bass on 48 is an F
cBend   dd      F(3.01)
%endif
c09     dd      F(0.9)
; ---- these exist eight times each in memory (YK), the first eight have short addresses
kList:
kOne    dd      F(1.0)
kY      dd      F(-0.0037037)
kBig    dd      F(133.0)
kNear   dd      F(5.2)                  ; what is nearer is not seen; the black rim round what is near, how sharp the edge of a side is
kMin    dd      F(0.02)                 ; also how quickly the room gets dark, how soon what is bright turns white
kFog    dd      F(0.1)                  ; how quickly it gets dark
kSoft   dd      F(0.85)
kAbs    dd      7FFFFFFFh
kRing   dd      F(18.0)                 ; how thin the ring is
kX8     dd      F(0.0177777)
kGlowA:
cFloor  dd      F(25.6)                 ; how bright the glow is: A x (1 - soft) = B
kGlowB  dd      F(3.84)
kHalo:
cQuarter dd     F(0.25)                 ; the black rim round what is near
kGlow   dd      F(0.72)
kHalf   dd      F(0.5),F(-0.7)          ; (both: which way the light goes)
KN      equ     (kHalf+4-kList)/4
YP      equ     YK+128
%if $-RP > 128
%error too many numbers for short addresses
%endif
; numbers of the start
cStepX  dd      F(0.0022222)            ; how far two rays are apart
cLeft   dd      F(-0.0044444)
sStatic db      "static",0
