; ------------------------------------------------------------------------------------------------ where the blocks are
; The old floating point unit does this part: its instructions are two or three bytes long and it knows sines.
; Lengths are in quarters, so that the shapes fit into bytes.

; st0 = x  ->  1 / (1 + x^4): 1 as long as x is small, then quickly nothing. The envelope of everything, picture and sound.
bump:   fmul    st0,st0
        fmul    st0,st0
        fld1
        fadd    st1,st0
        fdivrp  st1,st0
        ret

%ifndef SONG
; st0 = time in sixteenths, rsi: a voice of the band (its steps, its parts)
; ->  st0 = time since it last played
since:  fld     st0
        push    rcx
        fisttp  dword [rsp]
        pop     rcx
        mov     eax,ecx
        shr     eax,7                   ; the part we are in
        bt      [rsi+4],eax
        jnc     .hit                    ; a voice that is silent had its last hit when the film began
        push    rcx
        fisub   dword [rsp]
        pop     rcx
        mov     edx,[rsi]
.back:  bt      edx,ecx
        jc      .hit
        fadd    dword [C(kOne)]
        dec     ecx
        jmp     .back
.hit:   ret
%endif

; Turns four pairs of numbers by the angle st0: [rdi] with [rdi+rax], then rdx bytes on. nod: round x, st0 in 1/16
nod:    fmul    dword [C(c16th)]
        push    4
        pop     rax
        push    16
        pop     rdx
        push    rdi
        add     edi,eax
        jmp     rot.go
rot16:  push    16
        pop     rdx
rot:    push    rdi
.go:    fsincos
        push    4
        pop     rcx
.pair:  fld     dword [rdi]
        fld     dword [rdi+rax]
        fld     st1
        fmul    st0,st3
        fld     st1
        fmul    st0,st5
        fsubp
        fstp    dword [rdi]
        fmul    st0,st2
        fxch
        fmul    st0,st3
        faddp
        fstp    dword [rdi+rax]
        add     edi,edx
        loop    .pair
        fcompp
        pop     rdi
        ret

; Three axes from two that are only roughly right: X = Y x Z, Y = Z x X, Z = X x Y, each made one long.
ortho:  movaps  xmm1,[rdi+16]
        movaps  xmm2,[rdi+32]
.go:    push    rdi
        push    3
        pop     rcx
.axis:  vshufps xmm3,xmm1,xmm1,0C9h
        vshufps xmm0,xmm2,xmm2,0C9h
        mulps   xmm0,xmm1
        vfnmadd231ps xmm0,xmm3,xmm2
        shufps  xmm0,xmm0,0C9h
        vdpps   xmm3,xmm0,xmm0,7Fh
        rsqrtps xmm3,xmm3
        mulps   xmm0,xmm3
        movaps  [rdi],xmm0
        movaps  xmm1,xmm2
        movaps  xmm2,xmm0
        add     edi,16
        loop    .axis
        pop     rdi
        ret

; The rope: a circle that goes round another circle. st0 = u, how far along (-1/2 to 1/2); place to [rdx]; u stays.
curve:  fld     st0
        fmul    dword [rbx+fQ]
        fmul    dword [C(cHalfPi)]      ; turns are counted in quarters
        fsincos
        fmul    dword [rbx+fRR]
        fadd    dword [rbx+fR]          ; how far from the axis
%ifdef SONG
        fmul    dword [V(vPush)]        ; bass and snare push it apart; what stands on the floor stays there
%endif
        fxch
        fmul    dword [rbx+fRR]
%ifdef SONG
        fmul    dword [V(vPush)]
%endif
        fld     st2
        fmul    dword [rbx+fK]
        faddp
        fstp    dword [rdx+4]           ; how high
        fld     st1
        fadd    dword [V(vOff)]
        fmul    dword [rbx+fP]
        fmul    dword [C(cHalfPi)]
        fsincos
        fmul    st0,st2
        fstp    dword [rdx]
        fmulp
        fstp    dword [rdx+8]
        ret

; Three axes along the coordinates.
unit:   xor     eax,eax
        push    16
        pop     rcx
        push    rdi
        rep     stosd
        pop     rdi
        fld1
        fst     dword [rdi]
        fst     dword [rdi+20]
        fstp    dword [rdi+40]
        ret

; xmm0 = colour number eax
colour:
%ifdef SONG
        shl     eax,4
        movaps  xmm0,[rax+HUES]
%else
        vpmovzxbd xmm0,[rax+rax*2+bPal]
        cvtdq2ps xmm0,xmm0
%endif
        ret

; The block in shape eax (with your own song: the address of its numbers) -> [rdi]: X, Y, Z, place, (size, tilt), (distance, pitch, spin, sway), six colours.
; st0 = how far this shape's scene is, 0 to 8 (above: it is on its way out); with your own song r11d = colours
OWN     equ     60                      ; its own light, and
EDGE    equ     96+12                   ; how wide the black edge of its sides is: where there is room for them
place:  fstp    dword [V(vOld)]
%ifdef SONG
        xchg    esi,eax
        vmovups ymm0,[rsi]
        vmovups [V(vForm)],ymm0
        vmovups ymm0,[rsi+32]
%else
        imul    esi,eax,FORM
        add     esi,bForm
        vpmovzxbd ymm0,[rsi]
        vcvtdq2ps ymm0,ymm0
        vmovups [V(vForm)],ymm0
        vpmovzxbd ymm0,[rsi+HOW+1]
        vcvtdq2ps ymm0,ymm0
%endif
        vmovaps [rdi+64],ymm0
        vzeroupper                      ; (without this the short old instructions that follow are six times slower)
        call    unit
        mov     eax,[V(vI)]
        cmp     al,N
        jne     .block
%ifdef SONG
        mov     eax,r11d
        shr     eax,4
        call    colour
        vmulps  xmm0,xmm0,[C(cWall)]
%else
        movzx   eax,byte [rsi+17]       ; the room
        call    colour
%endif
        movaps  [rdi+96],xmm0
        fld     dword [rdi+96+8]        ; more blue: night
        fadd    dword [C(cNight)]
        fstp    dword [rdi+96+8]
        ret

.block: fild    dword [V(vI)]
        fmul    dword [C(c125)]
        fst     dword [V(vH)]
        test    byte [rsi+HOW],TUNNEL
        jz      .rope
        push    5                       ; the tunnel: four walls, and every fifth block is a cube
        pop     rcx
        cdq
        div     ecx
        dec     edx
        lea     ecx,[rdx+rax*4]         ; (bit 0: which walls, bit 2: every second ring)
        mov     [V(vTmp)],ecx
        fstp    st0
        fild    dword [V(vTmp)]
        fmul    dword [C(c01)]
        jns     .rope
%ifdef SONG
        mov     esi,bLoose-HOW
%else
        sub     esi,TUBE*FORM           ; (as in the first shape)
%endif
        vbroadcastss xmm0,[C(kRing)]
        movaps  [rdi+64],xmm0
        mov     byte [rdi+78],0C8h      ; (but its tilt stays that of the tunnel: 25)
        jmp     .solid
.rope:  mov     cl,[rsi+HOW]
        test    cl,cl
        js      .solid
        fst     dword [V(vHere)]
        fld     dword [rbx+fFLOW]       ; it runs along the rope
        fmul    dword [V(vBar)]
        fmul    dword [C(c125)]
        fadd    st0,st1
        fld     st0
        frndint
        fsubp                           ; and starts again
        fsub    st1,st0
        fxch
        test    cl,STAY
        jnz     .stays
        fsub    st0,st0
.stays: test    cl,TUNNEL
        jz      .noroll
        fld     dword [V(vBar)]
        fmul    dword [C(cRoll)]
        faddp
.noroll: fstp    dword [V(vOff)]
        ; the wave of the last kick runs from the middle to both ends
        fld     st0
        fabs
        fadd    st0,st0
        test    cl,FIELD
        jz      .wave
        fstp    st0
        fld     dword [V(vHere)]
        fsqrt
        fld     dword [rbx+fR]
        fmul    st0,st1
        fstp    dword [rbx+fR]          ; as in a sunflower
.wave:  fsub    dword [V(vWave)]
        fmul    dword [C(c8)]
        call    bump
        fmul    dword [V(vKick)]
        fmul    dword [C(kHalf)]
        fst     dword [rdi+OWN]
        test    cl,SPLIT
        jz      .one
        ; the tower: swellings that wander, and later three strands
        fld     st1
        fdiv    dword [C(c16th)]
        fadd    dword [V(vBar)]
        fsin
        fld     st2
        fmul    dword [C(c37)]
        fsub    dword [V(vBar)]
        fsub    dword [V(vBar)]
        fsin
        faddp
%ifdef SONG
        fmul    dword [C(c016)]         ; (only a little: a thin strand with thick places looks like bones)
        faddp
        fld1
        fld     dword [V(vOld)]
%else
        fmul    dword [C(c04)]
        faddp
        fld1
        fld     dword [V(vOld)]
        fmul    dword [C(cQuarter)]
%endif
        call    bump
        fsubp                           ; how far open
        fld     dword [rbx+fR]
        fmul    st0,st1
        fstp    dword [rbx+fR]
        fmul    dword [C(kSoft)]
        fsubp
.one:   fmul    dword [C(kHalf)]
        fadd    dword [C(kOne)]
        test    cl,FIELD|TUNNEL
        jnz     .stiff
        fld     dword [rdi+64]
        fmul    st0,st1
        fstp    dword [rdi+64]
        lea     eax,[rdi+72]
        test    cl,UP
        jnz     .thick
        sub     eax,4
.thick: fld     dword [rax]
        fmul    st0,st1
        fstp    dword [rax]
.stiff: fstp    st0
        test    cl,BURST
        jz      .calm
        fild    dword [V(vI)]           ; long and short ones
        fsin
        fadd    dword [rdi+OWN]
%ifndef SONG
        fadd    dword [rdi+OWN]         ; (a song may have a kick and a snare on every beat: twice as much would flicker)
%endif
        fmul    dword [C(c016)]
        fadd    dword [C(kOne)]
        fmul    dword [rbx+fRR]
        fstp    dword [rbx+fRR]
%ifdef SONG
        fld     dword [rdi+OWN]         ; (a ball of large sides, all bright at once: half as much light, or it flickers)
        fmul    dword [C(kHalf)]
        fstp    dword [rdi+OWN]
%endif
.calm:  lea     edx,[rdi+48]
        call    curve
        test    cl,SPLIT
        jz      .floats
        fld     dword [rbx+fK]          ; it stands on the floor
        fmul    dword [C(kHalf)]
        fsub    dword [C(c12)]
        fadd    dword [rdi+52]
        fstp    dword [rdi+52]
.floats: push   32
        pop     rax
        test    cl,UP
        jnz     .turned
        fld     st0
        fadd    dword [C(cStepU)]       ; the next bit of the rope says where it leads
        lea     edx,[rdi+32]
        call    curve
        fstp    st0
        movaps  xmm1,[rdi+48]
        movaps  xmm2,[rdi+32]
        subps   xmm2,xmm1
        call    ortho.go
        push    16
        pop     rax
.turned:
        fmul    dword [rbx+fTW]         ; how it is twisted
        fmul    dword [C(cHalfPi)]
        test    byte [rsi+HOW],TUNNEL
        jnz     .walls
        fld     dword [V(vTurn)]        ; every hit gives it a jerk
        fmul    dword [C(kHalf)]
%ifdef SONG
        test    byte [rsi+HOW],BURST    ; spikes: one hit leans them over, the next one brings them back
        jz      .jerk
        fld     st0
        frndint
        fsubp
        fabs
.jerk:
%endif
        faddp
.walls: push    4
        pop     rdx
        call    rot
        ; colours: two, on neighbouring sides
%ifdef SONG
        mov     eax,r11d
%else
        movzx   eax,byte [rsi+16]
%endif
        push    rax
        shr     eax,4
        call    colour
        movaps  xmm2,xmm0
        pop     rax
        and     al,15
        call    colour
        test    byte [rsi+HOW],TUNNEL   ; or on neighbouring walls
        jz      .field
        test    byte [V(vTmp)],1
        jz      .same
        movaps  xmm0,xmm2
%ifdef SONG
.same:  vmovups xmm1,[C(cRing)]
%else
.same:  vbroadcastss xmm1,[C(kGlow)]
%endif
        test    byte [V(vTmp)],4
        jz      .light
        vbroadcastss xmm1,[C(cQuarter)]
%ifdef SONG
        vmulps  xmm1,xmm1,[C(cWall)]
%endif
.light: mulps   xmm0,xmm1
        movaps  xmm2,xmm0
.field: test    byte [rsi+HOW],FIELD
        jz      .paint
        ; columns: three arms that turn
        fld     dword [V(vHere)]
        fmul    dword [rbx+fP]
        fmul    dword [C(cHalfPi)]
%ifdef SONG
        fmul    dword [rbx+fK]
        fld     dword [rbx+fR]
        fmul    dword [rbx+fQ]
        fmul    dword [C(c16th)]
%else
        fmul    dword [C(c3)]
        fld     dword [rbx+fR]
        fmul    dword [C(kHalf)]
%endif
        faddp
        fadd    dword [V(vBar)]
        fadd    dword [V(vBar)]
        fsin
        fadd    dword [C(kOne)]
        fmul    dword [C(kHalf)]
        fmul    st0,st0
        fst     dword [V(vTmp)]
        fadd    dword [rdi+OWN]
        fst     dword [rdi+OWN]
        fmul    dword [C(c60)]
%ifdef SONG
        fld     dword [V(vHere)]        ; the edge higher than the middle, or the other way round
        fmul    dword [rdi+76]
        faddp
        and     dword [rdi+76],0
%endif
        fadd    dword [rdi+68]
        fst     dword [rdi+68]
        fmul    dword [C(c16th)]
        fsub    dword [C(c12)]
        fstp    dword [rdi+52]
        vbroadcastss xmm1,[V(vTmp)]
        subps   xmm0,xmm2
        vfmadd231ps xmm2,xmm1,xmm0
        movaps  xmm0,xmm2
.paint:
%ifdef SONG
        mov     al,[rsi+HOW+1]          ; stripes: the two colours change places every so many blocks
        test    [V(vI)],al
        jz      .even
        movaps  xmm1,xmm0
        movaps  xmm0,xmm2
        movaps  xmm2,xmm1
.even:
%endif
        lea     eax,[rdi+96]
        push    3
        pop     rcx
.side:  movaps  [rax],xmm0
        movaps  [rax+16],xmm0
        movaps  xmm1,xmm0
        movaps  xmm0,xmm2
        test    byte [rsi+HOW],UP
        jnz     .next
        movaps  xmm2,xmm1
.next:  add     eax,32
        loop    .side
        mov     dword [rdi+EDGE],F(24.0) ; none;
%ifdef SONG
        test    byte [rsi+HOW],FIELD|BURST
%else
        test    byte [rsi+HOW],FIELD
%endif
        jz      .plain
        mov     byte [rdi+EDGE+3],3Fh   ; now it is 1.5
.plain: ret

        ; the cube: 27 blocks, the others hide in the one in the middle
.solid: fstp    st0
        cdq
%ifdef SONG
        cvtss2si r8d,[rbx+fQ]           ; so many along an edge
        mov     ecx,r8d
        imul    ecx,r8d
        imul    ecx,r8d
%else
        push    27
        pop     rcx
%endif
        div     ecx
        test    eax,eax
        jz      .big
        vbroadcastss xmm0,[C(kOne)]
        movaps  [rdi+64],xmm0
.big:   xchg    eax,edx
        push    3
        pop     rcx
%ifdef SONG
        lea     r9d,[r8-1]              ; places are counted in half blocks from the middle; this is the last one
        lea     r10d,[r8-2]
        mov     [V(vInner)],r10d
%else
        mov     r8d,ecx
%endif
.axis:  cdq
        div     r8d
%ifdef SONG
        add     edx,edx
        sub     edx,r9d
%else
        dec     edx
%endif
        cvtsi2ss xmm0,edx
        movss   [rdi+rcx*4+44],xmm0
        loop    .axis
        ; its sides: coloured outside, black inside
        mov     cl,5
        vmovss  xmm3,[C(kMin)]
        test    byte [rsi+HOW],LOOSE
        jz      .face
        vmovss  xmm3,[C(kSoft)]
.face:  mov     eax,ecx
        call    colour
        mov     eax,ecx
        shr     eax,1
        fld     dword [rdi+rax*4+48]
        jc      .plus
        fchs
.plus:
%ifdef SONG
        fisub   dword [V(vInner)]
%endif
        fstp    dword [V(vTmp)]
        vmaxss  xmm1,xmm3,[V(vTmp)]
        vbroadcastss xmm1,xmm1
        mulps   xmm0,xmm1
        mov     eax,ecx
        shl     eax,4
        movaps  [rdi+rax+96],xmm0
        dec     ecx
        jns     .face
        mov     dword [rdi+EDGE],F(1.35)
        ; turn after turn, backwards from the last one: st0 = so many are still to come
%ifdef SONG
        fld     dword [V(vCube)]        ; (the lead says how many)
        fmul    dword [rbx+fTW]
%else
        fld     dword [rbx+fTW]
        fsub    dword [V(vTurn)]
%endif
%ifdef SONG
        lea     r10d,[r8+r8*2]
%endif
        xor     r8d,r8d                 ; number of the turn
.turn:  fldz
        fcomip  st0,st1
        jae     .done
%ifdef SONG
        imul    eax,r8d,7               ; which axis, which layer
        cdq
        div     r10d
        xchg    eax,edx
        cdq
        lea     ecx,[r9+1]
        div     ecx
        add     edx,edx
        sub     edx,r9d
%else
        imul    eax,r8d,4               ; which axis, which layer
        push    9
        pop     rcx
        cdq
        div     ecx
        xchg    eax,edx
        mov     cl,3
        cdq
        div     ecx
        dec     edx
%endif
        cvtss2si ecx,[rdi+rax*4+48]
        cmp     ecx,edx
        jne     .other
        fld1
        fsub    st0,st1
        fstp    dword [rdi+OWN]         ; what is turning just now shines
        fld1
        fcomi   st0,st1
        fcmovnb st0,st1
        fmul    dword [C(cHalfPi)]
        push    rdi
        push    4                       ; round x: y and z; round y: x and z; round z: x and y
        pop     rcx
        dec     eax
        jnz     .notmid
        add     ecx,ecx
.notmid: jns    .pair
        add     edi,ecx
.pair:  xchg    eax,ecx
        call    rot16
        pop     rdi
.other: fsub    dword [C(kOne)]
        inc     r8d
        jmp     .turn
.done:  fstp    st0
        ; whirling: round their own axis, and all of them round the middle
%ifdef SONG
        fld     dword [V(vPush)]
%else
        fld     dword [V(vSnare)]
        fmul    dword [C(cQuarter)]
        fadd    dword [C(kOne)]
%endif
        test    byte [rsi+HOW],LOOSE
        jz      .shut
        fadd    dword [C(kHalf)]
        push    4
        pop     rdx
        push    16
        pop     rax
        fild    dword [V(vI)]
        fadd    dword [V(vBar)]
        call    rot
        fild    dword [V(vI)]
        fsin
        fmul    dword [C(kHalf)]
        fadd    dword [rdi+52]
        fstp    dword [rdi+52]
        fld     dword [rdi+48]
        fmul    st0,st0
        fld     dword [rdi+56]
        fmul    st0,st0
        faddp
        fmul    dword [C(cQuarter)]
        fld     dword [rdi+52]
        fmul    dword [C(c016)]
        faddp
        fsubr   dword [C(kOne)]
        fmul    dword [V(vBar)]
        push    8
        pop     rax
        call    rot16
.shut:  fmul    dword [rdi+64]
%ifdef SONG
        fmul    dword [C(c16th)]
%else
        fdiv    dword [C(c8)]
%endif
        push    3
        pop     rcx
.wide:  fld     dword [rdi+rcx*4+44]
        fmul    st0,st1
        fstp    dword [rdi+rcx*4+44]
        loop    .wide
        fstp    st0
        fld     dword [rdi+52]
        fsub    dword [rbx+fR]          ; towards the camera (only in the tunnel this is not 0)
        fsub    dword [rbx+fR]
        fsub    dword [rbx+fR]
        fstp    dword [rdi+52]
        ret

; From the block at bufA to a record at rsi: turned to the camera, lit, coloured. Every second one is what the floor mirrors.
; record:   0, 32, 64: axis over half size, middle, -, number of its first side
;           96 middle on the screen, 104 how far it reaches there (squared), 108 edge, 112 squares
;           128, 160, 192: blue, green, red of its sides
emit:   push    rsi
        mov     esi,bufA
        mov     edi,bufW
        push    rdi
        push    48
        pop     rcx
        rep     movsd
        pop     rdi
        fld     dword [rdi+76]          ; tilt
        call    nod
        add     eax,eax
        fld     dword [V(vBar)]         ; the camera goes round
        fmul    dword [C(cQuarter)]
        fadd    dword [C(kGlow)]
        fmul    dword [rdi+88]
        fld     dword [V(vBar)]
        fsin
        fmul    dword [rdi+92]
        faddp
        fmul    dword [C(c16th)]
        fld     st0                     ; it stays longer where it sees two sides of the cube
        fdiv    dword [C(cQuarter)]
        fsin
        fmul    dword [C(c016)]
        faddp
        fadd    dword [V(vSwirl)]
        call    rot16
        vxorps  xmm8,xmm7,xmm7
        vbroadcastss xmm5,[rdi+OWN]
        vmaxps  xmm5,xmm8,xmm5
        vbroadcastss xmm3,[C(cAmb)]
        vaddps  xmm5,xmm5,xmm3
        vbroadcastss ymm7,[C(cInk)]
        test    byte [rsp+1],BOX>>8     ; its address says if it is a mirror image
        jz      .real
        push    48
        pop     rcx
.flip:  xor     byte [rdi+rcx+7],80h
        sub     ecx,16
        jns     .flip
        vmovups xmm7,[C(cMirror)]
        fld     dword [rdi+52]
        fsub    dword [C(cFloor)]
%ifdef SONG
        test    byte [vForms+64+HOW],TUNNEL ; its walls hide the mirror
        jz      .floor
%else
        cmp     byte [V(vPart)],TUBE    ; the tunnel: its walls hide the mirror
        jne     .floor
%endif
        fsub    dword [C(kBig)]         ; (far below the picture)
.floor: fstp    dword [rdi+52]
.real:  fld     dword [rdi+84]          ; pitch
        fchs
        call    nod
        fld     dword [rdi+56]          ; away from the camera
        fadd    dword [rdi+80]
        fstp    dword [rdi+56]
        movaps  xmm2,[rdi+48]
        vbroadcastss xmm6,[C(c16th)]
        vmulps  xmm6,xmm6,[rdi+64]      ; half of its size
        pop     rsi
        mov     eax,[rdi+EDGE]
        mov     [rsi+108],eax
%ifndef SONG
        mov     dword [rsi+112],F(0.5)
%endif
        ; where it is on the screen, and how large at most: most samples need not look at it
        vshufps xmm3,xmm2,xmm2,0AAh     ; distance
        vdivps  xmm4,xmm2,xmm3
        vmovlps [rsi+96],xmm4
%ifdef SONG
        vmovaps [rdi+64],xmm6
        vpcmpeqd xmm9,xmm9,xmm9
        vpsrld  xmm9,xmm9,1             ; (without its sign)
        vxorps  xmm0,xmm0,xmm0
        push    3
        pop     rcx
.reach: mov     eax,ecx                 ; how far it reaches to the side, up and to the front
        shl     eax,4
        vbroadcastss xmm1,[rdi+rcx*4+60]
        vmulps  xmm1,xmm1,[rdi+rax-16]
        vandps  xmm1,xmm1,xmm9
        vaddps  xmm0,xmm0,xmm1
        loop    .reach
        vshufps xmm1,xmm0,xmm0,0AAh
        vbroadcastss xmm10,[C(kMin)]    ; (a little more than a packet of rays sees)
        vsubps  xmm3,xmm3,xmm1
        vmaxps  xmm3,xmm3,xmm10
        vandps  xmm9,xmm9,xmm4
        vfmadd231ps xmm0,xmm9,xmm1
        vdivps  xmm0,xmm0,xmm3
        vaddps  xmm0,xmm0,xmm10
        vmovlps [rsi+112],xmm0
        ; the nearest first: who is behind them is found out quickly
        vmovss  [rsi+104],xmm3
        mov     eax,[rsi+104]
        mov     ecx,[vCount]
        inc     dword [vCount]
.farther: jrcxz .there
        mov     edx,[ORDER+rcx*4-4]
        cmp     eax,[rdx+104]
        ja      .there                  ; (the room comes last and is nearer than all: it gets the first place)
        mov     [ORDER+rcx*4],edx
        dec     ecx
        jmp     .farther
.there: mov     [ORDER+rcx*4],esi
%else
        vdpps   xmm0,xmm6,xmm6,71h
        vsqrtss xmm0,xmm0,xmm0
        vsubss  xmm3,xmm3,xmm0
        vmaxss  xmm3,xmm3,[C(kMin)]
        vmulss  xmm0,xmm0,[C(c13)]
        vdivss  xmm0,xmm0,xmm3
        vaddss  xmm0,xmm0,[C(kMin)]     ; half of what a packet of rays sees
        vmulss  xmm0,xmm0,xmm0
        vmovss  [rsi+104],xmm0
%endif
        vmovq   xmm1,[C(kHalf)]         ; the light is up and left of the camera: 0.5, -0.7
        vaddps  xmm4,xmm4,xmm1
        lea     eax,[rdi+96]
        lea     edx,[rsi+160]
.axis:  mov     ecx,edx                 ; number of its first side: only the lowest three bits count
        shr     ecx,2
        mov     [rsi+20],ecx
%ifdef SONG
        mov     dword [rsi+16],F(0.5)
%endif
        vmovaps xmm1,[rdi]
        vdpps   xmm0,xmm1,xmm4,7Fh      ; how much light the side gets
        push    2
        pop     rcx
.side:  vmaxps  xmm3,xmm8,xmm0
        vaddps  xmm3,xmm3,xmm5
%ifdef SONG
        vminps  xmm9,xmm3,[YF(kOne)]    ; the shade of yellow is orange, that of orange is red: not brown
        vmulps  xmm9,xmm9,xmm3
        vblendps xmm3,xmm3,xmm9,2
%endif
        vmulps  xmm3,xmm3,[rax]
        vmulps  xmm3,xmm3,xmm7
        vmovss  [rdx+32],xmm3
        vextractps [rdx],xmm3,1
        vextractps [rdx-32],xmm3,2
        vsubps  xmm0,xmm8,xmm0          ; and the one on the other side
        add     eax,16
        add     edx,4
        loop    .side
        vdpps   xmm0,xmm1,xmm2,7Fh
        vshufps xmm3,xmm6,xmm6,0
        vshufps xmm6,xmm6,xmm6,39h
        vdivps  xmm1,xmm1,xmm3          ; after this the block goes from -1 to 1
        vdivss  xmm0,xmm0,xmm3
        vmovaps [rsi],xmm1
        vmovss  [rsi+12],xmm0
        add     edi,16
        add     esi,32
        cmp     dl,160+24
        jb      .axis
        lea     esi,[rdx+BOX-160-24]
        ret

; All blocks for one picture.
build:  ; ---- the music. From here on only these numbers count: vPart, vAge, vShow, vTurn, vKick, vWave, vSnare, vRing, vGain
%ifdef SONG
        LEAD_TIME
        call    fade
        fmul    dword [C(cQuarter)]
        mov     al,[vForms+HOW]         ; when a tunnel forms or breaks up, its walls sweep past the camera: less light for so
        or      al,[vForms+64+HOW]      ; long, or it flickers
        test    al,TUNNEL
        jz      .lit
.dim:   fld     dword [V(vAge)]
        fsub    dword [C(kHalf)]
        fmul    dword [C(c3)]
        call    bump
        fst     dword [V(vRim)]         ; (or what stood behind a wall that has just left is black for one picture)
        fmul    dword [C(kHalf)]
        fld1
        fsubrp
        fmulp
.lit:   fstp    dword [V(vGain)]
%else
        fld     dword [C(c8)]
        fld     dword [V(vBar)]
        fprem
        fstp    dword [V(vAge)]         ; bars since this shape began
        fdivr   dword [V(vBar)]
        fisttp  dword [V(vPart)]
        fld     dword [V(vBar)]
        fdiv    dword [C(cQuarter)]     ; one turn a beat
        fld     st0
        fisttp  dword [V(vTmp)]
        fild    dword [V(vTmp)]
        fsub    st1,st0
        fxch
        fmul    dword [C(c3)]
        call    bump
        fsubp
        fadd    dword [C(kOne)]
        fstp    dword [V(vTurn)]
        fld     dword [V(vBar)]
        fdiv    dword [C(c16th)]
        fld     st0
        mov     esi,bSnare
        call    since
        fld     st0
        fmul    dword [C(c016)]
        fadd    dword [C(c09)]
        fstp    dword [V(vRing)]
        fmul    dword [C(cQuarter)]
        call    bump
        fstp    dword [V(vSnare)]
        add     esi,bKick-bSnare
        call    since
        fmul    dword [C(cQuarter)]
        fst     dword [V(vWave)]
        call    bump
        fstp    dword [V(vKick)]
        fld     dword [V(vBar)]
        call    fade
        fmul    dword [C(cQuarter)]
        fstp    dword [V(vGain)]
%endif
        TITLE_TIME
        ; ---- the blocks, the last one is the room
%ifdef SONG
        and     dword [vCount],0
%endif
        and     dword [V(vI)],0
        mov     esi,BOXES
.block: push    rsi
        mov     edi,bufA
%ifdef SONG
        mov     r11d,[V(vHue)+16]
        mov     eax,vForms+64
%else
        mov     eax,[V(vPart)]
%endif
        fld     dword [V(vShow)]
        call    place
        mov     edi,bufB
%ifdef SONG
        mov     r11d,[V(vHue)]
        mov     eax,vForms
%else
        mov     eax,[V(vPart)]
        dec     eax
        and     eax,7
%endif
        fld     dword [V(vShow)]
        fadd    dword [C(c8)]
        call    place
        ; from the last shape to this one; every block a little later than the one before
        fld     dword [C(c3)]
        fsub    dword [V(vH)]
        fmul    dword [V(vAge)]
        call    bump
        fld1
        fsub    st0,st1
        fmul    st0,st1
%ifdef SONG
        fmul    dword [vWhirl]
%else
        fmul    dword [C(c8)]
%endif
        fstp    dword [V(vSwirl)]       ; on the way they fly in a curve
        mov     esi,edi
        mov     edi,bufA
        push    rdi
        push    48
        pop     rcx
.mix:   cmp     cl,24
        jne     .soft
        frndint                         ; colours do not mix, they change
.soft:  fld     dword [rsi]
        fsub    dword [rdi]
        fmul    st0,st1
        fadd    dword [rdi]
        fstp    dword [rdi]
        cmpsd                           ; both one further
        loop    .mix
        fstp    st0
        pop     rdi
        call    ortho
        pop     rsi
        cmp     byte [V(vI)],N
        je      .room
        call    emit
        call    emit
        inc     dword [V(vI)]
        jmp     .block
        ; the room: one more block, but we are in it
.room:  fld     dword [rdi+80]          ; how far away the middle is: what is behind it gets dark
        fmul    dword [C(kGlow)]
        fstp    dword [V(vNear)]
        call    unit
        mov     [V(vSwirl)],eax
        mov     [rdi+76],eax
        mov     [rdi+92],eax
        mov     dword [rdi+88],F(16.0)
        mov     dword [rdi+52],F(9.2)
        mov     eax,F(704.0)
        mov     [rdi+64],eax
        mov     [rdi+72],eax
        mov     dword [rdi+68],F(352.0)
        call    emit
        add     esi,-128                ; one colour for all its sides, no light; and many squares
%ifndef SONG
        mov     dword [rsi-128+112],F(6.0)
%endif
        push    3
        pop     rcx
.all:   vbroadcastss ymm0,[rdi+rcx*4+44]
        vmulps  ymm0,ymm0,ymm7
        vmovaps [rsi],ymm0
%ifdef SONG
        mov     eax,[vSquares+rcx*4-4]
        mov     [rsi-128+16],eax
%endif
        add     esi,32
        loop    .all
        vzeroupper
        ret

; st0 = bars -> st0 = how loud and how bright: 0 at both ends of the film
fade:
%ifdef SONG
        fld     dword [V(vTotal)]
        fsub    st0,st1
        fmulp
        fdiv    dword [V(vTotal)]
        fmul    dword [C(kMin)]         ; light comes and goes within a second
%else
        fld     dword [C(c64)]
        fsub    st0,st1
        fmulp
        fmul    dword [C(cFade)]
%endif
        call    bump
        fld1
        fsubrp
        ret
