; ------------------------------------------------------------------------------------------------ your own song (nasm -DSONG)
; In place of the synth: a music file is read, unpacked (RFC 9639, up to 24 bits a sample), listened to, and played.
; Checksums are not looked at: a broken file is heard up to the break.


sSong   db      "song.flac",0
sHelp   db      "artscii-song FLAC/MP3/WAV [START [BPM [BEAT]]]",0
        align   4
; The simple guesses (order 1 to 4), written the way FLAC writes weights: 4 bits (how many bits each has, less one),
; 5 bits (shift), then the weights: 1 / 2 -1 / 3 -3 1 / 4 -6 4 -1. So one reader does for both.
bRows   db      30h,08h,0, 30h,17h,80h, 30h,1Eh,88h, 30h,25h,27h,80h

; ---- reading bits. esi: the address, in bits: the file ends below 512 MB. A broken file can be read past its end, but never
; far (see rice), and there is memory of ours behind it
; rax = the bits from here on, the first one on top; at least 57 are good
look:   mov     eax,esi
        shr     eax,3
        movbe   rax,[rax]
        mov     edx,esi
        and     edx,7
        shlx    rax,rax,rdx
        ret

; eax = the next bits; how many (0 to 32) stands in ecx, or, as a byte, behind the call
%macro  GET 1
        call    getn
        db      %1
%endmacro
getn:   pop     rdx
        movzx   ecx,byte [rdx]
        inc     edx
        push    rdx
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
        cmp     esi,[vEnd]              ; (a broken file: nothing but zeros from here on)
        ja      .ret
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
.ret:   ret

; ---- the whole file: rsi = the four letters fLaC, r15 = where the sound goes. r15 = its end
flac:   movbe   eax,[rsi+18]            ; 20 bits rate, 3 channels, 5 bits a sample (less one), ..
        mov     edx,eax
        shr     edx,12
        mov     [V(vRate)],edx
        shr     eax,4
        and     eax,31
        cmp     al,24                   ; more than that: not for us
        jae     rice.ret
        mov     [V(vBits)],eax
        xor     al,31
        vmovd   xmm3,eax                ; to the top of 32 bits
        add     esi,4
.meta:  movbe   eax,[rsi]               ; 1 bit: this is the last one; 7 bits: what it is; 24: how long
        mov     edx,eax
        and     edx,0FFFFFFh
        lea     esi,[rsi+rdx+4]
        test    eax,eax                 ; (0: a broken file, we are behind its end)
        jg      .meta
        shl     esi,3

        ; a frame: some thousand samples of every channel
.frame: GET     32
        mov     ebp,eax
        shr     eax,17
        cmp     eax,7FFCh               ; every frame starts like this
        jne     rice.ret
        GET     8                       ; its number, written like a letter in UTF-8: nobody needs it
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
        mov     r11d,[vBits]            ; r11d = bits a sample (vBits is one less); a difference of two channels needs one more
        mov     eax,1<<(8+16) | 1<<9 | 1<<(10+16)
        bt      eax,ebp
        adc     r11d,1
        mov     edi,ebp
        and     edi,-16
        shl     edi,15
        add     edi,SAMPLES
        GET     8
        xor     r8d,r8d
        shr     eax,1
        xchg    r14d,eax                ; r14d = kind: 0 always the same, 1 written out, 8.. simple guess, 32.. own weights
        jnc     .full
        xor     ecx,ecx                 ; the lowest bits are all 0 and left out: a 0 for each but one, then a 1
        call    rice                    ; (r8d = zeros less one)
        inc     r8d
        inc     r8d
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
        add     esi,(bRows-3-CODESTART+CODE+BASE)*8
.own:   GET     4
        inc     eax
        xchg    r12d,eax                ; bits of a weight
        GET     5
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
.coded: GET     2
        lea     ebp,[rax+4]             ; ebp = bits of that number
        GET     4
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
        GET     5                       ; all ones: not packed, and so many bits each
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
.over:  ret
FLACEND:
%include "mp3.inc"
MP3END:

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

        mov     edi,vStart              ; three numbers, 0 if they are not there
%%blank: lodsb
        cmp     al,' '
        je      %%blank
        dec     esi
        xor     eax,eax                 ; edx = all digits, ecx = by what to divide them
        cdq
        push    1
        pop     rcx
        mov     r8d,ecx
%%digit: lodsb
        cmp     al,'.'
        je      %%point
        cmp     al,','
        jne     %%sign
%%point: mov    r8b,10
        jmp     %%digit
%%sign: sub     al,'0'
        cmp     al,9
        ja      %%end
        lea     rdx,[rdx+rdx*4]
        lea     rdx,[rax+rdx*2]
        imul    rcx,r8
        jmp     %%digit
%%end:  cmp     al,100h-'0'
        jne     %%more
        dec     esi
%%more: mov     [rdi],rdx
        fild    qword [rdi]
        mov     [rdi],rcx
        fild    qword [rdi]
        fdivp
        fstp    dword [rdi]
        scasd
        cmp     dil,(vStart-vars+12) & 255
        jne     %%blank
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
%%all:  shl     edi,3
        mov     [V(vEnd)],edi
%endmacro

; ---- unpack, listen, plan the show, play
%macro  SONG_PLAY 0
        TESTCALL test_song
        call    decode
        cmp     r15d,PCM
        ja      %%good
%%bad:  mov     edx,sHelp               ; (this call does not return)
        xor     ecx,ecx
        call    [FatalAppExitA]
%%good: TESTCALL test_song
        HEAR    %%bad                            ; hear.inc
        LEAD                            ; lead.inc
        mov     ebp,WP

        ; a wave file, right before the first sample we want
        fild    dword [S(vRate)]
        fidiv   dword [S(vHop)]         ; notes in a second
        fld     dword [S(vStart)]
        fmul    st0,st1
        fst     dword [S(vStart)]       ; where we begin, in notes
        fimul   dword [S(vHop)]
        fistp   dword [S(vWork)]
        fmul    dword [cSmall]
        fstp    dword [S(vClock)]
        mov     edi,[S(vWork)]
        lea     rdi,[PCM+rdi*4]
        mov     rax,r15
        sub     rax,rdi
        jbe     %%bad                   ; (START is behind the end)
        mov     [S(vWork)],eax
        fild    dword [S(vWork)]
        fmul    dword [cQuarter]
        fidiv   dword [S(vHop)]
        fstp    dword [S(vTotal)]
        sub     edi,44
        push    11
        pop     rcx
        mov     esi,wavHead
        rep     movsd
        mov     [rdi-4],eax
        add     eax,36
        mov     [rdi-40],eax
        mov     eax,[S(vRate)]
        mov     [rdi-20],eax
        shl     eax,2
        mov     [rdi-16],eax
        mov     ebx,RB
        TESTCALL test_song
        TESTCALL test_begin
        TESTCALL test_music
%endmacro
