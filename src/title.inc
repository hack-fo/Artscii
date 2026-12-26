; ------------------------------------------------------------------------------------------------ large words, only with nasm -DTITLE="'LINE 1|LINE 2'"
; They stand in front of the first four seconds. Windows draws them once, a dot for every ray; the rays that meet them see white.
%ifdef TITLE
%strlen TITLEN TITLE
sTitle  db      TITLE,"|"
c255    dd      F(255.0)
cGone   dd      F(4.0)                  ; seconds
cDark   dd      F(0.85)                 ; how much darker the picture is behind them
%ifdef SONG
cSecond dd      F(1.0e7)
%else
cSecond dd      F(1.3793103)            ; seconds in a bar
%endif

; edi: the first letter of a line -> eax: how many
titlen: or      eax,-1
.more:  inc     eax
        cmp     byte [rdi+rax],"|"
        jne     .more
        ret

%macro  TITLE_START 0
        ; the size: so that the longest line fits
        mov     edi,sTitle
        xor     esi,esi                 ; letters in the longest
        xor     r12d,r12d               ; lines
%%long: call    titlen
        cmp     esi,eax
        cmovb   esi,eax
        inc     r12d
        lea     edi,[rdi+rax+1]
        cmp     edi,sTitle+TITLEN
        jbe     %%long
        inc     esi
        imul    eax,[V(vCols)],4
        cdq
        div     esi
        xchg    esi,eax
        mov     eax,[V(vRows)]          ; and all lines
        add     eax,eax
        cdq
        div     r12d
        cmp     eax,esi
        cmova   eax,esi
        mov     r13d,eax                ; width of a letter, in rays
        lea     r14d,[rax+rax*2]
        shr     r14d,1                  ; and its height
        ; a white picture
        push    rax
        push    0FF0062h
        push    rax
        push    rax
        push    rax
        push    qword [V(vBmi+4)]
        sub     rsp,32
        imul    r8d,[V(vCH)],96
        mov     r15d,r8d
        imul    eax,[V(vRows)],4
        mov     [rsp+40],r8             ; (the source is not looked at)
        mov     r9d,[V(vBmi+4)]
        xor     edx,edx
        mov     ecx,[V(vMem)]
        mov     [rsp+32],rax
        call    [W(BitBlt)]
        xor     eax,eax
        push    sFont
        push    31h
        push    4
        push    rax
        push    rax
        push    rax
        push    rax
        push    rax
        push    rax
        push    900
        sub     rsp,32
        xor     r9d,r9d
        xor     r8d,r8d
        mov     edx,r13d
        mov     ecx,r14d
        call    [W(CreateFontA)]
        xchg    edx,eax
        mov     ecx,[V(vMem)]
        call    [W(SelectObject)]
        ; the lines, in the middle
        mov     eax,[V(vRows)]
        add     eax,eax
        imul    ecx,r12d,1
        imul    ecx,r14d
        shr     ecx,1
        sub     eax,ecx
        add     r15d,eax
        mov     edi,sTitle
%%line: call    titlen
        xchg    esi,eax
        mov     r9d,edi
        push    rax
        push    rsi
        sub     rsp,32
        mov     eax,[V(vCols)]
        add     eax,eax
        imul    edx,esi,1
        imul    edx,r13d
        shr     edx,1
        sub     eax,edx
        xchg    edx,eax
        mov     r8d,r15d
        mov     ecx,[V(vMem)]
        call    [W(TextOutA)]
        add     rsp,48
        add     r15d,r14d
        lea     edi,[rdi+rsi+1]
        cmp     edi,sTitle+TITLEN
        jbe     %%line
        xor     ecx,ecx
        call    [W(GetDC)]              ; (whatever it answers: now everything is drawn)
        ; from the picture into the order in which the rays ask: a pair of letters after the other, 4 x 8 each
        imul    r8d,[V(vLetter)],96
        add     r8d,[V(vAtlas)]
        imul    r9d,[V(vRows)],4
        xor     r10d,r10d               ; line of rays
%%y:    imul    r11d,[V(vCols)],4
        xor     ecx,ecx
%%x:    mov     eax,r10d
        shr     eax,2
        imul    eax,[V(vCols)]
        mov     edx,ecx
        shr     edx,3
        lea     eax,[rax+rdx*2]
        shl     eax,4
        mov     edx,r10d
        and     edx,3
        lea     eax,[rax+rdx*8]
        mov     edx,ecx
        and     edx,7
        add     eax,edx
        mov     dl,[r8+rcx*4]
        not     dl
        mov     [WORDS+rax],dl
        inc     ecx
        cmp     ecx,r11d
        jb      %%x
        add     r8d,[V(vPitch)]
        inc     r10d
        cmp     r10d,r9d
        jb      %%y
%endmacro

; how strong they are: 1, in the last half second falling to 0; behind them the picture is dark, but there at once
%macro  TITLE_TIME 0
        fld     dword [cGone]
%ifdef SONG
        fld     dword [V(vSong)]
        fdiv    dword [V(vClock)]
        fdiv    dword [cSecond]
%else
        fld     dword [V(vBar)]
        fmul    dword [cSecond]
%endif
        fsubp
        fadd    st0,st0
        fstp    dword [vTitle]
        vmovss  xmm0,[vTitle]
        vminss  xmm0,xmm0,[C(kOne)]
        vxorps  xmm1,xmm1,xmm1
        vmaxss  xmm0,xmm0,xmm1
        vmovss  [vTitle],xmm0
        vmulss  xmm1,xmm0,[C(cQuarter)]
        vmaxss  xmm1,xmm1,[V(vGain)]
        vmovss  [V(vGain)],xmm1
        vmulss  xmm1,xmm0,[cDark]
        vmovss  xmm2,[C(kOne)]
        vsubss  xmm2,xmm2,xmm1
        vmovss  [vBehind],xmm2
        vdivss  xmm0,xmm0,[c255]
        vmovss  [vTitle],xmm0
%endmacro

; ymm0, 1, 2: blue, green, red of a row of samples, r8d: 4 to 1, the row
%macro  TITLE_ROW 0
        imul    rax,r8,-8
        vpmovzxbd ymm3,[r11+rax+WORDS-GLOW+32]
        vcvtdq2ps ymm3,ymm3
        vbroadcastss ymm4,[vTitle]
        vmulps  ymm3,ymm3,ymm4
        vbroadcastss ymm4,[vBehind]
        vfmadd213ps ymm0,ymm4,ymm3
        vfmadd213ps ymm1,ymm4,ymm3
        vfmadd213ps ymm2,ymm4,ymm3
%endmacro
%else
%macro  TITLE_START 0
%endmacro
%macro  TITLE_TIME 0
%endmacro
%macro  TITLE_ROW 0
%endmacro
%endif
