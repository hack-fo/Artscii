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
; the colours: red, green, blue; 178 is full light
bPal:   db      230, 60, 10                                     ; 0..5: the six sides of the cube: orange, pink,
        db      250, 28,125
        db      240,165,  6                                     ; yellow, white,
        db      175,200,235
        db       20,125,255                                     ; blue, green
        db       12,215, 72
        db      106, 46,250                                     ; 6 violet
        db       14, 18,100                                     ; 7 deep blue
ORANGE  equ     0
PINK    equ     1
YELLOW  equ     2
WHITE   equ     3
BLUE    equ     4
GREEN   equ     5
VIOLET  equ     6
WHIRL   equ     0
CUBE    equ     1
KNOT1   equ     2
TOWER   equ     3
COLUMNS equ     4
TUBE    equ     5
SPIKES  equ     6
; what a shape does
UP      equ     1                       ; its blocks stand upright, turned round the axis; otherwise they lie along the rope
STAY    equ     2                       ; the angle belongs to the block, only the height flows
SPLIT   equ     4                       ; the axis opens into strands
FIELD   equ     8                       ; columns on the floor
TUNNEL  equ     16                      ; every fifth block is a cube that whirls in the middle
LOOSE   equ     32                      ; the cubes whirl
BURST   equ     64                      ; spikes
CUBIC   equ     128                     ; not a rope but the cube
FORM    equ     18
HOW     equ     7                       ; where this stands
; the shapes. The cube, tw: own track: after how many turns it is solved, counted from the beginning (32 a scene);
; your own song: 1, layers turn (the lead says when)
%ifdef SONG
CUBETW  equ     1
%else
CUBETW  equ     60
%endif
bForm:
;               p   q  R  r    k tw flow how           size x y z tilt  dist pitch spin sway   colours A, B x 16   room
        db      0,  0, 0, 0,   0, 0, 0, CUBIC+LOOSE,   44,44,44, 0,     44, 6,16, 0,           0,                  4
        db      0,  0, 0, 0,   0,CUBETW,0,CUBIC,       50,50,50, 0,     44, 7,14, 0,           0,                  4
        db      8, 12, 6, 3,   0,12, 2, 0,             34,34, 9, 20,    32, 4, 0,12,           2+16*6,             6
        db      171,0,10, 0,  40, 5, 1, UP+STAY+SPLIT, 42,13,42, 0,     34, 2,16, 0,           4+16*6,             4
        db      191,0,18, 0,   0,191,0, UP+STAY+FIELD, 20,16,20, 0,     33,17, 4, 0,           1+16*7,             1
        db      100,0, 9, 0,  96, 0, 5, STAY+TUNNEL,    8,34,185,25,    48, 0, 0, 0,           4+16*1,             6
        db      191,2, 0, 8,   0, 0, 0, BURST,         11,60,11, 8,     34, 4,16, 0,           2+16*1,             1
%ifndef SONG
        db      0,  0, 0, 0,   0,246,0, CUBIC,         50,50,50, 0,     46, 7,16, 0,           0,                  6
%else
bShape  db      KNOT1,TUBE,SPIKES       ; the lead takes these when the song is loud,
        db      WHIRL,COLUMNS,TOWER     ; and these when it is calm;
bPairs  db      VIOLET+16*BLUE, BLUE+16*PINK, GREEN+16*BLUE, PINK+16*VIOLET     ; and these colours;
        db      GREEN+16*VIOLET, VIOLET+16*PINK, PINK+16*BLUE, BLUE+16*VIOLET   ; the second one is that of the room, too
bCube   db      CUBE,VIOLET+16*BLUE
%endif
; the numbers of a shape, as offsets of rbx
fP      equ     vForm-RB
fQ      equ     vForm-RB+4
fR      equ     vForm-RB+8
fRR     equ     vForm-RB+12
fK      equ     vForm-RB+16
fTW     equ     vForm-RB+20
fFLOW   equ     vForm-RB+24
