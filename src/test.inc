; The switches of the test program. None of this is in the intro.
;   --shot <seconds> <file.bmp>  (as often as you like)   --size <W>x<H>   --bench   --wav <file>
; It uses msvcrt.dll, which is part of every Windows.
        DLL     msvcrt,strtok,atof,sscanf,printf,fopen,fwrite,fclose
tSpace  db      " ",0
tWxH    db      "%dx%d",0
tWB     db      "wb",0
tHead   db      "%d x %d dots, %d x %d letters of %d x %d",10,0
tLine   db      "%-8s average %7.3f ms   worst %7.3f ms",10,0
tNames  db      "build",0,0,0,"trace",0,0,0,"glow",0,0,0,0,"press",0,0,0,"all",0,0,0,0,0
tMs     dq      1000.0
tSec    dq      1.3793103448            ; seconds in a bar
tStep   dd      F(0.0333333)

test_args:
        push    rdi
        push    rsi
        sub     rsp,40
        call    [GetCommandLineA]
        mov     rcx,rax
.next:  mov     edx,tSpace
        call    [strtok]
        test    rax,rax
        jz      .done
        mov     rcx,rax
        mov     eax,[rax]
        cmp     eax,'--sh'
        je      .shot
        cmp     eax,'--si'
        je      .size
        cmp     eax,'--be'
        je      .bench
        cmp     eax,'--wa'
        je      .wav
.more:  xor     ecx,ecx
        jmp     .next
.shot:  call    .word
        mov     rcx,rax
        call    [atof]
        mov     esi,[tShots]
        inc     dword [tShots]
        divsd   xmm0,[tSec]
        movsd   [tTime+rsi*8],xmm0
        call    .word
        mov     [tName+rsi*8],rax
        jmp     .more
.size:  call    .word
        mov     rcx,rax
        mov     edx,tWxH
        mov     r8d,tSize
        mov     r9d,tSize+4
        call    [sscanf]
        jmp     .more
.bench: inc     dword [tBench]
        jmp     .more
.wav:   call    .word
        mov     [tWav],rax
        jmp     .more
.done:  add     rsp,40
        pop     rsi
        pop     rdi
        ret
.word:  sub     rsp,40
        xor     ecx,ecx
        mov     edx,tSpace
        call    [strtok]
        add     rsp,40
        ret

test_size:
        mov     eax,[tSize]
        test    eax,eax
        jz      .no
        mov     [V(vRect+8)],eax
        mov     eax,[tSize+4]
        mov     [V(vRect+12)],eax
.no:    ret

test_begin:
        sub     rsp,40
        push    rsi
        push    rdi
        cmp     dword [tShots],0
        je      .bench
        xor     esi,esi
.shot:  movsd   xmm0,[tTime+rsi*8]
        cvtsd2ss xmm0,xmm0
        movss   [V(vBar)],xmm0
        sub     rsp,32
        call    picture
        ; a bmp of 32 bits a dot
        mov     ecx,[tName+rsi*8]
        mov     edx,tWB
        call    [fopen]
        mov     [tFile],rax
        mov     edi,MSG
        mov     word [rdi],'BM'
        mov     dword [rdi+10],54
        mov     dword [rdi+14],40
        mov     eax,[V(vRect+8)]
        mov     [rdi+18],eax
        mov     eax,[V(vRect+12)]
        neg     eax
        mov     [rdi+22],eax
        imul    eax,[V(vRect+8)]
        imul    eax,eax,-4
        add     eax,54
        mov     [rdi+2],eax
        mov     dword [rdi+26],200001h
        mov     ecx,edi
        mov     edx,54
        mov     r8d,1
        mov     r9,[tFile]
        call    [fwrite]
        xor     edi,edi
.row:   mov     ecx,edi
        imul    ecx,[V(vPitch)]
        add     ecx,[V(vBits)]
        mov     edx,[V(vRect+8)]
        shl     edx,2
        mov     r8d,1
        mov     r9,[tFile]
        call    [fwrite]
        inc     edi
        cmp     edi,[V(vRect+12)]
        jb      .row
        mov     rcx,[tFile]
        call    [fclose]
        add     rsp,32
        inc     esi
        cmp     esi,[tShots]
        jb      .shot
        jmp     quit
.bench: cmp     dword [tBench],0
        je      .no
        sub     rsp,64
        mov     ecx,tHead
        mov     edx,[V(vRect+8)]
        mov     r8d,[V(vRect+12)]
        mov     r9d,[V(vCols)]
        mov     eax,[V(vRows)]
        mov     [rsp+32],rax
        mov     eax,[V(vCW)]
        mov     [rsp+40],rax
        mov     eax,[V(vCH)]
        mov     [rsp+48],rax
        call    [printf]
        mov     ecx,tFreq
        call    [QueryPerformanceFrequency]
.pic:   mov     ecx,tQ
        call    [QueryPerformanceCounter]
        call    build
        mov     ecx,tQ+8
        call    [QueryPerformanceCounter]
        mov     eax,[V(vRows)]
        mov     edx,strip
        call    par
        mov     ecx,tQ+16
        call    [QueryPerformanceCounter]
        call    blur
        call    sign
        mov     ecx,tQ+24
        call    [QueryPerformanceCounter]
        mov     eax,[V(vRows)]
        mov     edx,press
        call    par
        mov     ecx,tQ+32
        call    [QueryPerformanceCounter]
        xor     ecx,ecx
.t:     mov     rax,[tQ+8+rcx*8]
        sub     rax,[tQ+rcx*8]
        cmp     ecx,4
        jb      .part
        mov     rax,[tQ+32]
        sub     rax,[tQ]
.part:  cvtsi2sd xmm0,rax
        mulsd   xmm0,[tMs]
        cvtsi2sd xmm1,qword [tFreq]
        divsd   xmm0,xmm1
        movsd   xmm1,[tSum+rcx*8]
        addsd   xmm1,xmm0
        movsd   [tSum+rcx*8],xmm1
        maxsd   xmm0,[tMax+rcx*8]
        movsd   [tMax+rcx*8],xmm0
        inc     ecx
        cmp     ecx,5
        jb      .t
        inc     dword [tN]
        movss   xmm0,[V(vBar)]
        addss   xmm0,[tStep]
        movss   [V(vBar)],xmm0
        cmp     dword [V(vBar)],F(64.0)
        jb      .pic
        xor     esi,esi
.say:   cvtsi2sd xmm1,dword [tN]
        movsd   xmm2,[tSum+rsi*8]
        divsd   xmm2,xmm1
        movsd   xmm3,[tMax+rsi*8]
        movq    r8,xmm2
        movq    r9,xmm3
        mov     ecx,tLine
        lea     edx,[tNames+rsi*8]
        call    [printf]
        inc     esi
        cmp     esi,5
        jb      .say
        jmp     quit
.no:    pop     rdi
        pop     rsi
        add     rsp,40
        ret

test_music:
        cmp     qword [tWav],0
        je      .no
        sub     rsp,40
        mov     rcx,[tWav]
        mov     edx,tWB
        call    [fopen]
        mov     rsi,rax
        mov     ecx,WAV
        mov     edx,CHUNK*CHUNKS*4+44
        mov     r8d,1
        mov     r9,rsi
        call    [fwrite]
        mov     rcx,rsi
        call    [fclose]
        jmp     quit
.no:    ret

test_time:
        ret
