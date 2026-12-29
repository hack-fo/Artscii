; ------------------------------------------------------------------------------------------------ the lead (nasm -DSONG)
; The song leads. The show is a row of acts, 8 to 32 bars each, that begin where the song changes most. One word for each act:
; bit 0: its first bar, 16: its shape (see forms.inc), 24: its colours. (16 bytes each, see ACTS)
; Your own plan instead: nasm -DPLAN="'plan.inc'", see plan.inc

LONGEST equ     6400*2*NS               ; 64 seconds
DROP    equ     48                      ; how much more a cut at the strongest drop is worth

        align   4
cDrop   dd      F(640.0)                ; three bass bands a third of an octave louder than before, all bands more than average
%ifdef PLAN
%assign ACTSUM 0
%macro  ACT 3                           ; shape, bars, colours
%if %1 < 0 || %1 >= KIND+KINDS || %2 < 1 || %2 > 255 || (%3) < 0 || (%3) > 255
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

; eax = an act as in the list -> edi: the numbers of its shape, 64 bytes on
form:   movzx   edx,ax                  ; its first bar makes the luck of this act
        imul    edx,edx,9E3779B1h
        vmovd   xmm1,edx
        vpbroadcastd xmm1,xmm1
        vpand   xmm1,xmm1,[bAct]
        vpaddb  xmm1,xmm1,[MINE]
        shr     eax,16
        movzx   edx,al
        add     al,[MINE2+15]
        and     eax,7
        mov     ah,[bStripe+rax]
        shl     edx,5
        add     edx,bForm
        mov     al,[rdx+7]
        push    2
        pop     rcx
.half:  vpmovzxbd ymm2,xmm1
        vpsrldq xmm1,xmm1,8
        vpmovsxbd ymm0,[rdx+16]
        vpmulld ymm2,ymm2,ymm0
        vcvtdq2ps ymm2,ymm2
        vpmovzxbd ymm0,[rdx]
        vcvtdq2ps ymm0,ymm0
        vbroadcastss ymm3,[C(c256)]
        vfmadd231ps ymm0,ymm2,ymm3
        vmovups [rdi],ymm0
        add     edx,8
        add     edi,32
        loop    .half
        mov     [rdi-64+HOW],ax
        test    al,FIELD                ; columns look towards the middle
        jz      .free
        mov     edx,[rdi-64]
        mov     [rdi-64+20],edx
.free:
        mov     al,[MINE2]               ; which way round the camera goes
        and     al,80h
        xor     [rdi-64+59],al
        ret

; The plan, made once. r13 = end of the notes, r9 = bars in a note, r8 = bytes of notes in two bars, as HEAR left them
%macro  LEAD 0
        ; what belongs to this song alone: luck, and what was heard. The luck is made of steps so wide that FLAC and MP3 of one
        ; song are on the same: how long it is, 0.16 s a step, its tempo, and how loud six bands are against the lowest, 6 dB a step
        vmovdqa ymm2,[vTone]
        vpsrld  ymm2,ymm2,14
        vpermq  ymm1,ymm2,0FFh
        vpshufd ymm1,ymm1,0F5h
        vpsubd  ymm1,ymm2,ymm1
        vpsrad  ymm1,ymm1,9
        mov     edi,MINE
        vmovdqa [rdi],ymm1
        lea     eax,[r13-NOTEAT]
        shr     eax,6+4
        add     eax,r8d
        push    6                       ; (not the highest: MP3 leaves it out)
        pop     rcx
%%step: imul    eax,eax,9E3779B1h
        add     eax,[rdi+rcx*4]
        loop    %%step
        mov     cl,8
%%luck: imul    eax,eax,9E3779B1h
        bswap   eax
        stosd
        loop    %%luck
        ; over it what was heard: how loud each band is against all of them (128 is usual, an octave is 256); in the place of
        ; two of them hits a second, and how far loud and soft parts are apart
        vmovdqa ymm0,ymm2
        call    halves
        vphaddd xmm0,xmm0,xmm0
        vpbroadcastd ymm0,xmm0
        vpsrld  ymm0,ymm0,3
        vpsubd  ymm2,ymm2,ymm0
        vpsrad  ymm2,ymm2,1
        lea     ecx,[r13-NOTEAT]
        shr     ecx,6
        mov     eax,[r13+36]
        shl     eax,14
        xor     edx,edx
        div     ecx
        sub     eax,198
        vpinsrd xmm3,xmm2,eax,3
        mov     eax,[r13+32]
        xor     edx,edx
        div     ecx
        neg     eax
        add     eax,4010
        sar     eax,1
        vextracti128 xmm2,ymm2,1
        vpinsrd xmm2,xmm2,eax,3
        vpackssdw xmm3,xmm3,xmm2
        vpmovzxbw xmm0,[bTone]
        vpaddw  xmm3,xmm3,xmm0
        vpaddw  xmm3,xmm3,xmm0
        vpackuswb xmm3,xmm3,xmm3
        vmovq   rax,xmm3
        bswap   rax                     ; wide, bass, higher bass, low, busy, voice, treble, high treble
        mov     [rdi-32+2],rax          ; R r k tw flow
        mov     [rdi-32+7],rax          ; sizes; spin
        TESTCALL test_mine
        ; its colours: six steps on the way of the colours (128 long), small steps or large ones, from anywhere on it where the
        ; last one still finds room
        movzx   r10d,byte [MINE2+1]
        shr     r10d,5
        add     r10d,7
        imul    edx,r10d,-7
        sub     edx,-128
        movzx   eax,byte [MINE2+2]
        imul    eax,edx
        shr     eax,8
        xchg    r11d,eax
        xor     eax,eax
        mov     esi,bHue
        mov     edi,HUES
        push    6
        pop     rcx
%%hue:  lodsb
        mul     r10b
        add     eax,r11d
        imul    eax,eax,10              ; ah: between which two, al: how near to the second
        movzx   edx,ah
        movzx   eax,al
        vmovd   xmm2,eax
        vpbroadcastd xmm2,xmm2
        lea     edx,[rdx+rdx*2+bPal]
        vpmovzxbd xmm0,[rdx]
        vpmovzxbd xmm1,[rdx+3]
        vpsubd  xmm1,xmm1,xmm0
        vpmulld xmm1,xmm1,xmm2
        vpsrad  xmm1,xmm1,8
        vpaddd  xmm0,xmm0,xmm1
        vcvtdq2ps xmm0,xmm0
        vmovaps [rdi],xmm0
        add     edi,16
        loop    %%hue
%ifdef PLAN
        add     edi,32                  ; behind them the colours that have a name
        mov     esi,bPal
        mov     cl,7
%%name: vpmovzxbd xmm0,[rsi]
        vcvtdq2ps xmm0,xmm0
        vmovaps [rdi],xmm0
        add     esi,3
        add     edi,16
        loop    %%name
%endif
        ; the room: how many squares, along each axis
        mov     edi,vSquares
        mov     esi,MINE2+4
        mov     cl,3
%%room: lodsb
        and     eax,7
        movzx   eax,byte [bRoom+rax]
        vcvtsi2ss xmm0,xmm0,eax
        vmovss  [rdi],xmm0
        add     edi,4
        loop    %%room
        movzx   eax,byte [MINE2+14]
        and     eax,3
        mov     al,[bLetters+rax]
        stosd
        movsx   eax,byte [MINE2+3]
        vcvtsi2ss xmm0,xmm0,eax
        vmulss  xmm0,xmm0,[cWhirl]
        vmovss  [vWhirl],xmm0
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
        mov     r10d,ACTS
%%begin: mov    esi,bPlan
%%act:  lodsb
        mov     dl,al
        cmp     dl,KIND                 ; a kind of shape: which one of them, the song says
        jae     %%this
        movzx   eax,dl
        movzx   edi,byte [MINE+rax]
        mov     dl,[bKind+rax*2]
        movzx   eax,byte [bKind+rax*2+1]
        imul    eax,edi
        add     dl,ah
        add     dl,KIND
%%this: sub     dl,KIND
        lodsb
        movzx   r8d,al
        lodsb
        shl     eax,8
        mov     al,dl
        shl     eax,16
        or      eax,ecx
        xchg    edi,r10d
        STOREACT
        xchg    edi,r10d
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
%%end:  mov     edi,r10d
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
        ; from the beginning on: the shapes. The song has some of the loud ones and some of the calm ones for its own; the first
        ; of them comes in every second act of its kind, the next one in every fourth..
        xor     ecx,ecx
        add     esi,16                  ; = CUTS
        mov     edi,ACTS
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
        neg     edx                     ; (now 0 is loud, 1 is calm)
        inc     dword [S(vLuck)+rdx*4]
        tzcnt   eax,[S(vLuck)+rdx*4]
        movzx   ecx,byte [MINE2+8+rdx]   ; how far from one to the next
        and     ecx,6                   ; (odd: so all 16 have their turn before one comes back)
        add     cl,[bStep]
        imul    eax,ecx
        add     al,[MINE2+10+rdx]
        and     al,15
        shl     edx,4
        add     al,dl
        mov     ecx,[S(vLuck)+4]
        add     ecx,[S(vLuck)]
        add     cl,[MINE2+12]
        and     ecx,7
        mov     ah,[bPairs+rcx]
        mov     edx,RELATED
        bt      edx,eax
        jnc     %%far
        shr     ah,1                    ; tunnels and columns: two colours close to each other
%%far:
        pop     rdx
        pop     rcx
        add     edx,ecx                 ; where the next one begins
        cmp     ecx,r10d
        je      %%cube
        jrcxz   %%other                 ; (not the first one: a short song would be nothing but cubes)
        cmp     edx,r10d
        jne     %%other
%%cube: movzx   eax,byte [MINE2+13]      ; before the strongest drop and after it
        and     eax,3
        add     eax,CUBE1+256*(0+16*2)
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
        cmp     byte [rsi+2],CUBE1
        jb      %%leaves                ; (another shape: the cube before it is still on its way out)
        cmp     byte [rsi-2],CUBE1
        jae     %%own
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
        push    rdi
        mov     edi,vForms
        mov     eax,[rsi-4]
        call    form
        mov     eax,[rsi]
        call    form
        pop     rdi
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
