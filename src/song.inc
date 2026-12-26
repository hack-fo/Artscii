; ------------------------------------------------------------------------------------------------ your own song (nasm -DSONG)
; In place of the synth: a FLAC file is read, unpacked (RFC 9639, up to 24 bits a sample), listened to, and played.
; Checksums are not looked at: a broken file is heard up to the break.

SLOWEST equ     64424509                ; 90 beats a minute, in beats a note, where 2^32 is one beat
FASTEST equ     SLOWEST*2               ; 180
FINER   equ     23861                   ; 1/30 of a beat a minute

sSong   db      "song.flac",0
sHelp   db      "No FLAC: artscii-song FILE [START [BPM [BEAT]]]",0
        align   4
c8L     dd      8*BARS                  ; bars of the whole show
cBars   dd      BARS
c1e7    dd      F(1.0e-7)
c60hop  dd      F(715827.88)            ; 2^32 / 60 / HOP
cBeats  dd      F(5.8207661e-11)        ; 2^-34: four beats are a bar
cBack   dd      512*BARS                ; far enough back
cLow    dd      F(0.02)                 ; only the bass gets through
cHush   dd      F(10000.0)              ; what is softer than this counts as silence
cTilt   dd      F(0.7853982)
cQuart  dd      0,40000000h             ; a quarter of a turn
bTimes  db      0,0,1,1,2,2,3,3         ; the beat, its half, quarter, eighth: each twice
; The simple guesses (order 1 to 4), written the way FLAC writes weights: 4 bits (how many bits each has, less one),
; 5 bits (shift), then the weights: 1 / 2 -1 / 3 -3 1 / 4 -6 4 -1. So one reader does for both.
bRows   db      30h,08h,0, 30h,17h,80h, 30h,1Eh,88h, 30h,25h,27h,80h

; ---- reading bits. esi: the place, in bits from the start of this program on. As it wraps at 512 MB, and there is that much
; memory of ours from there on, no file, however broken, can make it read where nothing is.
; rax = the bits from here on, the first one on top; at least 57 are good
look:   mov     eax,esi
        shr     eax,3
        movbe   rax,[rax+BASE]
        mov     edx,esi
        and     edx,7
        shlx    rax,rax,rdx
        ret

; eax = the next ecx bits, 0 to 32
get:    call    look
        add     esi,ecx
        shr     rax,1
        not     ecx
        shr     rax,cl
        ret

; the same, but the first bit is the sign
gets:   call    get
        inc     ecx                     ; = -bits
        shl     eax,cl
        sar     eax,cl
        ret

; eax = the next difference: the high part as a row of zeros and a 1, then ecx low bits; the lowest of all is the sign
rice:   xor     r8d,r8d
.more:  call    look
        mov     rdx,rax
        bts     rdx,63-24               ; 24 zeros at a time, so that the low bits are good, too
        lzcnt   rdx,rdx
        add     esi,edx
        add     r8d,edx
        cmp     dl,24
        je      .more
        lea     esi,[rsi+rcx+1]
        dec     r8d                     ; the 1 is on top of the low bits
        shl     r8d,cl
        not     ecx
        shlx    rax,rax,rdx
        shr     rax,cl
        add     eax,r8d
        shr     eax,1
        sbb     edx,edx
        xor     eax,edx
        ret

; ---- the whole file: rsi = the four letters fLaC, r15 = where the sound goes. r15 = its end
flac:   push    rbx
        push    rbp
        movbe   eax,[rsi+18]            ; 20 bits rate, 3 channels, 5 bits a sample (less one), ..
        mov     edx,eax
        shr     edx,12
        mov     [V(vRate)],edx
        shr     eax,4
        and     eax,31
        inc     eax
        cmp     al,24                   ; more than that: not for us
        ja      .over
        mov     [V(vBits)],eax
        neg     eax
        add     eax,32
        vmovd   xmm3,eax                ; to the top of 32 bits
        add     esi,4
.meta:  movbe   eax,[rsi]               ; 1 bit: this is the last one; 7 bits: what it is; 24: how long
        mov     edx,eax
        and     edx,0FFFFFFh
        lea     esi,[rsi+rdx+4]
        test    eax,eax                 ; (0: a broken file, we are behind its end)
        jg      .meta
        lea     esi,[rsi*8-BASE*8]

        ; a frame: some thousand samples of every channel
.frame: push    32
        pop     rcx
        call    get
        mov     ebp,eax
        shr     eax,17
        cmp     eax,7FFCh               ; every frame starts like this
        jne     .over
        push    8                       ; its number, written like a letter in UTF-8: nobody needs it
        pop     rcx
        call    get
.utf:   add     al,al
        jnc     .size
        jns     .size
        add     esi,8
        jmp     .utf
.size:  mov     ecx,ebp                 ; ebx = how many samples
        shr     ecx,12
        and     ecx,15
        xor     ebx,ebx
        bts     ebx,ecx
        cmp     cl,8                    ; 256, 512, 1024..
        jae     .rate
        cmp     cl,6
        jae     .read
        mov     al,144                  ; 576, 1152..
        cmp     cl,1
        jne     .times
        mov     al,96                   ; 192
.times: mul     bl
        xchg    ebx,eax
        jmp     .rate
.read:  sub     ecx,5                   ; or written out in 8 or 16 bits
        shl     ecx,3
        call    get
        lea     ebx,[rax+1]
.rate:  mov     eax,ebp                 ; an odd rate stands here again
        shr     eax,8
        and     al,15
        sub     al,12
        jb      .crc
        je      .one
        add     esi,8
.one:   add     esi,8
.crc:   add     esi,8
        shr     ebp,4
        and     ebp,15                  ; how the channels belong together
        lea     ecx,[rbp+1]
        cmp     ecx,9
        jb      .channel
        push    2
        pop     rcx

.channel:
        push    rcx
        push    rbp                     ; + 16 x number of the channel
        mov     r11d,[vBits]            ; r11d = bits a sample; a difference of two channels needs one more
        mov     eax,1<<(8+16) | 1<<9 | 1<<(10+16)
        bt      eax,ebp
        adc     r11d,0
        mov     edi,ebp
        and     edi,-16
        shl     edi,15
        add     edi,SAMPLES
        push    8
        pop     rcx
        call    get
        xor     r8d,r8d
        shr     eax,1
        xchg    r14d,eax                ; r14d = kind: 0 always the same, 1 written out, 8.. simple guess, 32.. own weights
        jnc     .full
.low:   inc     r8d                     ; the lowest bits are all 0 and left out: a 0 for each but one, then a 1
        push    1
        pop     rcx
        call    get
        dec     eax
        jnz     .low
.full:  mov     [rdi],r8
        sub     r11d,r8d
        jns     .some
        xor     r11d,r11d               ; (only in a broken file: reading must never go backward)
.some:
        add     edi,HEAD
        mov     r13d,edi                ; r13 = end of the part we are in
        mov     eax,r14d                ; r9 = order: how many samples a guess looks at
        lea     r9d,[rax-31]
        cmp     al,32
        jae     .start
        lea     r9d,[rax-8]
        cmp     al,8
        jae     .start
        xor     al,1                    ; always the same = the one before, and no difference
        xchg    r9d,eax
.start: mov     r8d,r9d                 ; the first ones are written out
.first: dec     r8d
        js      .weights
        mov     ecx,r11d
        call    gets
        stosd
        jmp     .first

.weights:
        neg     r9
        push    rsi
        cmp     r14b,32
        jae     .own
        imul    esi,r9d,-24
        add     esi,(bRows-3-CODESTART+CODE)*8
.own:   push    4
        pop     rcx
        call    get
        inc     eax
        xchg    r12d,eax                ; bits of a weight
        push    5
        pop     rcx
        call    get
        xchg    r10d,eax                ; r10 = shift
        push    -1
        pop     r8
.weight: mov    ecx,r12d
        call    gets
        cdqe
        mov     [WEIGHTS+r8*8],rax      ; the last one is for the sample before, so they stand in the order of the samples
        dec     r8
        cmp     r8,r9
        jge     .weight
        pop     rax
        cmp     r14b,32
        jae     .parts
        xchg    esi,eax                 ; back into the file

        ; what the guesses missed: in 1, 2, 4.. parts, each with its own number of low bits
.parts: cmp     r14b,2
        jae     .coded
        imul    r11d,r14d               ; kind 0: differences of 0 bits; kind 1: no guess, and "differences" of all bits
        mov     r14d,ebx
        push    1
        jmp     .raw
.coded: push    2
        pop     rcx
        call    get
        lea     ebp,[rax+4]             ; ebp = bits of that number
        push    4
        pop     rcx
        call    get
        xchg    ecx,eax
        shrx    r14d,ebx,ecx            ; r14d = samples in a part
        push    1
        shl     dword [rsp],cl
.part:  mov     ecx,ebp
        call    get
        mov     r12d,rice
        mov     r11d,eax
        inc     eax
        bt      eax,ebp
        jnc     .go
        push    5                       ; all ones: not packed, and so many bits each
        pop     rcx
        call    get
        xchg    r11d,eax
.raw:   mov     r12d,gets
.go:    lea     r13d,[r13+r14*4]
.sample: cmp    edi,r13d
        jae     .next
        mov     ecx,r11d
        call    r12
        xchg    r8d,eax
        xor     edx,edx                 ; the guess: the samples before, each times its weight
        mov     rcx,r9
        jrcxz   .sum
.tap:   movsxd  rax,[rdi+rcx*4]
        imul    rax,[WEIGHTS+rcx*8]
        add     rdx,rax
        inc     rcx
        jnz     .tap
.sum:   mov     ecx,r10d
        sar     rdx,cl
        lea     eax,[rdx+r8]
        stosd
        jmp     .sample
.next:  dec     dword [rsp]
        jnz     .part
        pop     rax
        pop     rbp
        add     ebp,16
        pop     rcx
        dec     ecx
        jnz     .channel

        ; left and right again, eight samples at a time, and the upper 16 bits of each into the wave
        add     esi,23                  ; full bytes, and a checksum
        and     esi,-8
        cmp     esi,[vEnd]              ; half a frame would be noise
        ja      .over
        xchg    eax,ebp
        and     al,15
        mov     edx,SAMPLES
.out:   vmovdqu ymm0,[rdx+HEAD+rcx*4]
        vpslld  ymm0,ymm0,[rdx]
        vmovdqu ymm1,[rdx+HEAD+STRIDE+rcx*4]
        vpslld  ymm1,ymm1,[rdx+STRIDE]
        cmp     al,9
        je      .right
        ja      .middle
        test    al,7
        jnz     .both
        vpsubd  ymm1,ymm0,ymm1          ; left and difference; also a single channel, whose difference is 0
        jmp     .both
.middle: vpsrad ymm2,ymm1,1             ; middle and difference
        vpsubd  ymm2,ymm0,ymm2
        vmovdqa ymm0,ymm1
        vmovdqa ymm1,ymm2
.right: vpaddd  ymm0,ymm0,ymm1          ; difference and right
.both:  TESTCALL test_lr
        vpslld  ymm0,ymm0,xmm3
        vpslld  ymm1,ymm1,xmm3
        vpsrld  ymm0,ymm0,16
        vpblendw ymm0,ymm0,ymm1,0AAh
        vmovdqu [r15+rcx*4],ymm0
        add     ecx,8
        cmp     ecx,ebx
        jb      .out
        TESTCALL test_frame
        lea     r15,[r15+rbx*4]
        cmp     r15d,PCM+PCMMAX
        jb      .frame
.over:  pop     rbp
        pop     rbx
        ret
FLACEND:

nosong: mov     edx,sHelp
        xor     ecx,ecx
        call    [FatalAppExitA]

; ---- the start: which file, which numbers
%macro  SONG_OPEN 0
        call    [W(GetCommandLineA)]
        xchg    esi,eax
        push    2                       ; our own name, then that of the song, with or without ""
        pop     rdx
%%name: lodsb
        cmp     al,' '
        je      %%name
        lea     edi,[rsi-1]
        mov     ah,' '
        cmp     al,'"'
        jne     %%in
        mov     ah,al
        inc     edi
        lodsb
%%in:   cmp     al,ah
        je      %%cut
        test    al,al
        jz      %%cut
        lodsb
        jmp     %%in
%%cut:  mov     byte [rsi-1],0
        cmp     al,1                    ; at the very end: stay there
        sbb     esi,0
        dec     edx
        jnz     %%name
        cmp     [rdi],dl
        jne     %%file
        mov     edi,sSong
%%file: push    rdi

        lea     edi,[V(vStart)]         ; three numbers, 0 if they are not there
        push    3
        pop     rbp
%%blank: lodsb
        cmp     al,' '
        je      %%blank
        dec     esi
        xor     edx,edx                 ; edx = all digits, ecx = by what to divide them
        push    1
        pop     rcx
        mov     r8d,ecx
        xor     eax,eax
%%digit: lodsb
        cmp     al,'.'
        jne     %%sign
        mov     r8b,10
        jmp     %%digit
%%sign: sub     al,'0'
        cmp     al,9
        ja      %%end
        lea     edx,[rdx+rdx*4]
        lea     edx,[rax+rdx*2]
        imul    ecx,r8d
        jmp     %%digit
%%end:  cmp     al,100h-'0'
        jne     %%more
        dec     esi
%%more: cvtsi2ss xmm0,edx
        cvtsi2ss xmm1,ecx
        divss   xmm0,xmm1
        movd    eax,xmm0
        stosd
        dec     ebp
        jnz     %%blank

        mov     ebp,WP
        pop     rcx
        xor     edx,edx
        call    [W(_lopen)]
        xchg    esi,eax
        mov     edi,FILE
%%read: mov     ecx,esi                 ; in pieces, because Windows takes hold of all the memory it is offered
        mov     edx,edi
        mov     r8d,1<<20
        call    [W(_lread)]
        add     edi,eax
        cmp     edi,FILE+FILEMAX
        jae     %%all
        cmp     eax,1<<20
        je      %%read
%%all:  lea     eax,[rdi*8-BASE*8]
        mov     [V(vEnd)],eax
        mov     esi,FILE-1
        mov     ecx,1<<24               ; some put a label with a picture before it
%%find: inc     esi
        cmp     dword [rsi],'fLaC'
        loopne  %%find
        jne     nosong
        mov     [V(vFile)],esi
%endmacro

; ---- unpack, listen, find the beat, play
%macro  SONG_PLAY 0
        TESTCALL test_song
        mov     esi,[V(vFile)]
        mov     r15d,PCM
        call    flac
        cmp     r15d,PCM
        je      nosong
        TESTCALL test_song

        ; 100 notes a second, 16 bytes each: how much louder it became; all bass before; the bass, falling slowly
        mov     eax,[V(vRate)]
        push    HOP
        pop     rcx
        cdq
        div     ecx
        mov     [V(vHop)],eax
        test    eax,eax
        jz      nosong
        mov     esi,PCM
        mov     edi,NOTE
        mov     r8d,7FFFFFFFh
        xor     r9d,r9d
        vxorps  xmm1,xmm1,xmm1          ; the bass itself
        vxorps  xmm4,xmm4,xmm4          ; how strong it was a moment ago,
        vmovss  xmm5,[cHush]            ; and at most
%%hop:  vxorps  xmm2,xmm2,xmm2          ; sums of everything and of the bass
        mov     ecx,[V(vHop)]
%%wave: lodsd
        movsx   edx,ax
        sar     eax,16
        add     eax,edx
        vcvtsi2ss xmm0,xmm0,eax
        vsubss  xmm3,xmm0,xmm1
        vfmadd231ss xmm1,xmm3,[cLow]
        vunpcklps xmm3,xmm0,xmm1
        vandps  xmm3,xmm3,[YF(kAbs)]
        vaddps  xmm2,xmm2,xmm3
        loop    %%wave
        vaddss  xmm0,xmm2,[cHush]
        vmovd   eax,xmm0                ; the bits of a float are nearly its logarithm
        mov     ecx,eax
        sub     eax,r8d
        mov     r8d,ecx
        cdq
        not     edx
        and     eax,edx                 ; only what gets louder is an attack
        sar     eax,16
        stosd
        mov     eax,r9d
        stosd
        vmovshdup xmm2,xmm2
        vcvttss2si eax,xmm2
        shr     eax,12
        add     r9d,eax
        vmulss  xmm4,xmm4,[c09]
        vmaxss  xmm4,xmm4,xmm2
        vmaxss  xmm5,xmm5,xmm4
        vmovss  [rdi],xmm4
        add     edi,8
        cmp     esi,r15d
        jb      %%hop
        mov     r13d,edi                ; r13d = end of the notes
        vmovss  [V(vMost)],xmm5
        TESTCALL test_song

        ; The tempo: for each from 90 to 180 a hand goes round, once a beat, and others two, four and eight times as fast.
        ; Where the attacks always meet the hands at the same places, the sums grow.
        fld     dword [V(vTempo)]
        fmul    dword [c60hop]
        fistp   dword [V(vTmp)]
        xor     r10d,r10d
        mov     r8d,[V(vTmp)]
        test    r8d,r8d
        jnz     %%given
        mov     r8d,SLOWEST
        mov     r10d,FASTEST
%%given: mov    r9d,r8d                 ; r9d = the best one
        vpmovzxbd ymm6,[bTimes]
        vpbroadcastq ymm7,[cQuart]      ; every second hand is a quarter of a turn ahead
        vpbroadcastd ymm5,[cQuart+4]
        vxorps  xmm4,xmm4,xmm4
%%tempo: vmovd  xmm2,r8d
        vpbroadcastd ymm2,xmm2
        vpsllvd ymm2,ymm2,ymm6
        vmovdqa ymm1,ymm7
        vxorps  ymm0,ymm0,ymm0
        mov     edi,NOTE
%%hand: vpabsd  ymm3,ymm1               ; a triangle does instead of a sine
        vpsubd  ymm3,ymm3,ymm5
        vcvtdq2ps ymm3,ymm3
        vpbroadcastd ymm8,[rdi]
        vcvtdq2ps ymm8,ymm8
        vfmadd231ps ymm0,ymm3,ymm8
        vpaddd  ymm1,ymm1,ymm2
        add     edi,16
        cmp     edi,r13d
        jb      %%hand
        vdpps   ymm0,ymm0,ymm0,0FFh
        vextractf128 xmm1,ymm0,1
        vaddss  xmm0,xmm0,xmm1
        vucomiss xmm0,xmm4
        jbe     %%worse
        vmovaps xmm4,xmm0
        mov     r9d,r8d
%%worse: add    r8d,FINER
        cmp     r8d,r10d
        jb      %%tempo
        vzeroupper
        TESTCALL test_song

        ; Where in a half beat the attacks fall: 32 places.
        lea     r8d,[r9+r9]
        xor     edx,edx
        mov     edi,NOTE
%%fold: mov     eax,edx
        shr     eax,27
        mov     ecx,[rdi]
        add     [PLACES+rax*4],ecx
        inc     eax
        and     al,31
        add     [PLACES+rax*4],ecx
        add     edx,r8d
        add     edi,16
        cmp     edi,r13d
        jb      %%fold
        push    31
        pop     rcx
        cdq
%%peak: cmp     [PLACES+rcx*4],edx
        jb      %%lower
        mov     edx,[PLACES+rcx*4]
        mov     esi,ecx
%%lower: dec    ecx
        jns     %%peak
        dec     esi
        shl     esi,27
        ; Of all these half beats: the one where the bass comes in most strongly, three seconds against the three before.
        ; That is a first beat, and the shapes change so many bars before and after it.
        xor     edx,edx
        xor     r11d,r11d
        mov     edi,NOTE
        mov     r10d,edi
%%step: mov     eax,edx
        sub     eax,esi
        shr     eax,28
        jnz     %%less
        mov     eax,[rdi+4+16*WIDE]
        sub     eax,[rdi+4]
        sub     eax,[rdi+4]
        add     eax,[rdi+4-16*WIDE]
        cmp     eax,r11d
        jle     %%less
        mov     r11d,eax
        mov     r10d,edi
%%less: add     edx,r8d
        add     edi,16
        cmp     edi,r13d
        jb      %%step

        ; from notes to bars
        sub     r10d,NOTE-8             ; the middle of that note
        mov     [V(vTmp)],r9d
        fild    dword [V(vTmp)]
        fmul    dword [cBeats]
        fst     dword [V(vPace)]        ; bars in a note
        mov     [V(vTmp)],r10d
        fild    dword [V(vTmp)]
        fmul    dword [c16th]           ; first beat, in notes
        fild    dword [V(vRate)]
        fidiv   dword [V(vHop)]         ; notes in a second
        fld     dword [V(vFirst)]
        fldz
        fcomip  st0,st1
        je      %%found                 ; none given: ours
        fmul    st0,st1
        fst     st2
%%found: fstp   st0
        fld     dword [V(vStart)]
        fmul    st0,st1
        fst     dword [V(vStart)]       ; where we begin, in notes
        fsubrp  st2,st0                 ; st0 = notes in a second, st1 = from the first beat to our start, st2 = bars in a note
        fmul    st0,st2
        fmul    dword [c1e7]
        fstp    dword [V(vClock)]       ; bars in 100 nanoseconds
        fmul    st0,st1                 ; The show begins with its first shape, and the shapes change whole shapes before and
        fiadd   dword [cBack]           ; after the beat we found. Less than half a bar to such a change: then it is now.
        fadd    dword [kHalf]
        fild    dword [cBars]
        fxch
        fprem
        fsub    dword [kHalf]
        fstp    dword [V(vBias)]
        fstp    st0
        ; a wave file, right before the first sample we want
        fld     dword [V(vStart)]
        fimul   dword [V(vHop)]
        fistp   dword [V(vTmp)]
        mov     r14d,[V(vTmp)]
        lea     r14d,[PCM+r14*4]
        mov     eax,r15d
        sub     eax,r14d
        jbe     quit
        mov     [V(vTmp)],eax
        fimul   dword [V(vTmp)]
        fmul    dword [cQuarter]
        fidiv   dword [V(vHop)]
        fstp    dword [V(vTotal)]       ; bars to play
        lea     edi,[r14-44]
        push    11
        pop     rcx
        mov     esi,wavHead
        rep     movsd
        mov     [rdi-4],eax
        add     eax,36
        mov     [rdi-40],eax
        mov     eax,[V(vRate)]
        mov     [rdi-20],eax
        shl     eax,2
        mov     [rdi-16],eax
        TESTCALL test_song
        TESTCALL test_begin
        TESTCALL test_music
%endmacro

; ---- where we are: vSong bars since the start -> vBar, the bar of the show, which begins again and again; vLoud: the bass
%macro  SONG_TIME 0
        fild    dword [c8L]
        fld     dword [V(vSong)]
        fadd    dword [V(vBias)]
        fprem
        fstp    dword [V(vBar)]
        fstp    st0
        fld     dword [V(vSong)]
        fdiv    dword [V(vPace)]
        fadd    dword [V(vStart)]
        fistp   dword [V(vTmp)]
        mov     eax,[V(vTmp)]
        shl     eax,4
        fld     dword [NOTE+8+rax]
        fdiv    dword [V(vMost)]
        fstp    dword [V(vLoud)]
        mov     eax,[V(vSong)]
        cmp     eax,[V(vTotal)]
        jge     quit
%endmacro
