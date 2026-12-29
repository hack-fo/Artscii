; The switches of the test program. None of this is in the intro.
;   --shot <seconds> <file.bmp>  (as often as you like)   --size <W>x<H>   --wav <file>   --window
;   --film <from> <pictures a second> <how many> <file>   raw pictures one after the other, 32 bits a dot
;   --scene <0..7>      with --bench: only this scene, two rounds
;   --mine <0..255>     with your own song: see test_mine
;   --bench [seconds]   how long a picture takes: the whole film in 640 pictures, six times, or as often as begins in that time
; It uses msvcrt.dll, which is part of every Windows.
tSpace  db      " ",0
tWxH    db      "%dx%d",0
tWB     db      "wb",0
tHead   db      "%d x %d dots, %d x %d letters of %d x %d",10,0
tLine   db      "%-8s average %6.2f ms, best picture %6.2f, worst picture %6.2f",10,0
tNames  db      "blocks",0,0,"letters",0,"glow",0,0,0,0,"all",0,0,0,0,0
tMs     dq      1000.0
tSec    dq      1.3793103448            ; seconds in a bar
tStep   dd      F(0.1)

test_args:
        push    rdi
        push    rsi
        sub     rsp,40
        call    [GetCommandLineA]
        mov     rcx,rax
%ifdef SONG
        mov     rsi,rax                 ; strtok cuts it into pieces, and it is still needed in one piece
        mov     edi,tArgs
        mov     rcx,rdi
.copy:  lodsb
        stosb
        test    al,al
        jnz     .copy
%endif
.next:  mov     edx,tSpace
        call    [strtok]
.this:  test    rax,rax
        jz      .done
        mov     rcx,rax
        mov     eax,[rax]
        cmp     eax,'--sh'
        je      .shot
        cmp     eax,'--si'
        je      .size
        cmp     eax,'--be'
        je      .bench
        cmp     eax,'--fi'
        je      .film
        cmp     eax,'--sc'
        je      .scene
        cmp     eax,'--wa'
        je      .wav
%ifdef SONG
        cmp     eax,'--pc'
        je      .pcm
        cmp     eax,'--sa'
        jne     .notsay
        inc     dword [tSay]
.notsay:
        cmp     eax,'--no'
        je      .notes
        cmp     eax,'--mi'
        je      .mine
%endif
        cmp     eax,'--wi'
        jne     .more
        inc     dword [tWindow]
.more:  xor     ecx,ecx
        jmp     .next
.shot:  call    .number
        mov     esi,[tShots]
        inc     dword [tShots]
        movsd   [tTime+rsi*8],xmm0
        call    .word
        mov     [tName+rsi*8],rax
        jmp     .more
.film:  call    .number
        movsd   [tFrom],xmm0
        call    .number
        movsd   [tFps],xmm0             ; (divided by the seconds in a bar, too)
        call    .number
%ifndef SONG
        mulsd   xmm0,[tSec]
%endif
        cvtsd2si eax,xmm0
        mov     [tFilm],eax
        call    .word
        mov     rcx,rax
        mov     edx,tWB
        call    [fopen]
        mov     [tFile],rax
        jmp     .more
.scene: call    .word
        movzx   eax,byte [rax]
        sub     eax,'0'
        mov     [tScene],eax
        inc     dword [tOne]
        jmp     .more
.size:  call    .word
        mov     rcx,rax
        mov     edx,tWxH
        mov     r8d,tSize
        mov     r9d,tSize+4
        call    [sscanf]
        jmp     .more
.bench: inc     dword [tBench]
        mov     dword [tRounds],6
        call    .word                   ; is there a number after it?
        test    rax,rax
        jz      .done
        cmp     byte [rax],'9'
        ja      .this
        cmp     byte [rax],'0'
        jb      .this
        mov     rcx,rax
        call    [atof]
        movsd   [tLimit],xmm0
        mov     dword [tRounds],1000000
        jmp     .more
.wav:   call    .word
        mov     [tWav],rax
        jmp     .more
%ifdef SONG
.notes: call    .word
        mov     [tNotes],rax
        jmp     .more
.mine:  call    .number
        cvtsd2si eax,xmm0
        imul    eax,eax,1010101h
        mov     [tMine],eax
        inc     dword [tMines]
        jmp     .more
.pcm:   call    .word
        mov     rcx,rax
        mov     edx,tWB
        call    [fopen]
        mov     [tPcm],rax
        jmp     .more
%endif
.done:  add     rsp,40
        pop     rsi
        pop     rdi
        ret
.number:                                ; seconds -> bars
        sub     rsp,40
        call    .word
        mov     rcx,rax
        call    [atof]
%ifndef SONG                            ; (how long a bar is, we only know later)
        divsd   xmm0,[tSec]
%endif
        add     rsp,40
        ret
.word:  sub     rsp,40
        xor     ecx,ecx
        mov     edx,tSpace
        call    [strtok]
        add     rsp,40
        ret

; just before the window is made: a normal one with a frame?
test_window:
        cmp     dword [tWindow],0
        je      .no
        mov     r9d,10CF0000h
        mov     dword [rsp+8+48],1312   ; width and height, fifth argument and on (8 for the way back)
        mov     dword [rsp+8+56],776
.no:    ret

; after the window is there: another size?
test_size:
        mov     eax,[tSize]
        test    eax,eax
        jz      .no
        mov     [V(vRect+8)],eax
        mov     eax,[tSize+4]
        mov     [V(vRect+12)],eax
.no:    ret

; before the music: pictures and speed need none
test_begin:
        sub     rsp,40
        mov     ecx,tFreq
        call    [QueryPerformanceFrequency]
        add     rsp,40
        mov     eax,[tShots]
        add     eax,[tBench]
        add     eax,[tFilm]
        jz      .music
        pop     rax                     ; go on somewhere else
        mov     ebp,WP
        jmp     frame
.music: ret

test_music:
        cmp     qword [tWav],0
        je      .no
        sub     rsp,40
        mov     rcx,[tWav]
        mov     edx,tWB
        call    [fopen]
        mov     rsi,rax
%ifdef SONG
        lea     ecx,[rdi-44]
        mov     edx,r15d
        sub     edx,ecx
%else
        mov     ecx,WAV
        mov     edx,PCMSIZE+44
%endif
        mov     r8d,1
        mov     r9,rsi
        call    [fwrite]
        mov     rcx,rsi
        call    [fclose]
        mov     ebp,WP
        jmp     quit
.no:    ret

; the time is not that of the clock but the one we want to look at
test_time:
        sub     rsp,40
        cmp     dword [tFilm],0
        je      .nofilm
        mov     eax,[tN]
        cmp     eax,[tFilm]
        jae     .quit
        cvtsi2sd xmm0,eax
        divsd   xmm0,[tFps]
%ifndef SONG
        divsd   xmm0,[tSec]
        divsd   xmm0,[tSec]
%endif
        addsd   xmm0,[tFrom]
        cvtsd2ss xmm0,xmm0
%ifdef SONG
        mulss   xmm0,[V(vClock)]
        mulss   xmm0,[tTicks]
%endif
        jmp     .set
.nofilm:
        cmp     dword [tShots],0
        je      .bench
        mov     eax,[tN]                ; two pictures each, because the glow comes one picture later
        shr     eax,1
        cmp     eax,[tShots]
        jae     .quit
        cvtsd2ss xmm0,[tTime+rax*8]
%ifdef SONG
        mulss   xmm0,[V(vClock)]
        mulss   xmm0,[tTicks]
%endif
        jmp     .set
.bench: cmp     dword [tBench],0
        je      .no
        mov     eax,[tN]                ; the whole film in 640 pictures, again and again: the smallest time of each counts
        cdq
        div     dword [cPics]
        cmp     dword [tOne],0
        je      .rounds
        cmp     eax,2
        jae     .say
.rounds: cmp    eax,[tRounds]
        jae     .say
        mov     [tPic],edx
        test    edx,edx                 ; a new round: is there time for it?
        jnz     .go
        cmp     dword [tRounds],6
        je      .go
        lea     ecx,[tNow]
        call    [QueryPerformanceCounter]
        mov     rax,[tNow]
        cmp     qword [tBegin],0
        jne     .late
        mov     [tBegin],rax
.late:  sub     rax,[tBegin]
        cvtsi2sd xmm0,rax
        cvtsi2sd xmm1,qword [tFreq]
        divsd   xmm0,xmm1
        cmp     dword [tN],0
        je      .go
        comisd  xmm0,[tLimit]
        jae     .say
.go:    mov     edx,[tPic]
        cvtsi2ss xmm0,edx
%ifdef SONG
        mulss   xmm0,[V(vTotal)]        ; (the whole song)
        divss   xmm0,[tPics]
%else
        mulss   xmm0,[tStep]
%endif
        cmp     dword [tOne],0
        je      .set
        mulss   xmm0,[tEighth]
        cvtsi2ss xmm1,dword [tScene]
        mulss   xmm1,[tEight]
        addss   xmm0,xmm1
%ifdef SONG
.set:   movss   [V(vSong)],xmm0
%else
.set:   movss   [V(vBar)],xmm0
%endif
        call    clock
.no:    add     rsp,40
        ret
.say:   mov     edx,[V(vRect+8)]
        mov     r8d,[V(vRect+12)]
        mov     r9d,[V(vCols)]
        mov     eax,[V(vRows)]
        sub     rsp,64
        mov     [rsp+32],rax
        mov     eax,[V(vCW)]
        mov     [rsp+40],rax
        mov     eax,[V(vCH)]
        mov     [rsp+48],rax
        mov     ecx,tHead
        call    [printf]
        xor     esi,esi
.line:  mov     eax,esi
        imul    eax,eax,8*PICS
        add     eax,tBest
        xorps   xmm0,xmm0               ; sum, best, worst of this part over all pictures
        movsd   xmm1,[rax]
        movsd   xmm2,xmm1
        mov     ecx,PICS
.sum:   addsd   xmm0,[rax]
        minsd   xmm1,[rax]
        maxsd   xmm2,[rax]
        add     eax,8
        loop    .sum
        cvtsi2sd xmm3,[cPics]
        divsd   xmm0,xmm3
        movq    r8,xmm0
        movq    r9,xmm1
        movsd   [rsp+32],xmm2
        mov     ecx,tLine
        lea     edx,[tNames+rsi*8]
        call    [printf]
        inc     esi
        cmp     esi,4
        jb      .line
.quit:  jmp     quit
PICS    equ     640
cPics   dd      PICS
tPics   dd      F(640.0)
tEight  dd      F(8.0)
tEighth dd      F(0.125)

clock:  sub     rsp,40
        mov     eax,[tPart]
        lea     ecx,[tQ+rax*8]
        call    [QueryPerformanceCounter]
        inc     dword [tPart]
        add     rsp,40
        ret

; called after the blocks, after the letters, after the glow
test_tick:
        push    rax
        call    clock
        pop     rax
        cmp     dword [tPart],4
        jb      .no
        mov     dword [tPart],0
        xor     ecx,ecx
.t:     mov     rax,[tQ+8+rcx*8]
        sub     rax,[tQ+rcx*8]
        cmp     ecx,3
        jb      .part
        mov     rax,[tQ+24]
        sub     rax,[tQ]
.part:  cvtsi2sd xmm0,rax
        mulsd   xmm0,[tMs]
        cvtsi2sd xmm1,qword [tFreq]
        divsd   xmm0,xmm1
        mov     eax,ecx
        imul    eax,eax,PICS
        add     eax,[tPic]
        cmp     dword [tN],PICS
        jb      .first
        minsd   xmm0,[tBest+rax*8]
.first: movsd   [tBest+rax*8],xmm0
        inc     ecx
        cmp     ecx,4
        jb      .t
        inc     dword [tN]
        cmp     dword [tFilm],0
        jne     test_film
        cmp     dword [tShots],0
        je      .no
        test    byte [tN],1
        jz      test_save
.no:    ret

; the picture, dots only, behind the last one
test_film:
        push    rsi
        push    rdi
        sub     rsp,40
        xor     edi,edi
.row:   mov     ecx,edi
        imul    ecx,[V(vPitch)]
        add     ecx,[V(vPic)]
        mov     edx,[V(vRect+8)]
        shl     edx,2
        mov     r8d,1
        mov     r9,[tFile]
        call    [fwrite]
        inc     edi
        cmp     edi,[V(vRect+12)]
        jb      .row
        add     rsp,40
        pop     rdi
        pop     rsi
        ret

; the picture as a bmp of 32 bits a dot
test_save:
        push    rsi
        push    rdi
        sub     rsp,40
        mov     esi,[tN]
        shr     esi,1
        mov     ecx,[tName-8+rsi*8]
        mov     edx,tWB
        call    [fopen]
        mov     [tFile],rax
        mov     edi,tBmp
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
        add     ecx,[V(vPic)]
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
        add     rsp,40
        pop     rdi
        pop     rsi
        ret

%ifdef SONG
tTicks  dd      F(1.0e7)
tSaid   db      "%d Hz, FLAC with %d bits, %d samples; read %.0f ms, notes %.0f ms, tempo %.0f ms, beat and plan %.0f ms",10,0
tSaid0  db      "%d Hz%.0s, %d samples; read %.0f ms, notes %.0f ms, tempo %.0f ms, beat and plan %.0f ms",10,0
tSaid2  db      "%.3f beats a minute, first bar line at %.4f s, %d hits, the cube is whole at %.2f s",10,0
tSaid4  db      "%d ",0
tSaid3  db      "%8.2f s  bar %4d  shape %d  colours %d",10,0

; --mine <0..255>: all numbers of the shapes that belong to the song are this one: 0 and 255 are the ends of what a shape can be
test_mine:
        cmp     dword [tMines],0
        je      .no
        push    rcx
        push    rdi
        mov     eax,[tMine]
        mov     edi,MINE
        mov     ecx,4
        rep     stosd
        pop     rdi
        pop     rcx
.no:    ret

; inside the decoder: eight samples left and right as they came out, in all their bits. Everything stays as it is but ymm4, 5
test_lr:
        vpunpckldq ymm4,ymm0,ymm1
        vpunpckhdq ymm5,ymm0,ymm1
        vmovdqu [tFrame+rcx*8],xmm4
        vmovdqu [tFrame+rcx*8+16],xmm5
        vextracti128 [tFrame+rcx*8+32],ymm4,1
        vextracti128 [tFrame+rcx*8+48],ymm5,1
        ret

; ebx samples are there: into the file with them (--pcm)
test_frame:
        cmp     qword [tPcm],0
        je      .no
        push    rbp
        mov     ebp,esp
        and     rsp,-16
        sub     rsp,48
        vmovdqa [rsp+32],xmm3
        mov     ecx,tFrame
        mov     edx,8
        mov     r8d,ebx
        mov     r9,[tPcm]
        call    [fwrite]
        vmovdqa xmm3,[rsp+32]
        mov     esp,ebp
        pop     rbp
.no:    ret

; the clock before and after each step; after the last one what was found out (--say)
test_song:
        push    r8
        push    r9
        push    r10
        push    r11
        sub     rsp,40
        mov     eax,[tStep2]
        inc     dword [tStep2]
        lea     ecx,[tSteps+rax*8]
        call    [QueryPerformanceCounter]
        cmp     dword [tStep2],5
        jne     .on
        cmp     dword [tSay],0
        je      .end
        sub     rsp,128
        mov     ecx,tFreq
        call    [QueryPerformanceFrequency]
        xor     ecx,ecx
.ms:    mov     rax,[tSteps+rcx*8+8]
        sub     rax,[tSteps+rcx*8]
        cvtsi2sd xmm0,rax
        mulsd   xmm0,[tMs]
        cvtsi2sd xmm1,qword [tFreq]
        divsd   xmm0,xmm1
        movsd   [rsp+32+rcx*8],xmm0
        inc     ecx
        cmp     ecx,4
        jb      .ms
        mov     ecx,tSaid
        mov     edx,[V(vRate)]
        mov     r8d,[V(vBits)]          ; FLAC only, one less; 0: another kind of file
        test    r8d,r8d
        mov     eax,tSaid0
        cmovz   ecx,eax
        cmp     r8d,1
        sbb     r8d,-1
        mov     r9d,r15d
        sub     r9d,PCM
        shr     r9d,2
        call    [printf]
        fild    dword [V(vPace)]        ; bars in a note -> beats a minute
        fmul    dword [cTurn]
        fmul    dword [.k240]
        fimul   dword [V(vRate)]
        fidiv   dword [V(vHop)]
        fstp    qword [rsp+80]
        movsd   xmm1,[rsp+80]
        movq    rdx,xmm1
        xor     ecx,ecx
        cmp     ecx,[V(vPhase)]
        setl    cl
        call    .when
        movsd   xmm2,[rsp+80]
        movq    r8,xmm2
        mov     r9d,[r13+36]
        mov     ecx,[ACTS+4]            ; the last cube: from which hit on it is whole
        mov     eax,ACTS
.last:  cmp     byte [rax+2],CUBE1
        cmovae  ecx,[rax+4]
        add     eax,16
        cmp     dword [rax+16],0
        jne     .last
        mov     r10d,NOTE
.whole: cmp     [r10+36],ecx
        jae     .thus
        add     r10d,NS
        jmp     .whole
.thus:  sub     r10d,NOTE
        shr     r10d,6
        cvtsi2sd xmm0,r10d
        mulsd   xmm0,[.hundred]
        movsd   [rsp+32],xmm0
        mov     ecx,tSaid2
        call    [printf]
        push    rsi
        push    rdi
        sub     rsp,96
        xor     esi,esi                 ; what belongs to this song (MINE)
.mine:  mov     ecx,tSaid4
        movzx   edx,byte [MINE+rsi]
        call    [printf]
        inc     esi
        cmp     esi,32
        jb      .mine
        mov     ecx,tHead+38            ; (an end of a line)
        call    [printf]
        mov     esi,ACTS
.act:   movzx   ecx,word [rsi]
        mov     edi,ecx
        call    .when
        movsd   xmm1,[rsp+80]
        movq    rdx,xmm1
        mov     r8d,edi
        movzx   r9d,byte [rsi+2]
        movzx   eax,byte [rsi+3]
        mov     [rsp+32],eax
        mov     ecx,tSaid3
        call    [printf]
        add     esi,16
        cmp     dword [rsi+16],0        ; (after the last one stands how many bars there are)
        jne     .act
        add     rsp,96
        pop     rdi
        pop     rsi
        add     rsp,128
        jmp     .end
.when:  mov     [tNow],ecx              ; bar ecx -> its second, to [rsp+80] of the caller
        fild    dword [tNow]
        fdiv    dword [cTurn]
        fisub   dword [V(vPhase)]
        fidiv   dword [V(vPace)]
        fimul   dword [V(vHop)]
        fidiv   dword [V(vRate)]
        fstp    qword [rsp+88]
        ret
.end:   mov     rcx,[tNotes]            ; all notes into a file, see hear.inc
        test    rcx,rcx
        jz      .nonotes
        mov     edx,tWB
        call    [fopen]
        push    rax
        push    rax
        sub     rsp,32
        mov     ecx,NOTE
        mov     edx,NS
        mov     r8d,r13d
        sub     r8d,ecx
        shr     r8d,6
        mov     r9,rax
        call    [fwrite]
        add     rsp,32
        pop     rcx
        pop     rax
        call    [fclose]
.nonotes: mov   rcx,[tPcm]
        test    rcx,rcx
        jz      .on
        call    [fclose]
        and     rsp,-16
        mov     ebp,WP
        jmp     quit
.on:    add     rsp,40
        pop     r11
        pop     r10
        pop     r9
        pop     r8
        ret
.k240   dd      F(240.0)
.hundred dq     0.01
%endif
