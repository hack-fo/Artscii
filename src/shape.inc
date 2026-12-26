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
; st0 = time in sixteenths, rsi: a voice of the band (its steps, its parts), r9d: the part we are in
; ->  st0 = time since it last played
since:  fld     st0
        push    rcx
        fisttp  dword [rsp]
        pop     rcx
        bt      [rsi+4],r9d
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

; Turns four pairs of numbers by the angle st0: [rdi] with [rdi+rax], then rdx bytes on.
rot16:  push    16
        pop     rdx
rot:    push    rdi
        fsincos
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

; The rope: a circle that goes round another circle. st0 = u, how far along; place to [rdx]; u stays.
curve:  fld     st0
        fmul    dword [C(cHalfPi)]      ; a full turn, in quarters
        fld     st0
        fimul   dword [rbx+fQ]
        fsincos
        fimul   dword [rbx+fRR]
        fiadd   dword [rbx+fR]
        fxch    st2
        fimul   dword [rbx+fP]
        fsincos
        fmul    st0,st3
        fstp    dword [rdx]
        fmul    st0,st2
        fstp    dword [rdx+4]
        fimul   dword [rbx+fRR]
        fild    dword [rbx+fK]
        fmul    st0,st3
        faddp
        fstp    dword [rdx+8]
        fstp    st0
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

; The block in shape eax -> [rdi]: X, Y, Z, place, and the shape's own numbers
place:  imul    esi,eax,12
        add     esi,bForm
        vpmovzxbd ymm0,[rsi]
        vmovups [V(vForm)],ymm0
        vpmovzxbd ymm0,[rsi+4]
        vcvtdq2ps ymm0,ymm0
        vmovaps [rdi+64],ymm0
        vzeroupper                      ; (without this the short old instructions that follow are six times slower)
        fld     dword [V(vH)]
        fild    dword [V(vForm)+24]     ; it runs along the rope
        fmul    dword [V(vBar)]
        fmul    dword [C(c125)]
        faddp
        fld     st0
        frndint
        fsubp                           ; and starts again
        cmp     byte [rsi],0
        je      .cube
        lea     edx,[rdi+48]
        call    curve
        fadd    dword [C(c125)]         ; the next bit of the rope says where it leads
        lea     edx,[rdi+32]
        call    curve
        fmul    dword [C(cHalfPi)]
        fimul   dword [V(vForm)+20]     ; how often it is twisted
        movaps  xmm1,[rdi+48]
        movaps  xmm2,[rdi+32]
        subps   xmm2,xmm1
        call    ortho.go
        push    4
        pop     rdx
        push    16
        pop     rax
        jmp     rot                     ; twisted
.cube:  fstp    st0
        call    unit
        mov     eax,[V(vI)]
        mov     cl,3
.axis:  cdq
        push    5
        pop     r8
        div     r8d
        shl     edx,2
        sub     edx,8
        mov     [rdi+rcx*4+44],edx
        fild    dword [rdi+rcx*4+44]
        fstp    dword [rdi+rcx*4+44]
        loop    .axis
        ; Turn after turn, one a beat: up to the middle of the film it gets mixed up, at the end all turns are taken back.
        fld     dword [V(vBar)]
        fsub    dword [C(c35)]
        fabs
        fsubr   dword [c25]
        fadd    st0,st0
        fadd    st0,st0
        xor     esi,esi                 ; number of the turn
.turn:  fldz
        fcomip  st0,st1
        jae     .done
        fld     st0
        fadd    st0,st0
        call    bump
        fld1
        fsubrp
        fmul    dword [C(cHalfPi)]
        imul    ecx,esi,10              ; which layer
        and     ecx,12
        sub     ecx,8
        mov     eax,esi                 ; round which axis
        and     al,1
        shl     eax,2
        cvtss2si edx,[rdi+rax+48]
        cmp     ecx,edx
        jne     .other
        push    rdi
        sub     edi,eax
        add     edi,4
        add     eax,4
        call    rot16
        pop     rdi
        fldz
.other: fstp    st0
        fsub    dword [C(kOne)]
        inc     esi
        jmp     .turn
.done:  fstp    st0
        ret

; From the block at bufA to a record at rsi: turned to the camera, lit, coloured. Every second one is what the floor mirrors.
emit:   push    rsi
        mov     esi,bufA
        mov     edi,bufW
        push    16
        pop     rcx
        rep     movsd
        sub     edi,64
        push    8
        pop     rax
        fld     dword [V(vBar)]         ; the camera goes round, and stands still in the tunnel
        fsub    dword [C(c35)]
%ifdef SONG
        fmul    dword [C(cHalfPi)]
        fidiv   dword [cBars]
%else
        fmul    dword [cYaw]
%endif
        fld     st0
        fsin
        fsubp
        fadd    st0,st0
        fadd    dword [V(vSwirl)]
        call    rot16
        vmovss  xmm5,[C(c09)]
        test    byte [rsp],BOX          ; its address says if it is a mirror image
        jz      .real
        push    48
        pop     rcx
.flip:  xor     byte [rdi+rcx+7],80h
        sub     ecx,16
        jns     .flip
        fld     dword [rdi+52]
        fsub    dword [cFloor]
        fstp    dword [rdi+52]
        vmulss  xmm5,xmm5,[C(c04)]
.real:  add     edi,4
        push    4
        pop     rax
        fld     dword [V(vBar)]
%ifdef SONG
        fmul    dword [cTilt]
%else
        fmul    dword [C(kGlow)]
%endif
        fsin
        fadd    st0,st0
        fadd    dword [rsi+28]          ; tilt
        fmul    dword [C(c16th)]
        call    rot16
        fld     dword [rdi+52]          ; away from the camera
        fadd    dword [rsi+12]
        fstp    dword [rdi+52]
        movaps  xmm2,[rdi+44]
        vbroadcastss xmm6,[C(c16th)]
        mulps   xmm6,[rsi+16]           ; half of its size
        pop     rsi
        ; where it is on the screen, and how large at most: most samples need not look at it
        vshufps xmm3,xmm2,xmm2,0AAh     ; distance
        vdivps  xmm4,xmm2,xmm3
        movaps  [rsi+96],xmm4
        movss   xmm0,[c60]
        divss   xmm0,xmm3
        divss   xmm0,xmm3
        movss   [rsi+104],xmm0
        addps   xmm4,[vLight]           ; the light is a bit up and left of the camera
        push    3
        pop     rcx
.axis:  movaps  xmm1,[rdi-4]
        vdpps   xmm0,xmm1,xmm4,7Fh      ; how much light the side gets
        mulss   xmm0,xmm0
        addss   xmm0,[V(vGlow)]
        mulss   xmm0,xmm5
        movss   [rsi+16],xmm0
        vdpps   xmm0,xmm1,xmm2,7Fh
        vshufps xmm3,xmm6,xmm6,0
        shufps  xmm6,xmm6,39h
        divps   xmm1,xmm3               ; after this the block goes from -1 to 1
        divss   xmm0,xmm3
        movaps  [rsi],xmm1
        movss   [rsi+12],xmm0
        mulss   xmm3,[C(cQuarter)]
        maxss   xmm3,[C(kHalf)]
        movss   [rsi+20],xmm3           ; squares: one on a block, many on the sides of the room
        add     edi,16
        add     esi,32
        loop    .axis
        ; its colour: along the rope from pink to violet to ice and back, slowly moving
        fld     dword [V(vBar)]
        fmul    dword [C(c16th)]
        fsub    dword [V(vH)]
        fldpi
        fmulp
        fsincos
        fmul    st0,st0
        fmul    st0,st0
        fstp    dword [rsi+24]          ; red
        fmul    st0,st0
        fmul    st0,st0
        fmul    dword [C(kGlow)]
        fstp    dword [rsi+20]          ; green
        mov     dword [rsi+16],F(0.7)   ; blue
        add     esi,32                  ; the next record
        ret

; All blocks for one picture.
build:  vcvttss2si eax,[V(vBar)]
%ifdef SONG
        push    BARS
        pop     rcx
        cdq
        div     ecx
        and     al,7
        mov     r9d,eax                 ; the part we are in
        mul     ecx
        mov     [V(vK8)],eax
        fld     dword [V(vSong)]
%else
        and     al,0F8h
        mov     [V(vK8)],eax
        shr     eax,3
        xchg    r9d,eax                 ; the part we are in
        fld     dword [V(vBar)]
%endif
        call    fade
        fmul    dword [C(cQuarter)]
        fstp    dword [V(vGain)]
%ifdef SONG
        fld1                            ; the ring starts on the second and the fourth beat
        fld     dword [V(vBar)]
        fadd    st0,st0
        fadd    dword [C(kHalf)]
        fprem
        fstp    st1
        fmul    dword [C(c8)]
        fmul    dword [C(c016)]
        fadd    dword [C(c09)]
        fstp    dword [V(vRing)]
        fld     dword [V(vLoud)]        ; the bass of the song pushes the blocks apart
%else
        fld     dword [V(vBar)]
        fmul    dword [C(c16)]
        fld     st0
        mov     esi,vSnare
        call    since
        fmul    dword [C(c016)]
        fadd    dword [C(c09)]
        fstp    dword [V(vRing)]
        add     esi,vKick-vSnare
        call    since
        fmul    dword [C(kHalf)]
        call    bump                    ; the kick pushes them apart
%endif
        fmul    dword [C(c016)]
        fadd    dword [C(kOne)]
        fstp    dword [V(vPush)]

        mov     byte [V(vI)],N-1
        mov     esi,BOXES
.block: push    rsi
        fild    dword [V(vI)]
        fmul    dword [C(c125)]
        fstp    dword [V(vH)]
        mov     eax,r9d
        mov     edi,bufA
        call    place
        lea     eax,[r9-1]              ; (before the first there is a table for the music: the blocks come from far away)
        add     edi,bufB-bufA
        call    place
        ; from the last shape to this one; every block a little later than the one before
        fld     dword [C(kTwo)]
        fsub    dword [V(vH)]
        fld     dword [V(vBar)]
        fisub   dword [V(vK8)]
        fmulp
        call    bump
        sub     edi,bufB-bufA
        push    24
        pop     rcx
.mix:   fld     dword [rdi+96]
        fsub    dword [rdi]
        fmul    st0,st1
        fadd    dword [rdi]
        fstp    dword [rdi]
        scasd
        loop    .mix
        sub     edi,96
        fld1
        fsub    st0,st1
        fmulp
        fmul    dword [C(c8)]
        fstp    dword [V(vSwirl)]       ; on the way they fly in a curve
        call    ortho
        vbroadcastss xmm0,[V(vPush)]
        mulps   xmm0,[rdi+48]
        movaps  [rdi+48],xmm0
        ; a light runs through them, two times a bar
        fld     dword [V(vBar)]
        fadd    st0,st0
        fsub    dword [V(vH)]
        fld     st0
        frndint
        fsubp
        fmul    dword [C(c16)]
        call    bump
        fadd    dword [C(c016)]
        fstp    dword [V(vGlow)]
        pop     rsi
        call    emit
        call    emit
        dec     byte [V(vI)]
        jns     .block
        ; the room: one more block, but we are in it
        mov     edi,bufA
        call    unit
        mov     [V(vSwirl)],eax
        mov     dword [rdi+52],F(27.2)
        add     edi,80
        mov     eax,F(640.0)
        stosd
        stosd
        stosd
        jmp     emit

; st0 = bars -> st0 = how loud and how bright: 0 at both ends of the film
fade:
%ifdef SONG
        fld     dword [V(vTotal)]
        fsub    st0,st1
        fmulp
        fdiv    dword [V(vTotal)]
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
