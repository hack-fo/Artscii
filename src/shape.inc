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

; st0 = time in sixteenths, edx = a pattern of 32 of them, al = in which of the 8 parts it plays (r9d: this part)
; ->  st0 = time since the last hit
since:  fld     st0
        push    rcx
        fisttp  dword [rsp]
        bt      eax,r9d
        jnc     .hit                    ; a voice that is silent had its last hit when the film began
        fisub   dword [rsp]
        mov     ecx,[rsp]
.back:  bt      edx,ecx
        jc      .hit
        fadd    dword [C(kOne)]
        dec     ecx
        jmp     .back
.hit:   pop     rcx
        ret

; Turns four pairs of numbers by the angle st0: [rdi] with [rdi+rax], then rdx bytes on.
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
ortho:  push    rdi
        vmovaps xmm1,[rdi+16]
        vmovaps xmm2,[rdi+32]
        push    3
        pop     rcx
.axis:  vshufps xmm3,xmm1,xmm1,0C9h
        vshufps xmm0,xmm2,xmm2,0C9h
        vmulps  xmm0,xmm0,xmm1
        vfnmadd231ps xmm0,xmm3,xmm2
        vshufps xmm0,xmm0,xmm0,0C9h
        vdpps   xmm3,xmm0,xmm0,7Fh
        vrsqrtps xmm3,xmm3
        vmulps  xmm0,xmm0,xmm3
        vmovaps [rdi],xmm0
        vmovaps xmm1,xmm2
        vmovaps xmm2,xmm0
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
        vmovaps xmm0,[rdi+48]
        vmovaps [rdi+16],xmm0
        vmovaps xmm1,[rdi+32]
        vsubps  xmm1,xmm1,xmm0
        vmovaps [rdi+32],xmm1
        call    ortho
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
        lea     edx,[rdx*4-8]
        mov     [rdi+rcx*4+44],edx
        fild    dword [rdi+rcx*4+44]
        fstp    dword [rdi+rcx*4+44]
        loop    .axis
        ; Turn after turn, one a beat: up to the middle of the film it gets mixed up, at the end all turns are taken back.
        fld     dword [V(vBar)]
        fsub    dword [C(c34)]
        fabs
        fsubr   dword [C(c26)]
        fadd    st0,st0
        fadd    st0,st0
        xor     r8d,r8d                 ; number of the turn
.turn:  fldz
        fcomip  st0,st1
        jae     .done
        fld     st0
        fadd    st0,st0
        call    bump
        fld1
        fsubrp
        fmul    dword [C(cHalfPi)]
        imul    ecx,r8d,10              ; which layer
        and     ecx,12
        sub     ecx,8
        mov     eax,r8d                 ; round which axis
        and     eax,1
        shl     eax,2
        cvtss2si edx,[rdi+rax+48]
        cmp     ecx,edx
        jne     .other
        push    rdi
        sub     edi,eax
        add     edi,4
        add     eax,4
        push    16
        pop     rdx
        call    rot
        pop     rdi
        fldz
.other: fstp    st0
        fsub    dword [C(kOne)]
        inc     r8d
        jmp     .turn
.done:  fstp    st0
        ret

; From the block at bufA to a record at rsi: turned to the camera, lit, coloured. al = 1: as the floor mirrors it.
emit:   push    rsi
        push    rax
        mov     esi,bufA
        mov     edi,bufW
        push    16
        pop     rcx
        rep     movsd
        mov     edi,bufW
        push    16
        pop     rdx
        push    8
        pop     rax
        fld     dword [V(vBar)]         ; the camera goes round, and stands still in the tunnel
        fsub    dword [C(c36)]
        fmul    dword [C(cYaw)]
        fld     st0
        fsin
        fsubp
        fadd    st0,st0
        fadd    dword [V(vSwirl)]
        call    rot
        vmovss  xmm5,[C(cLit)]
        pop     rax
        test    al,al
        jz      .real
        push    48
        pop     rcx
.flip:  xor     byte [rdi+rcx+7],80h
        sub     ecx,16
        jns     .flip
        fld     dword [rdi+52]
        fsub    dword [C(cFloor)]
        fstp    dword [rdi+52]
        vmulss  xmm5,xmm5,[C(cMirror)]
.real:  add     edi,4
        push    4
        pop     rax
        fld     dword [V(vBar)]
        fmul    dword [C(cNod)]
        fsin
        fadd    st0,st0
        fadd    dword [rsi+28]          ; tilt
        fmul    dword [C(c16th)]
        call    rot
        fld     dword [rdi+52]          ; away from the camera
        fadd    dword [rsi+12]
        fstp    dword [rdi+52]
        vmovaps xmm2,[rdi+44]
        vbroadcastss xmm6,[C(c16th)]
        vmulps  xmm6,xmm6,[rsi+16]      ; half of its size
        pop     rsi
        ; where it is on the screen, and how large: most samples need not look at it
        vshufps xmm3,xmm2,xmm2,0AAh     ; distance
        vdivps  xmm4,xmm2,xmm3
        vmovaps [rsi+96],xmm4
        vdpps   xmm0,xmm6,xmm6,71h
        vdivss  xmm0,xmm0,xmm3
        vdivss  xmm0,xmm0,xmm3
        vmulss  xmm0,xmm0,[C(cRound)]
        vmovss  [rsi+104],xmm0
        vaddps  xmm4,xmm4,[vLight]      ; the light is a bit up and left of the camera
        push    rsi
        push    3
        pop     rcx
.axis:  vmovaps xmm1,[rdi-4]
        vdpps   xmm0,xmm1,xmm4,7Fh      ; how much light the side gets
        vandps  xmm0,xmm0,[YF(kAbs)]
        vaddss  xmm0,xmm0,[V(vGlow)]
        vmulss  xmm0,xmm0,xmm5
        vmovss  [rsi+16],xmm0
        vdpps   xmm0,xmm1,xmm2,7Fh
        vshufps xmm3,xmm6,xmm6,0
        vshufps xmm6,xmm6,xmm6,39h
        vdivps  xmm1,xmm1,xmm3          ; after this the block goes from -1 to 1
        vdivss  xmm0,xmm0,xmm3
        vmulss  xmm3,xmm3,[C(cQuarter)]
        vmovaps [rsi],xmm1
        vmovss  [rsi+12],xmm0
        vmovss  [rsi+20],xmm3
        add     edi,16
        add     esi,32
        loop    .axis
        ; its colour: along the rope from pink to violet to ice and back, slowly moving
        fld     dword [V(vBar)]
        fmul    dword [C(c16th)]
        fsub    dword [V(vH)]
        fldpi
        fmulp
        fsin
        fmul    st0,st0
        fstp    dword [V(vTmp)]
        vbroadcastss xmm3,[V(vTmp)]
        vpmovzxbd ymm0,[bPal]
        vcvtdq2ps ymm0,ymm0
        vextractf128 xmm1,ymm0,1
        vpmovzxbd xmm2,[bPal+8]
        vcvtdq2ps xmm2,xmm2
        vsubps  xmm2,xmm2,xmm1
        vfmadd213ps xmm2,xmm3,xmm1
        vsubps  xmm1,xmm1,xmm0
        vfmadd213ps xmm1,xmm3,xmm0
        vsubps  xmm2,xmm2,xmm1
        vfmadd213ps xmm2,xmm3,xmm1
        vbroadcastss xmm3,[V(vGlow)]
        vfmadd231ps xmm2,xmm3,[YF(kTwo)] ; its own light is white
        vbroadcastss xmm3,[V(vGain)]
        vmulps  xmm2,xmm2,xmm3
        vmovaps [rsi+16],xmm2
        pop     rsi
        ret

; All blocks for one picture.
build:  vcvttss2si eax,[V(vBar)]
        and     al,0F8h
        mov     [V(vK8)],eax
        shr     eax,3
        xchg    r9d,eax                 ; the part we are in
        fld     dword [V(vBar)]
        call    fade
        fstp    dword [V(vGain)]
        fld     dword [V(vBar)]
        fmul    dword [C(c16)]
        fld     st0
        mov     edx,SNARE
        mov     al,SNAREPARTS
        call    since
        fmul    dword [C(c016)]
        fadd    dword [C(c09)]
        fstp    dword [V(vRing)]
        mov     edx,KICK
        mov     al,KICKPARTS
        call    since
        fmul    dword [C(cHalf)]
        call    bump
        fmul    dword [C(c012)]         ; the kick pushes them apart
        fld     dword [V(vBar)]         ; and in the beginning they are far out
        fadd    dword [C(kOne)]
        fdivr   dword [C(kOne)]
        faddp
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
        lea     eax,[r9-1]
        and     eax,7
        mov     edi,bufB
        call    place
        ; from the last shape to this one; every block a little later than the one before
        fld     dword [C(kTwo)]
        fsub    dword [V(vH)]
        fld     dword [V(vBar)]
        fisub   dword [V(vK8)]
        fmulp
        call    bump
        fst     dword [V(vTmp)]
        fld1
        fsub    st0,st1
        fmulp
        fmul    dword [C(c8)]
        fstp    dword [V(vSwirl)]       ; on the way they fly in a curve
        vbroadcastss ymm2,[V(vTmp)]
        mov     edi,bufA
        push    64
        pop     rcx
.mix:   vmovaps ymm0,[rdi+rcx]
        vmovaps ymm1,[rdi+rcx+96]
        vsubps  ymm1,ymm1,ymm0
        vfmadd231ps ymm0,ymm1,ymm2
        vmovaps [rdi+rcx],ymm0
        sub     ecx,32
        jns     .mix
        call    ortho
        vbroadcastss xmm0,[V(vPush)]
        vmulps  xmm0,xmm0,[rdi+48]
        vmovaps [rdi+48],xmm0
        ; a light runs through them, two times a bar
        fld     dword [V(vBar)]
        fadd    st0,st0
        fsub    dword [V(vH)]
        fld     st0
        frndint
        fsubp
        fmul    dword [C(c16)]
        call    bump
        fadd    dword [C(cAmb)]
        fstp    dword [V(vGlow)]
        pop     rsi
        xor     eax,eax
        call    emit
        add     rsi,BOX*N
        mov     al,1
        call    emit
        sub     rsi,BOX*(N-1)
        dec     byte [V(vI)]
        jns     .block
        ; the room: one more block, but we are in it
        add     esi,BOX*N
        mov     edi,bufA
        call    unit
        mov     dword [rdi+52],F(5.2)
        mov     dword [rdi+80],F(672.0)
        mov     dword [rdi+84],F(288.0)
        mov     dword [rdi+88],F(672.0)
        and     dword [V(vSwirl)],0
        xor     eax,eax
        push    rsi
        call    emit
        pop     rsi
        vmovups xmm0,[vRoom]
        vbroadcastss xmm1,[V(vGain)]
        vmulps  xmm0,xmm0,xmm1
        vmovaps [rsi+112],xmm0
        ret

; st0 = bars -> st0 = how loud and how bright: 0 at both ends of the film
fade:   fld     dword [C(c64)]
        fsub    st0,st1
        fmulp
        fmul    dword [C(cFade)]
        call    bump
        fld1
        fsubrp
        ret
