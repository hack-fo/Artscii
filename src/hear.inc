; ------------------------------------------------------------------------------------------------ the ears (nasm -DSONG)
; The whole song is heard before it plays. Every 100th of a second becomes a note of 64 bytes:
;   +0   eight whole numbers: how loud each of eight bands was, all notes before this one added up. An octave is 512; 0 is silence
;   +32  the same of all bands together
;   +36  how many hits (kick or snare) there were until now
;   +40  notes since the last stroke of the snare, +44 of the kick, +48 since the last hit
; As the numbers are sums, the loudness of any stretch is one subtraction.

GAP     equ     18                      ; notes from one hit to the next, at least
SLOWEST equ     64424509                ; 90 beats a minute, in beats a note, where 2^32 is one beat
FASTEST equ     SLOWEST*2               ; 180
FINER   equ     23861                   ; 1/30 of a beat a minute

%define S(x)    rbx-SB+x                ; while it listens and plans
; rdi = a note -> ymm0 = how much louder every band is in the r8 bytes of notes from it on than in those before it
turn:   vmovdqa ymm0,[rdi+r8]
        mov     eax,edi
        sub     eax,r8d
        vpaddd  ymm0,ymm0,[rax]
        vpsubd  ymm0,ymm0,[rdi]
        vpsubd  ymm0,ymm0,[rdi]
        ret
; the same, and xmm1 = that of the three lowest bands
bass:   call    turn
.of:    vextracti128 xmm1,ymm0,1
        vcvtdq2ps xmm1,xmm1
        vdpps   xmm1,xmm1,[YF(kOne)],0E1h
        ret

; ymm0 -> xmm0: the sum of its lower four numbers, of its upper four, and both again
halves: vextracti128 xmm1,ymm0,1
        vphaddd xmm0,xmm0,xmm1
        vphaddd xmm0,xmm0,xmm0
        ret

; From the samples (PCM to r15) -> the notes (NOTE to r13), r9d = bars in a note, 2^32 to a bar, vPhase = bar at note 0,
; r8 = bytes of notes in two bars
%macro  HEAR 1                           ; where to go if there is nothing to hear
        mov     ebx,SB                  ; from here on short addresses reach other things
        mov     ebp,HB
        mov     eax,[S(vRate)]
        push    HOP
        pop     rcx
        xor     edx,edx                 ; (a file may state any rate)
        div     ecx
        mov     [S(vHop)],eax
        cmp     eax,80                  ; (there is room for the notes from 8000 samples a second on)
        jb      %1
        mov     esi,PCM
        mov     edi,NOTE
        vzeroall                        ; ymm1: the eight filters, ymm6: all notes together, ymm7 stays 0
        vpmovzxbd ymm3,[H(bEar)]
        vpslld  ymm3,ymm3,23
%%hop:  vxorps  xmm2,xmm2,xmm2
        mov     ecx,[S(vHop)]
%%wave: lodsd
        movsx   edx,ax
        sar     eax,16
        lea     eax,[rax+rdx+1]         ; (never quite silent: tiny numbers are slow)
        vcvtsi2ss xmm0,xmm0,eax
        vbroadcastss ymm0,xmm0
        vsubps  ymm0,ymm0,ymm1
        vfmadd231ps ymm1,ymm0,ymm3
        vperm2f128 ymm0,ymm1,ymm1,81h   ; what one filter lets through and the next does not is a band
        vpalignr ymm0,ymm0,ymm1,4
        vsubps  ymm0,ymm1,ymm0
        vandps  ymm0,ymm0,[YF(kAbs)]
        vaddps  ymm2,ymm2,ymm0
        loop    %%wave
        vmovaps [rdi],ymm2
        vaddps  ymm6,ymm6,ymm2
        add     edi,NS
        cmp     esi,r15d
        jb      %%hop
        mov     r13d,edi                ; r13 = end of the notes

        ; Loudness against the average of each band. The bits of a float are nearly its logarithm.
        lea     eax,[rdi-NOTEAT]
        shr     eax,6
        vcvtsi2ss xmm0,xmm0,eax
        vbroadcastss ymm0,xmm0
        vdivps  ymm6,ymm6,ymm0
        vbroadcastss ymm0,[H(cHush)]
        vaddps  ymm6,ymm6,ymm0
        vmovups [vTone],ymm6
        vxorps  xmm0,xmm0,xmm0          ; the sums (ymm4: the note before, xmm5: all attacks)
        push    1                       ; (not even silence is nothing: we divide by it)
        pop     rdx
        mov     edi,NOTE
        mov     esi,ATTACK
%%loud: vaddps  ymm1,ymm6,[rdi]
        vmovdqa [rdi],ymm0
        mov     [rdi+32],edx
        vpsubd  ymm1,ymm1,ymm6
        vpsrld  ymm1,ymm1,14
        vpaddd  ymm0,ymm0,ymm1
        vpsubd  ymm2,ymm1,ymm4          ; only what gets louder is an attack
        vmovdqa ymm4,ymm1
        vpmaxsd ymm2,ymm2,ymm7
        vphaddd ymm2,ymm2,ymm1
        vphaddd ymm2,ymm2,ymm2
        vextracti128 xmm1,ymm2,1
        vpaddd  xmm1,xmm1,xmm2
        vpextrd eax,xmm1,1
        add     edx,eax
        vcvtdq2ps xmm1,xmm1
        vaddss  xmm5,xmm5,xmm1
        vmovss  [rsi],xmm1
        add     esi,4
        add     edi,NS
        lea     eax,[r13+TAIL*NS]
        cmp     edi,eax
        jb      %%loud
        TESTCALL test_song

        ; The tempo: for each from 90 to 180 a hand goes round, once a beat, and others two, four and eight times as fast.
        ; Where the attacks always meet the hands at the same places, the sums grow.
        fld     dword [S(vTempo)]
        fmul    dword [H(c60hop)]
        fistp   dword [S(vWork)]
        xor     edx,edx
        mov     ecx,[S(vWork)]
        lea     eax,[rcx-SLOWEST/2]     ; from 45 to 360: that is given
        cmp     eax,SLOWEST*7/2
        jbe     %%given
        mov     ecx,SLOWEST
        lea     edx,[rcx+rcx]           ; and up to 180
%%given: mov    r9d,ecx                 ; r9d = the best one
        vpmovzxbd ymm6,[H(bTimes)]
        vpbroadcastq ymm10,[H(cQuart)]     ; every second hand is a quarter of a turn ahead
        vpbroadcastd ymm9,[H(cQuart)+4]
        vxorps  xmm4,xmm4,xmm4
%%tempo: vmovd  xmm2,ecx
        vpbroadcastd ymm2,xmm2
        vpsllvd ymm2,ymm2,ymm6
        vmovdqa ymm1,ymm10
        vxorps  xmm0,xmm0,xmm0
        mov     edi,ATTACK
%%hand: vpabsd  ymm3,ymm1               ; a triangle does instead of a sine
        vpsubd  ymm3,ymm3,ymm9
        vcvtdq2ps ymm3,ymm3
        vbroadcastss ymm8,[rdi]
        vfmadd231ps ymm0,ymm3,ymm8
        vpaddd  ymm1,ymm1,ymm2
        add     edi,4
        cmp     edi,esi
        jb      %%hand
        vdpps   ymm0,ymm0,ymm0,0FFh
        vextractf128 xmm1,ymm0,1
        vaddss  xmm0,xmm0,xmm1
        vucomiss xmm0,xmm4
        jbe     %%worse
        vmovaps xmm4,xmm0
        mov     r9d,ecx
%%worse: add    ecx,FINER
        cmp     ecx,edx
        jb      %%tempo
        push    2                       ; four beats are a bar
        pop     rcx
        vmulss  xmm5,xmm5,xmm5
        vmulss  xmm5,xmm5,[H(cSure)]
        vucomiss xmm4,xmm5
        jae     %%sure
        test    edx,edx
        jz      %%sure
        inc     ecx                     ; no steady beat: half as fast, so everything changes slowly
%%sure: shr     r9d,cl
        xor     eax,eax
        cdq
        mov     dl,2
        div     r9d
        shl     eax,6
        xchg    r8d,eax                 ; r8 = two bars
        TESTCALL test_song

        ; All bars on top of each other: how loud each band is at 128 places, four times what it gained, and how much bass
        ; comes in there, two bars against the two before
        xor     edx,edx
        mov     edi,NOTE
        vxorps  xmm4,xmm4,xmm4
%%fold: call    bass
        vmaxss  xmm1,xmm1,xmm7
        vmulss  xmm1,xmm1,[H(cSmall)]
        vmulss  xmm1,xmm1,xmm1
        vmulss  xmm1,xmm1,xmm1          ; few strong ones count more than many weak ones
        vmovdqa ymm2,[rdi+NS]
        vpsubd  ymm2,ymm2,[rdi]
        vpsubd  ymm3,ymm2,ymm4
        vmovdqa ymm4,ymm2
        vpmaxsd ymm3,ymm3,ymm7
        vpslld  ymm3,ymm3,2
        vpaddd  ymm2,ymm2,ymm3
        vcvtdq2ps ymm2,ymm2
        mov     eax,edx
        shr     eax,25
        push    2
        pop     rcx
%%both: imul    esi,eax,NS
        add     esi,FOLD
        vaddps  ymm0,ymm2,[rsi]
        vmovaps [rsi],ymm0
        vaddss  xmm0,xmm1,[rsi+32]
        vmovss  [rsi+32],xmm0
        inc     eax
        and     al,PLACES-1
        loop    %%both
        add     edx,r9d
        add     edi,NS
        cmp     edi,r13d
        jb      %%fold

        ; The first beat is where what follows sounds most like a bar, and most bass has come in.
        vpmovzxbd ymm6,[H(bNibble)]
        mov     esi,FOLD
        mov     edx,esi                 ; (silence has no best place)
        vxorps  xmm4,xmm4,xmm4
%%place: vxorps xmm0,xmm0,xmm0
        mov     eax,esi
        xor     ecx,ecx
%%step: vpbroadcastd ymm1,[H(bBar)+rcx*4]
        vpsllvd ymm1,ymm1,ymm6
        vpsrad  ymm1,ymm1,28
        vcvtdq2ps ymm1,ymm1
        vfmadd231ps ymm0,ymm1,[rax]
        add     eax,NS*PLACES/16
        btr     eax,FOLDBIT             ; (the end of the bar is its beginning)
        inc     ecx
        cmp     eax,esi
        jne     %%step
        vhaddps ymm0,ymm0,ymm0
        vhaddps ymm0,ymm0,ymm0
        vextractf128 xmm1,ymm0,1
        vaddss  xmm0,xmm0,xmm1
        vmaxss  xmm0,xmm0,xmm7
        vmulss  xmm0,xmm0,[H(cSmall)]
        vmulss  xmm0,xmm0,xmm0
        vmulss  xmm0,xmm0,[rsi+32]
        vucomiss xmm0,xmm4
        jbe     %%weaker
        vmovaps xmm4,xmm0
        mov     edx,esi
%%weaker: add   esi,NS
        bt      esi,FOLDBIT
        jnc     %%place
        shl     edx,32-FOLDBIT
        mov     eax,r9d
        sub     eax,edx                 ; (an attack is heard at the end of its note)
        mov     [S(vPhase)],eax
        mov     [S(vPace)],r9d
        mov     ecx,[S(vFirst)]
        jrcxz   %%found                 ; none given: ours
        fld     dword [S(vFirst)]
        fimul   dword [S(vRate)]
        fidiv   dword [S(vHop)]
        fimul   dword [S(vPace)]
        fchs
        fistp   qword [S(vPhase)]
%%found: mov    cl,GAP-2                ; (a song may begin with a hit; in its very first note it gives light, but does not count)

        ; the strokes: 20 ms against the 20 before, the four high bands for the snare, the four low ones for the kick
        push    r8
        mov     edx,[S(vPhase)]
        mov     r8d,2*NS
        mov     edi,NOTE
        vbroadcastss xmm5,[H(cStroke)]
        vmovaps xmm4,xmm5
        vmovaps xmm3,xmm5               ; (long ago)
        vpbroadcastd xmm10,[H(cEvery)]
        vpcmpeqd xmm6,xmm6,xmm6
        vbroadcastss xmm8,[H(cFollow)]
        vbroadcastss xmm9,[H(cNearly)]
        xor     esi,esi
%%beat: call    turn
        call    halves
        vcvtdq2ps xmm0,xmm0
        vmulps  xmm4,xmm8,xmm4
        vmaxps  xmm4,xmm4,xmm5
        vmulps  xmm1,xmm9,xmm4
        vcmpltps xmm1,xmm1,xmm0
        vmaxps  xmm4,xmm4,xmm0
        lea     eax,[rdx+rdx+20000000h]
        test    eax,eax                 ; the snare is what hits on the second and the fourth beat
        js      %%snare
        vblendps xmm1,xmm1,xmm7,5
%%snare: vpsubd xmm3,xmm3,xmm6
        vpcmpgtd xmm2,xmm3,xmm10
        vpand   xmm1,xmm1,xmm2
        vpandn  xmm3,xmm1,xmm3
        vmovlps [rdi+40],xmm3
        inc     ecx
        vmovmskps eax,xmm1
        test    eax,eax
        jz      %%none
        cmp     ecx,GAP
        jl      %%none
        xor     ecx,ecx
        inc     esi
%%none: mov     [rdi+48],ecx
        mov     [rdi+36],esi
        add     edx,r9d
        add     edi,NS
        cmp     edi,r13d
        jbe     %%beat
        pop     r8
%endmacro
