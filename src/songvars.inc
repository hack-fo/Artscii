; memory of the build with your own song
FILEMAX equ     10000000h               ; 256 MB of file
PCMMAX  equ     30000000h               ; 768 MB of sound
STRIDE  equ     80000h                  ; bytes from the samples of one channel to those of the next
HEAD    equ     64                      ; so many bytes before the first sample; the first eight: how many low bits are left out
HOP     equ     100                     ; the listener takes a note 100 times a second
NOTEMAX equ     (PCMMAX+STRIDE)/4/80             ; room for the notes, down to a rate of 8000
NS      equ     64                      ; bytes of a note
TAIL    equ     1100                    ; notes of silence before and after the song: two of the longest bars
PLACES  equ     128                     ; places in a bar
FOLDBIT equ     13                      ; 1 << FOLDBIT = NS * PLACES
NOTEAT  equ     NOTE-vars+BASE+BSS      ; NOTE as a number that can be subtracted

%macro  SONGMEM 0
SB      equ     $+128                   ; while the song is heard rbx points here
vStart: resd 1                          ; the three numbers of the command line. Where to begin: first in seconds, then in notes
vTempo: resd 1
vFirst: resd 1
vEnd:   resd 1                          ; the address of its end, in bits
vRate:  resd 1
vBits:  resd 1
vHop:   resd 1                          ; samples in a note
vPace:  resd 1                          ; bars in a note; 2^32 is a bar
vClock: resd 1                          ; notes in 100 nanoseconds
vSong:  resd 1                          ; notes since the start
vTotal: resd 1                          ; notes to play
vPhase: resq 1                          ; which part of a bar note 0 is; 2^32 is a bar
vFlow:  resd 1                          ; how far everything moves for so much loudness
vLuck:  resd 2                          ; how many loud and calm acts there were
vWork:  resd 1
        alignb 32
vTone:  resd 8                          ; how loud each band was on average
MINE2    equ     MINE+16
MINE:    resd 8                          ; bytes, 0 to 255: what belongs to this song alone. One for each number of a shape (see
                                        ; forms.inc), then MINE2 on for the rest
vCount: resd 1
ORDER:  resd 2*N+2                      ; the blocks, the nearest first
        alignb 32
vForms: resd 32                         ; the numbers of the last shape and of this one
HUES:   resd 4*16                       ; the colours of this song; with PLAN behind them those that have a name
vSquares: resd 3                        ; how many squares the walls of the room have, along each axis
vLetters: resd 1                        ; how many letters it uses
vWhirl: resd 1                          ; how the blocks fly from one shape to the next
        resq 128
WEIGHTS:                                ; they stand before this
        alignb 64
SAMPLES: resb 8*STRIDE
        resb 65536
        resb NS*TAIL
NOTE:   resb NS*NOTEMAX
        resb NS*(TAIL+1)
        ROUND (2 << FOLDBIT)
FOLD:   resb NS*PLACES                  ; (behind it one bit of the address is 1)
        resb 16*8
CUTS:   resb 16*65536                   ; what a cut is worth at every bar, see lead.inc
        resd 1
ACTS:   resd 4*65536                    ; +0 an act, +4 and +8: from which hit to which the cube is whole, +12 the act once more
ATTACK: resd NOTEMAX+TAIL+8             ; (behind what needs places that 32 divides)
        MP3MEM
        alignb 64
        resb 4096
FILE:   resb FILEMAX
PCM:    resb PCMMAX
        resb STRIDE
%endmacro

; the MP3 decoder
TREES   equ     20
ZERO    equ     64                      ; LOUD: 2 to the power of (ZERO - n) / 4
ROW     equ     FILE-4096               ; the bits of all frames in one row: always behind the place we read
BENDS   equ     0BFA55h                 ; from band 11 on, 2 bits each
SHORTS  equ     7*128
%macro  ROUND 1                         ; the next address that can be divided by this (alignb counts from the start of the section)
        resb    (-(($-vars)+BASE+BSS)) & (%1-1)
%endmacro
%macro  MP3MEM 0
        alignb 64
mStay:  resd 8                          ; the first ones have short addresses
mLeak:  resd 8
mLen:   resd 1                          ; what the file says about a channel, in the order of the file
mPairs: resd 1
mGain:  resd 1
mCode:  resd 1
mSpecial: resd 1
mKind:  resd 1
mMixed: resd 1
mTab:   resd 2
mSub:   resd 3
mPre:   resd 1
mScale: resd 1
mFours: resd 1
mFirst: resd 1                          ; the first band of the second table, of the third,
mSecond: resd 1
mLongs: resd 1                          ; the first short one
mMore:  resd 1
mSize:  resd 4
mHeard: resd 4                          ; the highest band that is not silent: three short moments, any
mKinds: resd 4
mAt:    resd 1                          ; where the next frame begins,
mEnd:   resd 1                          ; where the file ends,
mRow:   resd 1                          ; where the row of bits ends
mSide:  resd 1                          ; the next bit of the description,
mMain:  resd 1                          ; of the numbers
mLike:  resd 1
mLow:   resd 1
mTwo:   resd 1
mJoint: resd 1
mFine:  resd 1
mAgain: resd 1
mNow:   resd 1
mWide:  resd 1
mScales: resd 1
mEarly: resd 1
MB      equ mStay+128
LIST:   resb 260
SMALL:  resb 4                          ; how many bands have the same length, MPEG 1: both long and short
LINES:  resb 3*32                       ; the scales at the low rates, then the same for directions: codes / 4; what to divide them by;
                                        ; how many bands have which length: long, short, both
MORE:   resb 16                         ; how many more bits follow a 15
SIDES:  resb 2*TREES
SCALES: resq 2*42                       ; of every band of both channels: scale, direction
SEEN:   resq 64
        alignb 128
BANDS:  resd 14*32
LOUD:   resd 8208
POWER:  resq 8208
        resd 512
        ROUND 4000h
WINDOW  equ     $-4*512                 ; these three are filled in one go; the first address of WAVE can be divided by 4000h
BACK:   resd 8192
WAVE:   resd 4096
X:      resd 2*576+64
MOMENTS: resd 2*32*64+64
ROWS:   resd 2*33*64+64
        ROUND 100000h
LOOK:   resb TREES*100000h
LOOKNR  equ (LOOK-vars+BASE+BSS)>>20
ROWBIT  equ (FILE-4096-vars+BASE+BSS)*8 ; as differences: of a label itself NASM 2.16 multiplies the wrong number, without a word;
                                        ; NASM 3 refuses to multiply ROW, a name for a sum
%endmacro
