; ------------------------------------------------------------------------------------------------ the music
; Every sample is computed from its number alone, so all threads can work on different parts of the song at once.

; 65536 samples, chunk number eax. Stack of the floating point unit: t, time in sixteenths, is always at the bottom.
synth:  shl     eax,16
        xchg    edi,eax
        lea     esi,[rdi+1]             ; noise
        sub     rsp,40
.next:  mov     [rsp],edi
        fild    dword [rsp]
        fmul    dword [C(cStep)]
        fld     st0
        fisttp  dword [rsp]
        mov     r10d,[rsp]              ; number of the sixteenth
        mov     r9d,r10d
        shr     r9d,7                   ; part of the film
        mov     [rsp+8],esi
        imul    esi,esi,16807
        mov     [rsp],esi

        ; kick: a sine that falls: sin(k sqrt(t))
        mov     edx,KICK
        mov     al,KICKPARTS
        fld     st0
        call    since
        fld     st0
        fmul    dword [C(c04)]
        call    bump
        fxch
        fsqrt
        fmul    dword [C(cKick)]
        fsin
        fmul    st0,st1                 ; kick, its envelope, t

        ; snare: a higher falling sine and noise
        fld     st2
        mov     edx,SNARE
        mov     al,SNAREPARTS
        call    since
        fld     st0
        fmul    dword [C(c07)]
        call    bump
        fxch
        fsqrt
        fmul    dword [C(cSnare)]
        fsin
        fild    dword [rsp]
        fmul    dword [C(cNoise)]
        faddp
        fmulp
        faddp                           ; mix, envelope of the kick, t

        ; hats: only the fast part of the noise
        fild    dword [rsp]
        fild    dword [rsp+8]
        fsubp
        fmul    dword [C(cNoise)]
        fld     st3
        mov     edx,HATS
        mov     al,HATPARTS
        call    since
        fadd    st0,st0
        call    bump
        fmulp
        fmul    dword [C(c012)]
        faddp

        ; bass: two sines that are not quite in tune bend each other
        fld     st2
        mov     edx,BASS
        mov     al,BASSPARTS
        call    since
        mov     eax,r10d
        shr     eax,5
        and     eax,3
        movzx   eax,byte [bRoot+rax]
        mov     [rsp+16],eax
        fild    dword [rsp+16]
        fmulp
        fmul    dword [C(cTone)]
        fld     st0
        fmul    dword [C(cBend)]
        fsin
        fld     st4
        fmul    dword [C(c04)]          ; and how much they do goes up and down
        fsin
        fadd    dword [C(c18)]
        fmulp
        faddp
        fsin
        fld1
        fsub    st0,st3                 ; it makes room for the kick
        fmulp
        fmul    dword [C(c07)]
        ; only in its parts: long after the last note there is none
        bt      dword [C(cBassParts)],r9d
        jc      .bass
        fmul    dword [C(c012)]
.bass:  faddp
        fsin                            ; too loud is folded back softly
        fstp    dword [DRY+rdi*8]
        fstp    st0

        ; bells for the echo
        fld     st0
        mov     edx,BELLS
        mov     al,255
        call    since
        lea     eax,[r10*5]
        shr     eax,1
        and     eax,7
        movzx   eax,byte [bBell+rax]
        mov     [rsp+16],eax
        fild    dword [rsp+16]
        fmul    st0,st1
        fmul    dword [C(cTone)]
        fmul    dword [C(c8)]
        fsin
        fxch
        fmul    dword [C(c07)]
        call    bump
        fmulp
        fmul    dword [C(c016)]
        fstp    dword [DRY+rdi*8+4]
        fstp    st0

        inc     edi
        test    di,di
        jnz     .next
        add     rsp,40
        ret

music:  sub     rsp,40
        push    CHUNKS
        pop     rax
        mov     edx,synth
        call    par
        mov     esi,wavHead
        mov     edi,WAV
        push    11
        pop     rcx
        rep     movsd
        mov     ecx,CHUNK*CHUNKS
        mov     esi,DRY
.out:   movss   xmm1,[rsi+4]            ; the echo, over and over, softer and softer
        movss   xmm2,[rsi+4-8*ECHO1]
        mulss   xmm2,[C(cHalf)]
        addss   xmm1,xmm2
        movss   [rsi+4],xmm1
        movss   xmm0,[rsi]
        addss   xmm1,xmm0
        addss   xmm0,[rsi+4-8*ECHO2]    ; a little later on the right
        unpcklps xmm1,xmm0
        mulps   xmm1,[YF(kLoud)]
        cvtps2dq xmm1,xmm1
        packssdw xmm1,xmm1
        movd    eax,xmm1
        stosd
        add     esi,8
        loop    .out
        add     rsp,40
        ret
