; memory of the build with your own song
%ifndef BARS
%define BARS    16                      ; bars a shape
%endif
%if BARS < 4 || BARS & 1
%error BARS: an even number, 4 or more
%endif
FILEMAX equ     10000000h               ; 256 MB of file
PCMMAX  equ     10000000h               ; and of sound
STRIDE  equ     80000h                  ; bytes from the samples of one channel to those of the next
HEAD    equ     64                      ; so many bytes before the first sample; the first eight: how many low bits are left out
HOP     equ     100                     ; the listener takes a note 100 times a second
WIDE    equ     300                     ; it compares three seconds with the three before
NOTEMAX equ     PCMMAX/4/80             ; room for the notes, down to a rate of 8000

%macro  SONGMEM 0
vStart: resd 1                          ; the three numbers of the command line. Where to begin: first in seconds, then in notes
vTempo: resd 1
vFirst: resd 1
vFile:  resd 1                          ; where the FLAC begins
vEnd:   resd 1                          ; where the file ends, in bits
vRate:  resd 1
vBits:  resd 1
vHop:   resd 1                          ; samples in a note
vMost:  resd 1                          ; the strongest bass
vPace:  resd 1                          ; bars in a note
vClock: resd 1                          ; bars in 100 nanoseconds
vBias:  resd 1                          ; bar of the show at the start
vSong:  resd 1                          ; bars since the start
vTotal: resd 1                          ; bars to play
vLoud:  resd 1                          ; the bass right now
PLACES: resd 32
        resq 128
WEIGHTS:                                ; they stand before this
        alignb 64
SAMPLES: resb 8*STRIDE
        resb 65536
        resb 16*WIDE                    ; silence before the first note
NOTE:   resb 16*NOTEMAX
        resb 16*WIDE
        alignb 64
FILE:   resb FILEMAX
PCM:    resb PCMMAX
        resb STRIDE
%endmacro
