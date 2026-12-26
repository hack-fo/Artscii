; ------------------------------------------------------------------------------------------------ numbers
%define F(x) __float32__(x)
RP      equ     $+128                   ; rbp points here while blocks and sound are computed: all of them with short addresses
c125    dd      F(0.008)                ; 1 / 125
c35     dd      F(35.5)
vLight  dd      F(-0.8),F(1.1)          ; where the light comes from, as seen from the camera (this must lie on a multiple of 16)
        dd      F(0.0)
c25     dd      F(25.5)
c04     dd      F(0.4)
cYaw    dd      F(0.19634954)
cHalfPi dd      F(1.5707963)
c64     dd      F(64.0)
c8      dd      F(8.0)
cFloor  dd      F(25.6)
c16th   dd      F(0.0625)
c60     dd      F(60.0)
cQuarter dd     F(0.25)
c16     dd      F(16.0)
c016    dd      F(0.16)
c09     dd      F(0.9)
cFade   dd      F(0.016)                ; how long the film fades
cStep   dd      F(0.000131519)          ; sixteenths in a sample, two samples (left and right) at a time
cNoise  dd      F(2.91e-11)
cTone   dd      F(0.00616)              ; the bass on 48 is an F
cBend   dd      F(3.01)
cLoud   dd      F(32000.0)
cBar    dd      F(7.25e-8)              ; bars in 100 nanoseconds, at 174 beats a minute
cStepX  dd      F(0.0022222)            ; how far two rays are apart
cLeft   dd      F(-0.0044444)
; ---- these exist eight times each in memory (YK), the first eight have short addresses
kList:
kOne    dd      F(1.0)
kTwo    dd      F(2.0)
kMin    dd      F(0.05)
kY      dd      F(-0.0037037)
kBig    dd      F(133.0)
kAbs    dd      7FFFFFFFh
kHalf   dd      F(0.5)
kLine   dd      F(400.0)                ; how thin a line of the room is
kFar    dd      F(0.0007)               ; how quickly it gets dark
kX8     dd      F(0.0177777)
kGlow   dd      F(0.72)
kSoft   dd      F(0.85)
kGlowA  dd      F(26.0)                 ; how bright the glow is: A x (1 - soft) = B
kGlowB  dd      F(3.9)
kWhite  dd      F(0.03)
KN      equ     ($-kList)/4
YP      equ     YK+128
sStatic db      "static",0
; the small line, counted from the space, because the first letter we have is the space
%define SIGN    "artscii by hack.fo"
%strlen SIGNLEN SIGN
sSign:
%assign i 1
%rep SIGNLEN
%substr c SIGN i
        db      c-32
%assign i i+1
%endrep
