; ------------------------------------------------------------------------------------------------ one line of letters
; Eight rays at a time. A letter has 4 x 4 of them, so a packet of 8 x 4 rays makes two letters.
;   ymm14, ymm15, ymm12   x, y of the rays at the top of the letter, y of this row (z is always 1)
;   ymm13                 distance of the nearest thing so far
;   ymm8, ymm9            for two letters: sum of the light, and brightness of the 16 samples as bytes
;   rdi                   notes: rays as the block sees them, and below that blue, green, red of eight samples
;   r10, r11              where the letter goes in the picture, and its place in the glow

; 1 / (1 + 400 x^2): a thin line where x is 0
thin:   vmulps  ymm3,ymm3,ymm3
        vmulps  ymm3,ymm3,[Y(kLine)]
        vaddps  ymm3,ymm3,[Y(kOne)]
        vrcpps  ymm3,ymm3
        ret

strip:  mov     ebp,YP
        mov     edi,eax
        shl     edi,8
        add     edi,NOTES+96
        mov     r10d,[V(vLetter)]
        imul    r10d,eax
        add     r10d,[V(vBits)]
        mov     r11d,[V(vGlowRow)]
        imul    r11d,eax
        add     r11d,GLOW
        add     eax,eax
        sub     eax,[V(vRows)]
        add     eax,eax
        vcvtsi2ss xmm15,xmm15,eax
        vbroadcastss ymm15,xmm15
        vmulps  ymm15,ymm15,[Y(kY)]
        vmovups ymm14,[V(vX0)]
        mov     eax,[V(vCols)]
        mov     [rdi+96],eax

.pair:  ; which blocks can be seen here at all?
        mov     r9,rsp
        push    ROOM                    ; always, and last
        vunpcklps xmm3,xmm14,xmm15
        mov     esi,BOXES
.cull:  vsubps  xmm0,xmm3,[rsi+96]
        vmulps  xmm0,xmm0,xmm0
        vhaddps xmm0,xmm0,xmm0
        vucomiss xmm0,[rsi+104]
        ja      .no
        push    rsi
.no:    sub     esi,-BOX
        cmp     esi,ROOM
        jb      .cull

        vxorps  ymm8,ymm8,ymm8
        vmovaps ymm12,ymm15
        push    4                       ; four rows of samples
        pop     r8
.row:   vmovaps ymm13,[Y(kBig)]
        vxorps  ymm0,ymm0,ymm0
        vmovaps [rdi-96],ymm0
        vmovaps [rdi-64],ymm0
        vmovaps [rdi-32],ymm0
        mov     esi,esp
.next:  lodsq                           ; the next of them

        ; where do the rays go in, where do they come out? ymm0, ymm1; ymm2: light of the side they meet
        vxorps  ymm0,ymm0,ymm0
        vmovaps ymm1,ymm13
        push    64
        pop     rdx
.axis:  vbroadcastss ymm3,[rax+rdx]
        vbroadcastss ymm4,[rax+rdx+4]
        vbroadcastss ymm5,[rax+rdx+8]
        vfmadd231ps ymm5,ymm14,ymm3
        vfmadd231ps ymm5,ymm12,ymm4
        vmovaps [rdi+rdx],ymm5
        vrcpps  ymm3,ymm5
        vbroadcastss ymm4,[rax+rdx+12]
        vmulps  ymm4,ymm4,ymm3
        vandps  ymm3,ymm3,[Y(kAbs)]
        vsubps  ymm5,ymm4,ymm3
        vaddps  ymm3,ymm3,ymm4
        vminps  ymm1,ymm1,ymm3
        vcmpltps ymm4,ymm0,ymm5
        vmaxps  ymm0,ymm0,ymm5
        vbroadcastss ymm3,[rax+rdx+16]
        vblendvps ymm2,ymm2,ymm3,ymm4
        sub     edx,32
        jns     .axis
        push    64
        pop     rdx
        cmp     eax,ROOM
        je      .room

        ; a block: round corners, 2 - (x^8 + y^8 + z^8)
        vmovaps ymm4,[Y(kTwo)]
.p:     vbroadcastss ymm5,[rax+rdx+12]
        vfmsub231ps ymm5,ymm0,[rdi+rdx]
        vmulps  ymm5,ymm5,ymm5
        vmulps  ymm5,ymm5,ymm5
        vfnmadd231ps ymm4,ymm5,ymm5
        sub     edx,32
        jns     .p
        vmaxps  ymm4,ymm4,[Y(kMin)]
        vmulps  ymm4,ymm4,ymm2
        vcmpltps ymm6,ymm0,ymm1
        vblendvps ymm13,ymm13,ymm0,ymm6
        vxorps  ymm7,ymm7,ymm7          ; what was there is gone
        jmp     .paint

        ; the room: lines, and a ring of light that runs outwards on the snare
.room:  vmovaps ymm0,ymm1
        vmovaps ymm4,[Y(kMin)]
        vxorps  ymm7,ymm7,ymm7
.q:     vbroadcastss ymm5,[rax+rdx+12]
        vfmsub231ps ymm5,ymm0,[rdi+rdx]
        vfmadd231ps ymm7,ymm5,ymm5
        vbroadcastss ymm3,[rax+rdx+20]
        vmulps  ymm3,ymm3,ymm5
        vroundps ymm5,ymm3,0
        vsubps  ymm3,ymm3,ymm5
        call    thin
        vaddps  ymm4,ymm4,ymm3
        sub     edx,32
        jns     .q
        vbroadcastss ymm3,[V(vRing)]
        vsubps  ymm3,ymm7,ymm3
        call    thin
        vaddps  ymm3,ymm3,[Y(kLine0)]
        vmulps  ymm4,ymm4,ymm3
        vcmpltps ymm6,ymm1,ymm13        ; nothing nearer? then add it, to the reflections too
        vmovaps ymm7,[Y(kOne)]

.paint: ; near is bright, far is dark
        vmovaps ymm3,[Y(kTwo)]
        vfnmadd231ps ymm3,ymm0,[Y(kFar)]
        vmaxps  ymm3,ymm3,[Y(kMin)]
        vminps  ymm3,ymm3,[Y(kOne)]
        vmulps  ymm4,ymm4,ymm3
        push    64
        pop     rdx
        push    2
        pop     rcx
.col:   vbroadcastss ymm3,[rax+rcx*4+112]
        vmulps  ymm3,ymm3,ymm4
        vfmadd231ps ymm3,ymm7,[rdi+rdx-96]
        vmaskmovps [rdi+rdx-96],ymm6,ymm3
        sub     edx,32
        dec     ecx
        jns     .col
        cmp     eax,ROOM
        jne     .next

        ; sum up blue, green, red and brightness of 4 x 4 samples, for both letters at once
        vmovaps ymm0,[rdi-96]
        vmovaps ymm1,[rdi-64]
        vmovaps ymm2,[rdi-32]
        vmaxps  ymm3,ymm0,ymm1
        vmaxps  ymm3,ymm3,ymm2
        vhaddps ymm0,ymm0,ymm1
        vhaddps ymm2,ymm2,ymm3
        vhaddps ymm0,ymm0,ymm2
        vaddps  ymm8,ymm8,ymm0
        ; and the brightness as 16 bytes, to look for a letter of that shape
        vsqrtps ymm3,ymm3
        vmulps  ymm3,ymm3,[Y(kBig)]
        vcvtps2dq ymm3,ymm3
        vpackusdw ymm3,ymm3,ymm3
        vpackuswb ymm3,ymm3,ymm3
        vpsrldq ymm9,ymm9,4
        vblendps ymm9,ymm9,ymm3,88h
        vaddps  ymm12,ymm12,[Y(kY)]
        dec     r8d
        jnz     .row
        mov     rsp,r9

.cell:  ; the letter whose ink is spread most like the light: sum of absolute differences, one instruction
        mov     esi,COV+16*32
        mov     edx,[V(vAtlas)]
        or      r9d,-1
.look:  vpsadbw xmm0,xmm9,[rsi]
        vmovhlps xmm1,xmm0,xmm0
        vpaddd  xmm0,xmm0,xmm1
        vmovd   eax,xmm0
        cmp     eax,r9d
        jae     .worse
        xchg    r9d,eax
        mov     r8d,edx
.worse: add     edx,[V(vLetter)]
        add     esi,16
        cmp     esi,COV+16*127
        jb      .look
        vshufps xmm1,xmm8,xmm8,0FFh     ; brightness
        vrsqrtps xmm2,xmm1
        vmulps  xmm2,xmm8,xmm2          ; thin letters get stronger ink
        vmulps  xmm2,xmm2,[Y(kInk)]
        vaddps  xmm3,xmm2,[Y(kOne)]
        vdivps  xmm2,xmm2,xmm3          ; never brighter than 1
        vmulps  xmm3,xmm2,xmm2
        vmovaps [r11+LIGHT-GLOW],xmm3   ; for the glow of the next picture
        ; the small line at the bottom right
        mov     eax,r11d
        sub     eax,[V(vSign)]
        shr     eax,4
        cmp     eax,SIGNLEN
        jae     .plain
        movzx   r8d,byte [sSign+rax]
        imul    r8d,[V(vLetter)]
        add     r8d,[V(vAtlas0)]
        vmovaps xmm2,[Y(kLine0)]
.plain: ; set it: ink where the letter is, glow everywhere
        vmovaps xmm4,[Y(kGlow2)]
        vmulps  xmm4,xmm4,[r11]
        vfmadd231ps xmm4,xmm3,[Y(kPaper)]
        vfmadd231ps xmm4,xmm2,[Y(k255)]
        mov     esi,r10d
        mov     r9d,[V(vCH)]
.line:  xor     ecx,ecx
.dot:   vpmovzxbd xmm0,[r8+rcx*4]
        vcvtdq2ps xmm0,xmm0
        vfnmadd213ps xmm0,xmm2,xmm4     ; the letters are black on white: white is no ink
        vcvtps2dq xmm0,xmm0
        vpackusdw xmm0,xmm0,xmm0
        vpackuswb xmm0,xmm0,xmm0
        vmovd   [rsi+rcx*4],xmm0
        inc     ecx
        cmp     ecx,[V(vCW)]
        jb      .dot
        add     esi,[V(vPitch)]
        add     r8d,[V(vPitch)]
        dec     r9d
        jnz     .line
        lea     r10d,[r10+rcx*4]
        add     r11d,16
        vextractf128 xmm8,ymm8,1
        vextractf128 xmm9,ymm9,1
        test    r11b,16
        jnz     .cell
        vaddps  ymm14,ymm14,[Y(kX8)]
        sub     dword [rdi+96],2
        jnz     .pair
        ret

; The glow: every letter takes over most of its neighbour's light, running to and fro, down and up.
blur:   mov     esi,LIGHT
        mov     edi,GLOW
        mov     ecx,[V(vCells)]
        shl     ecx,2
        rep     movsd
        push    16
        pop     rax
        call    .both
        mov     eax,[V(vGlowRow)]
.both:  call    .way
.way:   neg     rax
        mov     edi,GLOW
        push    16
        pop     rdx
        mov     ecx,[V(vCells)]
        test    rax,rax
        js      .go
        lea     edi,[rcx-1]
        shl     edi,4
        add     edi,GLOW
        neg     rdx
.go:    vmovaps xmm1,[rdi]
        vmovaps xmm0,[rdi+rax]
        vsubps  xmm0,xmm0,xmm1
        vfmadd132ps xmm0,xmm1,[YF(kGlow)]
        vmovaps [rdi],xmm0
        add     rdi,rdx
        loop    .go
        ret
sSign   db      "artscii by hack.fo"
SIGNLEN equ     $-sSign
