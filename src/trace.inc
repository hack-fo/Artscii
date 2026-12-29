; ------------------------------------------------------------------------------------------------ one line of letters
LETTERS equ     40                      ; from the space to the H: dots, lines, and what is dense
SOFT    equ     1536                    ; bytes: the glow of one column of dots, for letters up to 96 dots high,
SOFTAT  equ     112                     ; and where it is
; Eight rays at a time. A letter has 4 x 4 of them, so a packet of 8 x 4 rays makes two letters.
;   ymm14, ymm15, ymm12   x, y of the rays at the top of the letter, y of this row (z is always 1)
;   ymm13                 distance of the nearest thing so far
;   ymm8, ymm9            for two letters: sum of the light, and brightness of the 16 samples as bytes
;   rdi                   notes: rays as the block sees them, below that blue, green, red of eight samples, above it the glow
;   r10, r11              where the letter goes in the picture, and its place in the glow

; ymm3 = 1 / (1 + x^2)
thin:   vmulps  ymm3,ymm3,ymm3
        vaddps  ymm3,ymm3,[Y(kOne)]
        vrcpps  ymm3,ymm3
        ret

; one of the three colours of eight samples: light ymm4, side ymm2, where ymm6; ymm7: how much of what was there stays
colour1: vpermps ymm3,ymm2,[rax+rdx]
        vmulps  ymm3,ymm3,ymm4
        vfmadd231ps ymm3,ymm7,[rdi+rdx-96]
        vmaskmovps [rdi+rdx-96],ymm6,ymm3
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
        vmovups ymm14,[rbp-YP+vX0]
        lea     edi,[rsp+8+512+96]      ; (the worker left some room there)
        push    rdi
        xor     eax,eax
        mov     ecx,(SOFTAT+16+SOFT)/4
        rep     stosd                   ; the glow starts with black at the left edge
        pop     rdi
        mov     ecx,[V(vCols)]
        mov     [rdi+96],ecx

.pair:  ; which blocks can be seen here at all?
        mov     r9d,esp
        push    ROOM                    ; always, and last
        vunpcklps xmm3,xmm14,xmm15
%ifdef SONG
        mov     cl,2*N                  ; (the rest of ecx is 0 here)
.cull:  mov     esi,[ORDER+rcx*4]       ; the farthest first: the last one stands on top. (The first place has the room)
        vsubps  xmm0,xmm3,[rsi+96]
        vandps  xmm0,xmm0,[Y(kAbs)]
        vcmpnltps xmm0,xmm0,[rsi+112]
        vmovmskps eax,xmm0
        test    al,3
        jnz     .no
%else
        mov     esi,BOXES
        mov     cl,2*N                  ; (the rest of ecx is 0 here)
.cull:  vsubps  xmm0,xmm3,[rsi+96]
        vdpps   xmm0,xmm0,xmm0,31h
        vucomiss xmm0,[rsi+104]
        ja      .no
%endif
        push    rsi
.no:
%ifndef SONG
        sub     esi,-BOX
%endif
        dec     ecx                     ; (the short `loop` is slow, and this runs a million times a picture)
        jnz     .cull

        vxorps  ymm8,ymm0,ymm0
        vxorps  ymm11,ymm0,ymm0
        vmovaps ymm12,ymm15
        vmovups ymm10,[r11]             ; how near things were round these two letters in the last picture
        vpermilps ymm10,ymm10,0FFh
        push    4                       ; four rows of samples
        pop     r8
.row:   vmovaps ymm13,[Y(kBig)]
        xor     eax,eax
        sub     edi,96
        push    24
        pop     rcx
        rep     stosd                   ; no light yet
        mov     esi,esp
.next:  cmp     esi,r9d
        je      .seen
        lodsq                           ; the next of them
%ifdef SONG
        vbroadcastss ymm3,[rax+104]     ; is it, and all after it, behind what these eight rays have met? Then only the room is left
        vcmpltps ymm3,ymm3,ymm13
        vtestps ymm3,ymm3
        jnz     .near
        lea     esi,[r9-8]
        lodsq
.near:
%endif

        ; where do the rays go in, where do they come out? ymm0, ymm1; ymm2: number of the side they meet
        vmovaps ymm0,[Y(kNear)]
        vmovaps ymm1,ymm13
        xor     edx,edx
.axis:  vbroadcastss ymm3,[rax+rdx]
        vbroadcastss ymm4,[rax+rdx+4]
        vbroadcastss ymm5,[rax+rdx+8]
        vfmadd231ps ymm5,ymm14,ymm3
        vfmadd231ps ymm5,ymm12,ymm4
        vmovups [rdi+rdx],ymm5
        vpsrld  ymm6,ymm5,31
        vpbroadcastd ymm7,[rax+rdx+20]
        vpaddd  ymm6,ymm6,ymm7
        vrcpps  ymm3,ymm5
        vbroadcastss ymm4,[rax+rdx+12]
        vmulps  ymm4,ymm4,ymm3
        vandps  ymm3,ymm3,[Y(kAbs)]
        vsubps  ymm5,ymm4,ymm3
        vaddps  ymm3,ymm3,ymm4
        vminps  ymm1,ymm3,ymm1          ; (in this order: a ray along the side gives no number, and that is passed over)
        vcmpltps ymm4,ymm0,ymm5
        vmaxps  ymm0,ymm5,ymm0
        vblendvps ymm2,ymm2,ymm6,ymm4
        vcmpltps ymm6,ymm0,ymm1         ; none of the eight can meet it any more?
        vmovmskps ecx,ymm6
        test    ecx,ecx
        jz      .next
        add     edx,32
        cmp     dl,96
        jb      .axis
        ; a block is met where we go in, the room where we go out
        cmp     esi,r9d                 ; (the last one is the room)
        jne     .hit
        vmovaps ymm0,ymm1
        vmovaps ymm1,ymm13
.hit:   vcmpltps ymm6,ymm0,ymm1         ; and only if nothing is nearer
        vcmpneqps ymm3,ymm0,[Y(kNear)]  ; (a block we are in is not seen)
        vandps  ymm6,ymm6,ymm3
        vblendvps ymm13,ymm13,ymm0,ymm6
        ; where on its side? x^8 + y^8 + z^8 is 0 in the middle and grows quickly at the edge
        push    64
        pop     rdx
        vxorps  ymm4,ymm4,ymm4
        vxorps  ymm7,ymm7,ymm7
.p:     vbroadcastss ymm5,[rax+rdx+12]
        vfmsub231ps ymm5,ymm0,[rdi+rdx]
        vfmadd231ps ymm7,ymm5,ymm5      ; (distance from the middle of the room)
%ifdef SONG
        vbroadcastss ymm3,[rax+rdx+16]
%else
        vbroadcastss ymm3,[rax+112]
%endif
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
        vbroadcastss ymm3,[rax+108]     ; a block: black at the edge
        vsubps  ymm4,ymm3,ymm4
        vmulps  ymm4,ymm4,[Y(kNear)]    ; (how sharp it is)
        vbroadcastss ymm3,[V(vNear)]
        vsubps  ymm3,ymm0,ymm3
        vxorps  ymm7,ymm7,ymm7          ; what was behind it is gone
        vmaxps  ymm3,ymm3,ymm7
        vmulps  ymm3,ymm3,[Y(kFog)]
        jmp     .paint
.room:  vbroadcastss ymm3,[V(vRing)]    ; the room: only the lines are bright, most of all where the ring runs
        vsubps  ymm3,ymm7,ymm3
        vmulps  ymm3,ymm3,[Y(kRing)]
        call    thin
        vaddps  ymm3,ymm3,[Y(kOne)]
        vmulps  ymm4,ymm4,ymm4
        vmulps  ymm4,ymm4,ymm4
        vmulps  ymm4,ymm4,ymm3
        vmovaps ymm7,[Y(kOne)]          ; it is added to what is there: so the floor becomes a mirror
        vmulps  ymm3,ymm0,[Y(kMin)]

.paint: call    thin                    ; near is bright, far is dark
        vmaxps  ymm4,ymm4,[Y(kMin)]
        vminps  ymm4,ymm4,[Y(kOne)]
        vmulps  ymm4,ymm4,ymm3
        sub     eax,-128
        push    64
        pop     rdx
        call    colour1
        xor     edx,edx
        call    colour1
        vmulps  ymm4,ymm4,ymm4          ; green goes first where it gets dark: no brown, no grey
        mov     dl,32
        call    colour1
        jmp     .next

.seen:
        ; round what is near, all that is farther away is black
        vrcpps  ymm3,ymm13
        vaddps  ymm11,ymm11,ymm3
        vmovaps ymm3,[Y(kNear)]
        vmulps  ymm4,ymm13,[Y(kHalo)]
        vfnmadd231ps ymm3,ymm4,ymm10
        vmaxps  ymm3,ymm3,[Y(kMin)]     ; (never quite: a letter without any light has no colour)
%ifdef SONG
        vbroadcastss ymm4,[V(vRim)]
        vmaxps  ymm3,ymm3,ymm4
%endif
        vminps  ymm3,ymm3,[Y(kOne)]
        ; sum up blue, green, red and brightness of 4 x 4 samples, for both letters at once
        vmulps  ymm0,ymm3,[rdi-96]
        vmulps  ymm1,ymm3,[rdi-64]
        vmulps  ymm2,ymm3,[rdi-32]
        TITLE_ROW
        vmaxps  ymm3,ymm0,ymm1
        vmaxps  ymm3,ymm3,ymm2
        vhaddps ymm0,ymm0,ymm1
        vhaddps ymm2,ymm2,ymm3
        vhaddps ymm0,ymm0,ymm2
        vaddps  ymm8,ymm8,ymm0
        ; and the brightness as 16 bytes, to look for a letter of that shape
        vmulps  ymm3,ymm3,[Y(kBig)]
        vcvtps2dq ymm3,ymm3
        vpackusdw ymm3,ymm3,ymm3
        vpackuswb ymm3,ymm3,ymm3
        vpalignr ymm9,ymm3,ymm9,4
        vaddps  ymm12,ymm12,[Y(kY)]
        dec     r8d
        jnz     .row
        mov     rsp,r9
        vhaddps ymm0,ymm11,ymm11
        vhaddps ymm11,ymm0,ymm0

.cell:  ; the letter whose ink is spread most like the light: sum of absolute differences, one instruction
        imul    eax,r11d,9E3779B1h      ; not the same letter everywhere where the light is the same
        shr     eax,28
        vmovd   xmm0,eax
        vpbroadcastb xmm0,xmm0
        vpsubusb ymm9,ymm9,ymm0         ; (all of ymm9: its upper half is the letter on the right)
%ifdef SONG
        mov     ecx,[vLetters]
        mov     esi,ecx
        shl     esi,4
        add     esi,COV
%else
        mov     esi,COV+16*LETTERS
        push    LETTERS
        pop     rcx
%endif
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
%ifdef SONG
        vmulps  xmm3,xmm2,[Y(kNear)]    ; what is too bright gets less of all three colours: no white, no skin
        vminps  xmm3,xmm3,[Y(kOne)]
%endif
        vmulps  xmm2,xmm8,xmm2          ; thin letters get stronger ink
%ifdef SONG
        vmulps  xmm2,xmm2,xmm3
%else
        vfmadd231ps xmm2,xmm1,[Y(kMin)] ; and what is very bright turns white
%endif
        vbroadcastss xmm3,[V(vGain)]
        vmulps  xmm2,xmm2,xmm3
        vminps  xmm2,xmm2,[Y(kOne)]     ; never brighter than 1
        vmulps  xmm3,xmm2,xmm2
        vblendps xmm3,xmm3,xmm11,8
        vmovaps [r11+LIGHT-GLOW],xmm3   ; for the glow and the black rims of the next picture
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
        imul    edx,[V(vCH)],16
.line:  vmovups xmm5,[rdi+rdx+SOFTAT]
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
        vmovups [rdi+rdx+SOFTAT],xmm5
        vfmadd213ps xmm4,xmm6,xmm7
        add     esi,[V(vPitch)]
        add     r8d,[V(vPitch)]
        sub     edx,16
        jnz     .line
        lea     r10d,[r10+rcx*4]
        add     r11d,16
        vextractf128 xmm8,ymm8,1
        vextractf128 xmm9,ymm9,1
        vextractf128 xmm11,ymm11,1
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
