; ------------------------------------------------------------------------------------------------ numbers of the ears, in the header of the file
%define H(x)    rbp-HB+x
HB      equ     $+128
c60hop  dd      F(715827.88)            ; 2^32 / 60 / HOP
cSmall  dd      F(1.0e-7)
cEvery  dd      33                      ; notes from one kick to the next, at least: so nothing flashes more than three times a second
cHush   dd      F(1000.0)               ; what is softer than this counts as silence
cSure   dd      F(2.3e16)               ; .02 x 2^60: how much of the attacks has to lie on the beat
cFollow dd      F(0.99)                 ; a stroke is one that is nearly
cNearly dd      F(0.7)                  ; as strong as the strongest of the last second,
cStroke dd      F(1200.0)               ; and not soft
cQuart  dd      0,40000000h             ; a quarter of a turn
bTimes  db      0,0,1,1,2,2,3,3         ; the beat, its half, quarter, eighth: each twice
bEar    db      127,126,125,124,123,122,121,120 ; eight filters, each half as fast as the one before: 1, 1/2, 1/4 .. as exponents
bNibble db      28,24,20,16,12,8,4,0
; What a bar sounds like: 16 steps from the first beat on, eight bands (the highest is the lowest digit), -8 to 7.
; Fitted on 1,088 published pieces in 4/4 whose bars are known.
bBar    dd      075333FE1h,072EDF100h,00EDDF00Eh,0FF00110Fh, 0DF234542h,000FEDFFEh,00000FF0Fh,0F011EDF1h
        dd      031001123h,0DE03420Eh,000FF11FEh,0E011EEFFh, 0C0320233h,0EFFFDDF1h,0F0000011h,0EFEDEFF0h

