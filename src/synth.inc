; ------------------------------------------------------------------------------------------------ the music
; Every sample is computed from its number alone, so all threads can work on different parts of the song at once.
; Eight voices, one formula: a sine, bent by a second sine and by noise, that gets softer:
;       bump(short * t) * loud * sin(phase + bend * sin(3.01 * phase) + noise)
; The phase of a drum is not t but its root: it falls, that is what makes a drum.

; 65536 samples, left and right in turn; eax: which 65536.
synth:  push    rbx
        sub     esp,40
        mov     ebx,bRoot
        shl     eax,16
        xchg    edi,eax
        lea     r10d,[rdi+1]            ; noise
.next:  mov     [rsp],edi
        fild    dword [rsp]
        fmul    dword [C(cStep)]
        fld     st0
        fisttp  dword [rsp]
        mov     r8d,[rsp]               ; number of the sixteenth
        mov     r9d,r8d
        shr     r9d,7                   ; part of the film
        fldz                            ; the mix; below it the time
        mov     esi,VOICES
.voice: vpmovzxbd ymm0,[rsi+5]
        vcvtdq2ps ymm0,ymm0
        vmovups [rsp],ymm0
        fld     st1
        call    since
        fld     st0
        fmul    dword [rsp]
        fmul    dword [C(c16th)]
        call    bump
        fld     st0                     ; kick and snare push the others aside
        fmul    dword [rsp+20]
        fmul    dword [C(c16th)]
        fld1
        fsubrp
        fmulp   st3,st0
        fmul    dword [rsp+16]
        fmul    dword [C(c16th)]
        fxch                            ; time, loudness, mix
        cmp     byte [rsi+10],0
        je      .tone
        fsqrt
.tone:  fmul    dword [rsp+4]
        fmul    dword [cTone]
        mov     eax,r8d                 ; the note: root of these two bars x melody (xlatb: al = [rbx + al])
        shr     eax,5
        and     al,3
        xlatb
        xchg    ecx,eax
        lea     eax,[r8*5]
        shr     eax,1
        and     al,[rsi+11]
        add     al,bMelody-bRoot
        xlatb
        mul     cl
        mov     [rsp],eax
        fimul   word [rsp]
        fld     st0
        fmul    dword [cBend]
        test    dil,1                   ; a little different on the right
        jz      .left
        fadd    dword [C(kHalf)]
.left:  fsin
        fmul    dword [rsp+8]
        faddp
        imul    r10d,r10d,93
        mov     [rsp],r10d
        fild    dword [rsp]
        fmul    dword [C(cNoise)]
        fmul    dword [rsp+12]
        faddp
        fsin
        fmulp
        faddp
        add     esi,12
        cmp     esi,VOICEEND
        jb      .voice
        fxch
        fmul    dword [C(c16th)]
        call    fade
        fmulp
        fstp    dword [DRY+rdi*4]
        inc     edi
        test    di,di
        jnz     .next
        add     esp,40
        pop     rbx
        mov     ebp,WP
        jmp     poll                    ; (Esc ends it, even now)

; The echo: three sixteenths later, on the other side, without the bass, over and over. Then 16 bit numbers for Windows.
; (sin: too loud is not cut off but folded back softly)
%macro ECHO 0
        mov     esi,wavHead
        mov     edi,WAV
        push    11
        pop     rcx
        rep     movsd
        mov     ecx,PCMSIZE/2
        mov     esi,DRY
.out:   fld     dword [rsi-4*DELAY]
        fsub    dword [rsi-4*DELAY-4*40]
        fmul    dword [c04]
        fadd    dword [rsi]
        fst     dword [rsi]
        fsin
        fmul    dword [cLoud]
        fistp   word [rdi]
        scasw
        lodsd
        loop    .out
%endmacro
