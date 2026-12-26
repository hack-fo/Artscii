; ------------------------------------------------------------------------------------------------ one line of letters
SOFT    equ     1536                    ; bytes: the glow of one column of dots, for letters up to 96 dots high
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
        mov     r10d,[V(vLetter)]
        imul    r10d,eax
        add     r10d,[V(vPic)]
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
        lea     edi,[rsp+8+512]         ; (the worker left some room there)
        xor     eax,eax
        mov     ecx,(SOFT+96)/4
        rep     stosd                   ; the glow starts with black at the left edge
        mov     ecx,[V(vCols)]
        mov     [rdi+96],ecx

.pair:  ; which blocks can be seen here at all?
        mov     r9d,esp
        push    ROOM                    ; always, and last
        vunpcklps xmm3,xmm14,xmm15
        mov     esi,BOXES
        mov     cl,2*N                  ; (the rest of ecx is 0 here)
.cull:  vsubps  xmm0,xmm3,[rsi+96]
        vdpps   xmm0,xmm0,xmm0,31h
        vucomiss xmm0,[rsi+104]
        ja      .no
        push    rsi
.no:    sub     esi,-BOX
        dec     ecx                     ; (the short `loop` is slow, and this runs a million times a picture)
        jnz     .cull

        vxorps  ymm8,ymm7,ymm7
        vmovaps ymm12,ymm15
        push    4                       ; four rows of samples
        pop     r8
.row:   vmovaps ymm13,[Y(kBig)]
        xor     eax,eax
        sub     edi,96
        push    24
        pop     rcx
        rep     stosd                   ; no light yet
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
        vmovups [rdi+rdx],ymm5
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
        ; a block is met where we go in, the room where we go out
        cmp     esi,r9d                 ; (the last one is the room)
        jne     .hit
        vmovaps ymm0,ymm1
        vmovaps ymm1,ymm13
.hit:   vcmpltps ymm6,ymm0,ymm1         ; and only if nothing is nearer
        vblendvps ymm13,ymm13,ymm0,ymm6
        ; where on its side? x^8 + y^8 + z^8 is 0 in the middle and grows quickly at the edge
        push    64
        pop     rdx
        vxorps  ymm4,ymm4,ymm4
        vxorps  ymm7,ymm7,ymm7
.p:     vbroadcastss ymm5,[rax+rdx+12]
        vfmsub231ps ymm5,ymm0,[rdi+rdx]
        vfmadd231ps ymm7,ymm5,ymm5      ; (distance from the middle of the room)
        vbroadcastss ymm3,[rax+rdx+20]
        vmulps  ymm5,ymm5,ymm3          ; the sides of the room are made of many squares
        vroundps ymm3,ymm5,0
        vsubps  ymm5,ymm5,ymm3
        vaddps  ymm5,ymm5,ymm5
        vmulps  ymm5,ymm5,ymm5
        vmulps  ymm5,ymm5,ymm5
        vfmadd231ps ymm4,ymm5,ymm5
        sub     edx,32
        jns     .p
        cmp     esi,r9d
        je      .room
        vmovaps ymm3,[Y(kTwo)]          ; a block: the middle is bright, the edge is dark
        vsubps  ymm4,ymm3,ymm4
        vxorps  ymm7,ymm7,ymm7          ; what was behind it is gone
        jmp     .paint
.room:  vbroadcastss ymm3,[V(vRing)]    ; the room: only the edges are bright, most of all where the ring runs
        vsubps  ymm3,ymm7,ymm3
        call    thin
        vaddps  ymm2,ymm3,[Y(kHalf)]
        vmovaps ymm7,[Y(kOne)]          ; it is added to what is there: so the floor becomes a mirror

.paint: vmaxps  ymm4,ymm4,[Y(kMin)]
        vmulps  ymm4,ymm4,ymm2
        vmulps  ymm3,ymm0,[Y(kFar)]     ; near is bright, far is dark
        call    thin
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
        cmp     esi,r9d
        jne     .next

        ; sum up blue, green, red and brightness of 4 x 4 samples, for both letters at once
        vmovups ymm0,[rdi-96]
        vmovups ymm1,[rdi-64]
        vmovups ymm2,[rdi-32]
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
        vpalignr ymm9,ymm3,ymm9,4
        vaddps  ymm12,ymm12,[Y(kY)]
        dec     r8d
        jnz     .row
        mov     rsp,r9

.cell:  ; the letter whose ink is spread most like the light: sum of absolute differences, one instruction
        mov     esi,COV+16*94
        push    94
        pop     rcx
        or      edx,-1
.look:  vpsadbw xmm0,xmm9,[rsi]
        vmovhlps xmm1,xmm0,xmm0
        vpaddd  xmm0,xmm0,xmm1
        vmovd   eax,xmm0
        cmp     eax,edx
        jae     .worse
        xchg    edx,eax
        mov     r8d,ecx
.worse: sub     esi,16
        dec     ecx
        jns     .look
        vshufps xmm1,xmm8,xmm8,0FFh     ; brightness
        vrsqrtps xmm2,xmm1
        vmulps  xmm2,xmm8,xmm2          ; thin letters get stronger ink
        vfmadd231ps xmm2,xmm1,[Y(kWhite)] ; and what is very bright turns white
        vbroadcastss xmm3,[V(vGain)]
        vmulps  xmm2,xmm2,xmm3
        vminps  xmm2,xmm2,[Y(kOne)]     ; never brighter than 1
        vmulps  xmm3,xmm2,xmm2
        vmovaps [r11+LIGHT-GLOW],xmm3   ; for the glow of the next picture
%ifdef SIGN
        ; the small line at the bottom right
        mov     eax,r11d
        sub     eax,[V(vSign)]
        shr     eax,4
        cmp     eax,SIGNLEN
        jae     .plain
        movzx   r8d,byte [sSign+rax]
        vmovaps xmm2,[Y(kHalf)]
.plain:
%endif
        ; set it: ink where the letter is, glow everywhere
        imul    r8d,[V(vLetter)]
        add     r8d,[V(vAtlas)]
        vmovaps xmm6,[Y(kSoft)]         ; the glow has no edges: a dot keeps most of what its left neighbour had,
        vmovaps xmm4,[r11]              ; and a line of dots most of the one above
        vmulps  xmm4,xmm4,[Y(kGlowA)]
        mov     eax,[V(vGlowRow)]
        vmovaps xmm7,[r11+rax]          ; it runs towards the glow of the letter below
        vmulps  xmm7,xmm7,[Y(kGlowB)]
        mov     esi,r10d
        mov     edx,[V(vCH)]
        add     edx,edx
.line:  vmovups xmm5,[rdi+rdx*8-SOFT]
        xor     ecx,ecx
.dot:   vfmadd213ps xmm5,xmm6,xmm4
        vpmovzxbd xmm0,[r8+rcx*4]
        vcvtdq2ps xmm0,xmm0
        vfmadd213ps xmm0,xmm2,xmm5
        vcvtps2dq xmm0,xmm0
        vpackusdw xmm0,xmm0,xmm0
        vpackuswb xmm0,xmm0,xmm0
        vmovd   [rsi+rcx*4],xmm0
        inc     ecx
        cmp     ecx,[V(vCW)]
        jb      .dot
        vmovups [rdi+rdx*8-SOFT],xmm5
        vfmadd213ps xmm4,xmm6,xmm7
        add     esi,[V(vPitch)]
        add     r8d,[V(vPitch)]
        sub     edx,2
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
blur:   mov     edi,GLOW-16
        mov     esi,LIGHT-GLOW          ; the first time we take the new light
        push    16
        pop     rdx
        mov     eax,edx
        call    .both
        mov     eax,[V(vGlowRow)]
.both:  call    .way
.way:   neg     rax                     ; the neighbour we come from
        mov     ecx,[V(vRows)]
        imul    ecx,[V(vCols)]
.go:    add     edi,edx
        vmovaps xmm1,[rdi+rsi]
        vmovaps xmm0,[rdi+rax]
        vsubps  xmm0,xmm0,xmm1
        vfmadd132ps xmm0,xmm1,[YF(kGlow)]
        vmovaps [rdi],xmm0
        loop    .go
        xor     esi,esi
        neg     edx                     ; we are at the other end now: back again
        ret
