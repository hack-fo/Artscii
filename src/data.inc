; ------------------------------------------------------------------------------------------------ numbers
%define F(x) __float32__(x)
RP      equ     $+128                   ; rbp points here while blocks and sound are computed: all of them with short addresses
c125    dd      F(0.008)                ; 1 / 125
%ifdef SONG
%assign i (9*BARS-1)/2                  ; the same numbers for shapes that stay longer
%defstr s i
%strcat s s,".5"
%deftok s s
c35     dd      F(s)
%else
c35     dd      F(35.5)
%endif
c04     dd      F(0.4)
cHalfPi dd      F(1.5707963)
c64     dd      F(64.0)
c8      dd      F(8.0)
c16th   dd      F(0.0625)
cQuarter dd     F(0.25)
c16     dd      F(16.0)
c016    dd      F(0.16)
c09     dd      F(0.9)
cFade   dd      F(0.016)                ; how long the film fades
cStep   dd      F(0.000131519)          ; sixteenths in a sample, two samples (left and right) at a time
cNoise  dd      F(2.91e-11)
cTone   dd      F(0.00616)              ; the bass on 48 is an F
cBend   dd      F(3.01)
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
