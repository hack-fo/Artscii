; ------------------------------------------------------------------------------------------------ the lead (nasm -DSONG)
; The song leads. The show is a row of acts, 8 to 32 bars each, that begin where the song changes most. One word for each act:
; bit 0: its first bar, 16: its shape (see tables.inc), 24: its colours. (16 bytes each, see ACTS)
; Your own plan instead: nasm -DPLAN="'plan.inc'", see plan.inc

LONGEST equ     6400*2*NS               ; 64 seconds
DROP    equ     48                      ; how much more a cut at the strongest drop is worth

        align   4
cDrop   dd      F(640.0)                ; three bass bands a third of an octave louder than before, all bands more than average
%ifdef PLAN
%assign ACTSUM 0
%macro  ACT 3                           ; shape, bars, colours
%if %1 < 0 || %1 > SPIKES || %2 < 1 || %2 > 255 || (%3) & ~77h
%error ACT: a shape, 1 to 255 bars, a colour + 16 * a second one
%endif
%assign ACTSUM ACTSUM+1
        db      %1,%2,%3
%endmacro
%deftok BOM `\xEF\xBB\xBF`                ; (three bytes some editors put in front of the text: nothing)
%define %[BOM]
[warning error=label-orphan]            ; (a word alone on a line would be a label)
bPlan:
%include PLAN
bPlanEnd:
[warning *label-orphan]
%if ACTSUM = 0
%error PLAN: no ACT in it
%endif
%endif

; ecx = a bar -> rdi = its first note
note:   push    rcx
        pop     rax
        shl     rax,32
        movsxd  rdx,dword [S(vPhase)]
        sub     rax,rdx
        cqo
        idiv    r9
        shl     eax,6
        lea     edi,[rax+NOTE]
        cmp     edi,r13d
        cmova   edi,r13d
        ret

%macro  STOREACT 0                      ; the act eax goes to rdi, and once more right before the next one
        stosd
        mov     [rdi+8],eax
        add     edi,12
%endmacro

; The plan, made once. r13 = end of the notes, r9 = bars in a note, r8 = bytes of notes in two bars, as HEAR left them
%macro  LEAD 0
        lea     eax,[r13-NOTEAT+16*NS]  ; (a little more: a song may be cut right on a bar)
        shr     eax,6
        imul    rax,r9
        movsxd  rdx,dword [S(vPhase)]
        add     rax,rdx
        jns     %%some                  ; (not even half a bar)
        xor     eax,eax
%%some: shr     rax,32
        inc     eax
        mov     [S(vWork)],eax
        xchg    ebp,eax                 ; ebp = how many bars
        fild    dword [S(vWork)]
        fidiv   dword [r13+32]
        fstp    dword [S(vFlow)]
%ifdef PLAN
        xor     ecx,ecx
        mov     edi,ACTS
%%begin: mov    esi,bPlan
%%act:  lodsb
        mov     dl,al
        lodsb
        movzx   r8d,al
        lodsb
        shl     eax,8
        mov     al,dl
        shl     eax,16
        or      eax,ecx
        STOREACT
        add     ecx,r8d
        cmp     ecx,ebp
        jae     %%end
        inc     ecx                     ; (less than a bar is left: no new act for it)
        cmp     ecx,ebp
        jae     %%end
        dec     ecx
        cmp     esi,bPlanEnd
        jb      %%act
        jmp     %%begin
%%end:
%else
        ; how much changes at each bar: two bars after it against two before
        mov     r10d,ebp                ; r10 = the strongest drop; without one the end of the song
        vcvtsi2ss xmm4,xmm4,r8d         ; (so strong it has to be)
        vmulss  xmm4,xmm4,xmm4
        vmulss  xmm4,xmm4,[cDrop]
        xor     ecx,ecx
        mov     esi,CUTS
%%bar:  call    note
        mov     eax,[rdi+32]
        mov     [rsi+12],eax            ; +12: loudness up to here
        lea     eax,[rcx+7]
        cmp     eax,ebp
        jae     %%small
        cmp     eax,15
        jb      %%small
        call    bass
        vmaxss  xmm3,xmm1,xmm7          ; bass that comes in counts twice more
        vcvtss2si edx,xmm3
        mov     eax,[rdi+r8+32]
        sub     eax,[rdi+32]
        vcvtsi2ss xmm2,xmm2,eax
        vmulss  xmm1,xmm1,xmm2          ; a drop: much bass comes in, and it is loud from there on
        vucomiss xmm1,xmm4
        jbe     %%less
        vmovaps xmm4,xmm1
        mov     r10d,ecx
%%less: vpabsd  ymm0,ymm0
        call    halves
        vphaddd xmm0,xmm0,xmm0
        vmovd   [rsi],xmm0              ; +0: what a cut is worth here
        add     edx,edx
        add     [rsi],edx
%%small: add    esi,16
        inc     ecx
        lea     eax,[rbp+32]
        cmp     ecx,eax
        jbe     %%bar
        ; always a cut at the strongest drop, and eight bars before it
        imul    eax,r8d,DROP
        imul    ecx,r10d,16
        add     ecx,CUTS
        add     [rcx-8*16],eax
        add     [rcx],eax
        ; from the end back: which length is best from each bar on? An act costs something, eight bars are how people count
        imul    esi,ebp,16
        add     esi,CUTS-16
        mov     eax,LONGEST
        cdq
        div     r8d
        push    32
        pop     rcx
        cmp     eax,ecx
        cmova   eax,ecx
        xchg    r12d,eax                ; the longest act: 32 bars, or a minute
%%cut:  mov     ecx,r12d
        mov     edx,80000000h
%%long: mov     eax,ecx
        or      al,8
        tzcnt   eax,eax
        sub     eax,6
        imul    eax,r8d
        shl     eax,3
        lea     edi,[rsi+rcx*8]
        add     eax,[rdi+rcx*8]
        add     eax,[rdi+rcx*8+4]
        cmp     eax,edx
        jl      %%short
        mov     edx,eax
        mov     [rsi+8],ecx             ; +8: that length
%%short: dec    ecx
        cmp     cl,8
        jae     %%long
        mov     [rsi+4],edx             ; +4: what all is worth from here on
        sub     esi,16
        cmp     esi,CUTS
        jae     %%cut
        ; from the beginning on: the shapes. Three for loud acts and three for calm ones, each in turn; how long the song is and
        ; how loud all of it makes the number that says where they begin, which way round, and the colours
        xor     ecx,ecx
        add     esi,16                  ; = CUTS
        mov     edi,ACTS
        imul    eax,[r13+32],9E3779B1h
        and     eax,80000F0Fh
        mov     [S(vLuck)],eax          ; (two counters)
        shr     eax,31
        inc     eax
        xchg    r11d,eax
%%act:  push    rcx
        mov     ecx,[rsi+8]             ; its length
        push    rcx
        imul    edx,ecx,16
        mov     eax,[rsi+rdx+12]
        sub     eax,[rsi+12]
        add     esi,edx
        imul    rax,rbp
        mov     edx,[r13+32]
        imul    rdx,rcx
        cmp     rax,rdx                 ; softer than the average?
        sbb     edx,edx
        neg     edx
        add     [S(vLuck)+rdx],r11b
        movzx   eax,byte [S(vLuck)+rdx]
        mov     ecx,eax
        and     ecx,7
        mov     ch,[bPairs+rcx]
        mov     cl,3
        div     cl
        movzx   eax,ah
        lea     edx,[rdx+rdx*2]
        mov     al,[bShape+rdx+rax]
        mov     ah,ch
        pop     rdx
        pop     rcx
        add     edx,ecx                 ; where the next one begins
        cmp     ecx,r10d
        je      %%cube
        cmp     edx,r10d
        jne     %%other
%%cube: movzx   eax,word [bCube]        ; before the strongest drop and after it
%%other: shl    eax,16
        or      eax,ecx
        STOREACT
        mov     ecx,edx
        cmp     ecx,ebp
        jb      %%act
%endif
        inc     ecx
        mov     [rdi],ecx
        ; the cube turns until its act is over. A second cube right after it is whole for eight bars, then it turns, too
        mov     esi,ACTS
%%whole: movzx  ecx,word [rsi]
        cmp     byte [rsi+2],CUBE
        jne     %%leaves                ; (another shape: the cube before it is still on its way out)
        cmp     byte [rsi-2],CUBE
        je      %%own
        mov     cx,[rsi+16]
%%own:  call    note
        mov     ebp,[rdi+36]
        add     ecx,8
        call    note
        mov     edx,[rdi+36]
%%leaves: mov   [rsi+4],ebp
        mov     [rsi+8],edx
        add     esi,16
        cmp     dword [rsi+16],0        ; (after the last one stands how many bars there are)
        jne     %%whole
%endmacro

; For every picture: vSong notes since we began ->
;   vPart, vPrev  the shape, and the one before       vAge   bars since this one began    vShow  the same, 0 to 8 at its end
;   vBar   the clock of all movement: as fast as the song is loud, one bar a bar on average
;   vTurn  hits until now, the last one moves in      vCube  turns until the cube is whole
;   vKick  1 at a kick, then falling                  vWave  how far its light has run, 1 at the end
;   vSnare 1 at a snare, then falling                 vRing  how far its ring on the floor has run
;   vPush  how far bass and snare push the blocks apart  vHue   the colours, of both shapes   vGain  fade in and out
%macro  LEAD_TIME 0
        fld     dword [V(vSong)]
        fld     st0
        fadd    dword [V(vStart)]
        fld     st0
        fisttp  dword [V(vTmp)]
        mov     edi,[V(vTmp)]
        shl     edi,6
        add     edi,NOTE
        fld     st0
        fisub   dword [V(vTmp)]         ; how much of this note is over; it stays to the end
        fild    dword [rdi+NS+32]
        fisub   dword [rdi+32]
        fmul    st0,st1
        fiadd   dword [rdi+32]
        fmul    dword [V(vFlow)]
        fstp    dword [V(vBar)]
        fxch
        fimul   dword [V(vPace)]
        fiadd   dword [V(vPhase)]
        fmul    dword [C(cTurn)]
        fadd    dword [C(kOne)]         ; the bar of the song, and one more: a shape needs a bar to come together
        fld     st0
        fisttp  dword [V(vTmp)]
        mov     eax,[V(vTmp)]
        mov     esi,ACTS-16
%%act:  add     esi,16
        cmp     ax,[rsi+16]
        jae     %%act
        vpmovzxbd ymm0,[rsi-4]
        vmovdqu [V(vAct)],ymm0
        movzx   eax,word [rsi]
        mov     [V(vTmp)],eax
        fisub   dword [V(vTmp)]
        fst     dword [V(vAge)]
        movzx   ecx,word [rsi+16]
        sub     ecx,eax
        mov     [V(vTmp)],ecx
        fidiv   dword [V(vTmp)]
        fmul    dword [C(c8)]
        fstp    dword [V(vShow)]

        fild    dword [rdi+40]
        fadd    st0,st1
        fld     st0
        fmul    dword [C(cSwift)]
        fadd    dword [C(c09)]
        fstp    dword [V(vRing)]
        fmul    dword [C(cShort)]
        call    bump
        fstp    dword [V(vSnare)]
        fild    dword [rdi+44]
        fadd    st0,st1
        fld     st0
        fmul    dword [C(cSwift)]
        fstp    dword [V(vWave)]
        fmul    dword [C(cShort)]
        call    bump
        fstp    dword [V(vKick)]
        fiadd   dword [rdi+48]
        fmul    dword [C(cTwist)]
        call    bump
        fisubr  dword [rdi+36]
        fst     dword [V(vTurn)]
        fild    dword [rsi+4]
        fsub    st0,st1
        fxch
        fisub   dword [rsi+8]
        fcomi   st0,st1
        fcmovb  st0,st1
        fstp    dword [V(vCube)]
        fstp    st0
        vmovdqa ymm0,[rdi+5*NS]
        vpsubd  ymm0,ymm0,[rdi-5*NS]
        vmovdqa ymm1,[rdi+80*NS]        ; against what is usual around it
        vpsubd  ymm1,ymm1,[rdi-80*NS]
        vpsrad  ymm1,ymm1,4
        vpsubd  ymm0,ymm0,ymm1
        call    bass.of
        vmulss  xmm1,xmm1,[C(cBass)]
        vaddss  xmm1,xmm1,[C(kOne)]
        vmovss  xmm0,[V(vSnare)]        ; and so does the snare
        vfmadd231ss xmm1,xmm0,[C(cTwist)]
        vmovss  [V(vPush)],xmm1
        vzeroupper
%endmacro
