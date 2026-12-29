; ------------------------------------------------------------------------------------------------ the shapes for your own song
; Two lines a shape, 16 numbers each. The first: the numbers as they are at least. The second: what is added to them, times a number
; from 0 to 1 that belongs to the song (see MINE in songvars.inc); it may be negative. So no two songs get the same shape.
; Rope:    p, q  turns round the axis and through the hole, in quarters: only multiples of 4 close it. R, r: the two circles; k: height
;          tw    how far it is twisted, in quarters    flow  how fast it runs    sizes in 1/16 tilt in 1/16
; Cube:    q     so many blocks along an edge          tw 1  layers turn (the lead says when)
; Columns: p     500 / arms + how far these are bent   q     how far their wave is wound     k     arms of the wave
;          tilt  how much higher the columns are at the edge than in the middle
; Tunnel:  p     400 / corners + how far it is twisted q     so many cubes along an edge in the middle
; dist, pitch, spin, sway: the camera
FORM    equ     32
HOW     equ     28                      ; where a shape made for a song has this
LOUDS   equ     16                      ; the first ones are for loud acts, then so many for calm ones, then the cubes
CALMS   equ     16
CUBE1   equ     LOUDS+CALMS
RELATED equ     111111b<<20 | 11111b<<6  ; tunnels and columns: a tunnel fills the picture, columns mix their colours
bForm:
;               p   q  R  r    k tw flow how           size x y z tilt  dist pitch spin sway
        ; ropes
        db        8, 12,  6,  3,    0,  4,  1, 0,              22, 22,  9,  3,   27, 24, 10,  6     ; 0 trefoil
        db        0,  0,  0,  0,    0, 12,  3, 0,              12, 12,  2,  6,    3,  6,  6,  4
        db        8, 20,  7,  2,    0,  4,  1, 0,              15, 15,  9,  2,   27, 28, 10,  6     ; 1 five leaves
        db        0,  0,  0,  1,    0, 12,  3, 0,               8,  8,  2,  4,    3,  6,  6,  4
        db       12, 16,  6,  3,    0,  4,  1, 0,              16, 16, 10,  3,   27, 24, 10,  6     ; 2 three rounds, four times through the hole
        db        0,  0,  0,  0,    0, 12,  3, 0,               8,  8,  2,  6,    3,  6,  6,  4
        db        4,  0,  7,  0,    0,  4,  1, 0,              46, 46,  9,  3,   28, 22, 10,  6     ; 3 one thick ring, twisted
        db        0,  0,  1,  0,    0, 12,  3, 0,              20, 20,  2,  6,    3,  6,  6,  4
        db        8, 12,  6,  3,    0,  2,  1, 0,              34,  9, 12,  3,   27, 22, 10,  6     ; 4 ribbon
        db        0,  0,  0,  0,    0,  8,  3, 0,              12,  3,  2,  6,    3,  6,  6,  4
        db        8, 28,  8,  2,    0,  4,  1, 0,              12, 12,  9,  2,   28, 28, 10,  6     ; 5 seven leaves
        db        0,  0,  0,  0,    0, 12,  3, 0,               6,  6,  2,  4,    3,  6,  6,  4
        ; tunnels
        db      100,  3,  9,  0,   96,  0,  5, STAY+TUNNEL,     8, 34,185, 25,   48,  0,  0,  0     ; 6 four walls
        db        0,  0,  0,  0,    0,  0,  4, 0,               0,  0,  0,  0,    0,  0,  0,  0
        db      133,  3,  7,  0,   96,  0,  5, STAY+TUNNEL,     8, 38,250, 25,   48,  0,  0,  0     ; 7 three walls
        db        1,  0,  0,  0,    0,  0,  4, 0,               0,  0,  0,  0,    0,  0,  0,  0
        db       67,  3, 10,  0,   96,  0,  5, STAY+TUNNEL,     8, 50,120, 25,   48,  0,  0,  0     ; 8 six walls
        db        3,  0,  0,  0,    0,  0,  4, 0,               0,  0,  0,  0,    0,  0,  0,  0
        db       80,  2,  9,  0,   96,  0,  5, STAY+TUNNEL,     8, 44,125, 25,   48,  0,  0,  0     ; 9 five walls
        db        5,  0,  0,  0,    0,  0,  4, 0,               0,  0,  0,  0,    0,  0,  0,  0
        db       50,  3, 10,  0,   96,  0,  5, STAY+TUNNEL,     8, 40,120, 25,   48,  0,  0,  0     ; 10 eight walls
        db        2,  0,  0,  0,    0,  0,  4, 0,               0,  0,  0,  0,    0,  0,  0,  0
        ; spikes
        db      191,  2,  0,  7,    0,  0,  0, BURST,           9, 56,  9,  8,   28,  2, 10,  0     ; 11 long and thin
        db        0,  0,  0,  1,    0,  2,  0, 0,               6, 24,  6, 12,    3,  6, 10,  8
        db      191,  2,  0,  8,    0,  0,  0, BURST,          22, 12, 22,  8,   28,  2, 10,  0     ; 12 a ball of tiles
        db        0,  0,  0,  1,    0,  0,  0, 0,               6, 16,  6, 12,    3,  6, 10,  8
        db      191,  4,  8,  3,    0,  0,  0, BURST,          16, 20, 16,  5,   29, 18, 10,  0     ; 13 a ring of them
        db        0,  0,  0,  1,    0,  0,  0, 0,              10, 20, 10,  6,    3,  6, 10,  4
        db       42,  2,  0,  7,    0,  0,  0, BURST,          30, 40,  6,  8,   28,  2, 10,  0     ; 14 twelve blades
        db        2,  0,  0,  1,    0,  0,  0, 0,               6, 16,  4, 12,    3,  6, 10,  8
        db       23,  2,  0,  8,    0,  0,  0, BURST,          32, 16, 26,  8,   31,  2, 10,  0     ; 15 a ball, one band goes round it
        db        0,  0,  0,  1,    0,  0,  0, 0,              16, 12,  4, 12,    3,  6, 10,  8
        ; ---- calm: cubes that whirl
        db        0,  3,  0,  0,    0,  0,  0, CUBIC+LOOSE,    46, 46, 46,  0,   39,  6, 12,  0     ; 16
        db        0,  0,  0,  0,    0,  0,  0, 0,              10, 10, 10,  4,    4,  4,  8,  8
        db        0,  5,  0,  0,    0,  0,  0, CUBIC+LOOSE,    24, 24, 24,  0,   39,  4, 12,  0     ; 17 all 125
        db        0,  0,  0,  0,    0,  0,  0, 0,               4,  6,  6,  4,    4,  4,  8,  8
        db        0,  3,  0,  0,    0,  0,  0, CUBIC+LOOSE,    44, 12, 60,  0,   41,  4, 12,  0     ; 18 planks
        db        0,  0,  0,  0,    0,  0,  0, 0,              10, 10, 10,  4,    4,  4,  8,  8
        db        0,  4,  0,  0,    0,  0,  0, CUBIC+LOOSE,    28, 46, 12,  0,   39,  4, 12,  0     ; 19 64 sticks
        db        0,  0,  0,  0,    0,  0,  0, 0,               4, 10,  8,  4,    4,  4,  8,  8
        ; columns
        db      191,  8, 18,  0,    3,  0,  0, UP+STAY+FIELD,  20, 30, 20,  0,   33, 12,  4,  0     ; 20 sunflower
        db        0,  8,  0,  0,    3,  0,  0, 0,               6, 20,  6,  0,    3,  5,  6,  0
        db      170,  8, 18,  0,    3,  0,  0, UP+STAY+FIELD,  20, 16, 20,  0,   33, 12,  4,  0     ; 21 three arms
        db        3,  8,  0,  0,    3,  0,  0, 0,               6,  0,  6, 80,    3,  5,  6,  0
        db      191, 20, 18,  0,    0,  0,  0, UP+STAY+FIELD,  20, 16, 20,  0,   33, 12,  4,  0     ; 22 rings that run
        db        0, 12,  0,  0,    0,  0,  0, 0,               6, 20,  6, 40,    3,  5,  6,  0
        db      127,  8, 18,  0,    1,  0,  0, UP+STAY+FIELD,  20, 16, 20, 40,   33, 12,  4,  0     ; 23 four arms, a bowl
        db        3,  8,  0,  0,    3,  0,  0, 0,               6,  0,  6, 60,    3,  5,  6,  0
        db      191,  8, 18,  0,    1,  0,  0, UP+STAY+FIELD,  20,120, 20,  0,   36, 10,  4,  0     ; 24 a hill
        db        0,  8,  0,  0,    3,  0,  0, 0,               6,  0,  6,-120,    3,  5,  6,  0
        db       51,  8, 18,  0,    2,  0,  0, UP+STAY+FIELD,  20, 30, 20,  0,   33, 12,  4,  0     ; 25 ten arms
        db        1,  8,  0,  0,    3,  0,  0, 0,               6, 30,  6,  0,    3,  5,  6,  0
        ; towers
        db      170,  0,  9,  0,   46,  0,  1, UP+STAY+SPLIT,  46, 14, 46,  0,   32,  1, 12,  0     ; 26 three strands
        db        4,  0,  2,  0,    0, 12,  3, 0,               8,  0,  8,  0,    3,  3,  8,  0
        db      255,  0,  9,  0,   46,  0,  1, UP+STAY+SPLIT,  60, 14, 60,  0,   32,  1, 12,  0     ; 27 two
        db        3,  0,  2,  0,    0, 12,  3, 0,              14,  0, 14,  0,    3,  3,  8,  0
        db      128,  0, 10,  0,   46,  0,  1, UP+STAY+SPLIT,  32, 18, 32,  0,   32,  1, 12,  0     ; 28 four
        db        4,  0,  2,  0,    0, 12,  3, 0,               8,  0,  8,  0,    3,  3,  8,  0
        db        0,  0,  0,  0,   46,  3,  1, UP+STAY+SPLIT, 110,  8,110,  0,   32,  1, 12,  0     ; 29 one, massive, twisted
        db        0,  0,  0,  0,    0,  5,  3, 0,              40,  0, 40,  0,    3,  3,  8,  0
        db       16,  0,  7,  0,   46, 16,  1, UP+STAY+SPLIT, 100,  8, 26,  0,   32,  1, 12,  0     ; 30 stairs
        db        8,  0,  1,  0,    0,  8,  3, 0,              30,  3, 10,  0,    3,  3,  8,  0
        db       85,  0, 10,  0,   46,  0,  1, UP+STAY+SPLIT,  22, 26, 22,  0,   32,  1, 12,  0     ; 31 six thin ones
        db        4,  0,  1,  0,    0, 12,  3, 0,               8,  0,  8,  0,    3,  3,  8,  0
        ; ---- cubes
        db        0,  3,  0,  0,    0,  1,  0, CUBIC,          44, 44, 44,  0,   37,  5, 12,  0
        db        0,  0,  0,  0,    0,  0,  0, 0,               4,  4,  4,  0,    3,  5,  8,  0
        db        0,  5,  0,  0,    0,  1,  0, CUBIC,          26, 26, 26,  0,   37,  5, 12,  0
        db        0,  0,  0,  0,    0,  0,  0, 0,               3,  3,  3,  0,    3,  5,  8,  0
        db        0,  4,  0,  0,    0,  1,  0, CUBIC,          33, 33, 33,  0,   37,  5, 12,  0
        db        0,  0,  0,  0,    0,  0,  0, 0,               3,  3,  3,  0,    3,  5,  8,  0
        db        0,  3,  0,  0,    0,  1,  0, CUBIC,          44, 44, 44,  6,   37,  5, 12,  0
        db        0,  0,  0,  0,    0,  0,  0, 0,               4,  4,  4,  6,    3,  5,  8,  0
KINDS   equ     ($-bForm)/FORM
; which of the numbers are other ones in every act: tw, tilt, dist, pitch, sway
bAct    db      0,0,0,0, 0,-1,0,0, 0,0,0,-1, -1,-1,0,-1
bHue    db      0,1,3,4,6,7             ; the six colours of a song: so many steps along the way
bPairs  db      0+16*2, 2+16*4, 4+16*0, 2+16*0, 0+16*4, 4+16*2, 2+16*0, 2+16*4   ; two of them for each act; tunnels and columns: half of these numbers. The second one is that of the room, too
bStripe db      0,4,8,16,12,24,3,32      ; stripes: which bits of the number of a block
bRoom   db      0,3,4,5,6,6,8,12        ; squares of the room
bLetters db     15,25,32,40             ; from the space to the / 9 @ H: what is full is made of & 0 @ B
bStep   db      5
bLoose  db      CUBIC+LOOSE             ; what the cubes in a tunnel do
        align   4
cWhirl  dd      F(0.1)
%ifdef PLAN
FIRST   equ     0                       ; the colours of the song itself; those with a name stand 8 further on, see LEAD
SECOND  equ     2
THIRD   equ     4
KIND    equ     8                       ; your own plan: from here on the shapes one by one, below that the seven kinds:
bKind   db      16,4, 32,4, 0,6, 26,6, 20,6, 6,5, 11,5  ; its first one and how many there are
%endif
bTone   db      175,140,113,0, 43,24,25,0       ; what is usual for each band, the highest first
