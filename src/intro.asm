; artscii, the small one: a demo in assembler. By hack.fo.
; 125 blocks that whirl, become a cube, a rope, a tower, a hall of columns, a tunnel, spikes. The processor draws them, as letters.
;
;   nasm -f bin -o artscii.exe intro.asm              the intro
;   nasm -f bin -DTEST -o artscii-test.exe intro.asm  the same code with test switches around it (see test.inc)
;   nasm -f bin -DSONG -o artscii-song.exe intro.asm  the same show to your own song: FLAC, MP3 or WAV (see song.inc)
;
; Windows 10/11, 64 bit, a processor with AVX2 and FMA. README.md explains every trick used here.

bits 64
default rel
cpu noevex                              ; no AVX-512: most processors do not have it

%define BASE    400000h                 ; fixed address below 2 GB: every pointer fits into 32 bits, which makes shorter code
%define CODE    1000h
%ifdef SONG
%define BSS     7000h
%elifdef TEST
%define BSS     5000h
%else
%define BSS     3000h
%endif
%ifdef TEST
%macro  TESTCALL 1
        call    %1
%endmacro
%else
%macro  TESTCALL 1
%endmacro
%endif

%define F(x)    __float32__(x)

N       equ 125                         ; blocks (5 x 5 x 5)
BOX     equ 256                         ; bytes of one record
MAXC    equ 65536                       ; room for so many letters

; Short addresses: rbx always points into the variables; rbp into the functions of Windows, or into numbers.
%define V(x)    rbx-RB+x
%define W(x)    rbp-WP+x
%define C(x)    rbp-RP+x
%define Y(k)    rbp-YP+YK+(k-kList)*8   ; while the picture is computed rbp points to numbers that exist eight times
%define YF(k)   YK+(k-kList)*8          ; the same, from anywhere

RATE    equ 44100
%ifdef SONG
%include "songvars.inc"
%endif
CHUNK   equ 65536                       ; samples computed in one go
CHUNKS  equ 119
NOTES   equ 2048
PCMSIZE equ CHUNK*CHUNKS*2
DELAY   equ 2*3*3802+1                  ; the echo comes three sixteenths later, on the other side

%include "pe.inc"                       ; the file header, and in it all numbers

; ------------------------------------------------------------------------------------------------ memory that starts as zeros
section .bss nobits vstart=BASE+BSS
sectalign off
vars:                                   ; rbx points to the middle, so that short addresses reach all of it
vAtlas: resq 1                          ; the bitmap: first all letters, one below the other,
vNow:   resq 1                          ; the clock
vT0:    resq 1                          ; and what it said when the music began
vDC:    resq 1                          ; the screen, and
vMem:   resq 1                          ; the dc the picture is in
vRect:  resd 4
vNext:  resd 1                          ; work: what is still to be given out, what is not finished yet, and who does it
vDone:  resd 1
vFunc:  resq 1
vCW:    resd 1                          ; size of a letter
vCH:    resd 1
vCols:  resd 1                          ; how many letters
vRows:  resd 1
vPitch: resd 1                          ; bytes from one line of dots to the next,
vLetter: resd 1                         ; from one line of letters to the next,
vGlowRow: resd 1                        ; and that in GLOW
vPic:   resd 1                          ; then the picture
vSign:  resd 1                          ; where the small line begins
vBar:   resd 1                          ; time in bars
vRing:  resd 1                          ; how far the ring on the floor has run
vGain:  resd 1                          ; the picture's fade in and out
%ifdef SONG
vAct:   resd 8                          ; what the song does right now, see lead.inc
vPrev   equ     vAct+8
vHue    equ     vAct+12                 ; (and that of vPart at +16)
vRim    equ     vAct                    ; how much light the black rims leave: more while a tunnel forms or breaks up
vPart   equ     vAct+24
vCube:  resd 1
vPush:  resd 1
vInner: resd 1                          ; the cube: the outermost blocks are one farther than this
%else
vPart:  resd 1                          ; the scene, and how old it is: in bars,
%endif
vAge:   resd 1
%ifdef SONG
vShow:  resd 1                          ; and in eighths of its length
%else
vShow   equ     vAge
%endif
vTurn:  resd 1                          ; hits until now; the last one moves in from 0 to 1
vKick:  resd 1
vWave:  resd 1                          ; how far the wave of the last kick has run
vSnare: resd 1
vNear:  resd 1                          ; from here on it gets dark
vI:     resd 1                          ; which block
vH:     resd 1                          ; how far along the rope
vHere:  resd 1
vOff:   resd 1                          ; how far the rope has run under it
vOld:   resd 1                          ; age of the shape
vSwirl: resd 1
vForm:  resd 7                          ; the first numbers of the shape
vTmp:   resd 1
vBmi:                                   ; BITMAPINFOHEADER, only needed at the start; later the same place takes
vMsg:   resb 48                         ; the messages of Windows
RB      equ vars+128

        alignb 64
YK:     resb 32*KN                      ; every number eight times
vX0:    resd 8                          ; the rays of the leftmost eight samples
        alignb 64
bufA:   resb 192                        ; a block: three axes, place, (size, tilt), (distance, pitch, spin, sway), six colours
bufB:   resb 192
bufW:   resb 192
        alignb 64
COV:    resb 16*128                     ; how much of its 4 x 4 fields every letter inks
        alignb 512
BOXES:  resb BOX*(2*N+1)                ; blocks, each with its mirror image, and the room
ROOM    equ BOXES+BOX*2*N
        resb 65536
GLOW:   resb 16*MAXC                    ; the light round every letter
        resb 65536
LIGHT:  resb 16*MAXC                    ; and of the letter itself
        resb 65536
%ifdef SONG
        SONGMEM
%else
WAV:    resb 44
PCM:    resb PCMSIZE
        resb 4*CHUNK                    ; silence before the first sample
DRY:    resd CHUNK*CHUNKS
%endif
%ifdef TITLE
WORDS:  resb 16*MAXC
vTitle: resd 1
vBehind: resd 1
%endif
%ifdef TEST
%include "testvars.inc"
%endif
ENDMEM:

; ------------------------------------------------------------------------------------------------ code
section code
%include "tables.inc"
%include "title.inc"                    ; large words, if you want some

; Hands `eax` pieces of work to everybody: edx is called with the number of a piece in eax.
par:    pop     r12
        mov     [V(vFunc)],edx
        mov     [V(vDone)],eax
        mov     [V(vNext)],eax          ; from here on it can be taken
        mov     ebp,WP
        push    15
        pop     rsi
.ask:   xor     r8d,r8d
        xor     edx,edx
        mov     ecx,worker
        call    [W(QueueUserWorkItem)]
        dec     esi
        jnz     .ask
        call    worker                  ; this thread helps
.wait:  pause
        cmp     [V(vDone)],esi
        jne     .wait
        jmp     r12

; What a thread of the system's pool does. Windows wants its registers back: fxsave keeps the 16 xmm in four bytes of code.
worker: push    rbx
        push    rsi
        push    rdi
        enter   520+NOTES,0             ; and some room for the notes of the one who works
        fxsave  [rsp]
.next:  mov     ebx,RB
        mov     ebp,RP
        or      eax,-1
        lock xadd [V(vNext)],eax
        dec     eax
        js      .out
        call    [V(vFunc)]
        lock dec dword [V(vDone)]
        jmp     .next
.out:   vzeroupper
        fxrstor [rsp]
        add     esp,520+NOTES
        pop     rbp
        pop     rdi
        pop     rsi
        pop     rbx
        ret

%ifdef SONG
%include "hear.inc"                     ; what is in your music,
%include "lead.inc"                     ; and what the show makes of it
%endif
%include "shape.inc"                    ; where the blocks are
%include "trace.inc"                    ; what each sample sees, which letter that is, and its dots
%ifdef SONG
%include "song.inc"                     ; your music
%else
%include "synth.inc"                    ; the music
%endif

; ------------------------------------------------------------------------------------------------ and here it starts
; This code never returns, so nobody has to clean up its stack.
start:  mov     ebp,WP
        mov     ebx,RB
        push    rax
        call    [W(SetProcessDPIAware)]
%ifdef SONG
        mov     ecx,80000002h           ; the screen stays on
        call    [W(SetThreadExecutionState)]
%endif
        TESTCALL test_args
%ifdef SONG
        SONG_OPEN
%endif
        xor     edi,edi
        push    12
        pop     rcx
.zero:  push    rdi                     ; eight arguments that are zero, and the 32 bytes every call wants
        loop    .zero
        mov     r9d,91000000h           ; popup, visible, as large as the screen
        xor     r8d,r8d
        mov     edx,sStatic
        TESTCALL test_window
        call    [W(CreateWindowExA)]
        xchg    esi,eax
        lea     edx,[V(vRect)]
        mov     ecx,esi
        call    [W(GetClientRect)]
        TESTCALL test_size

        ; how large a letter is: 90 of them on the short side, a multiple of four dots wide
        mov     ecx,[V(vRect+8)]
        mov     eax,[V(vRect+12)]
        add     eax,ecx
        imul    eax,eax,67
        shr     eax,14
        and     al,0FCh
        mov     [V(vCW)],eax
        lea     edi,[rax+rax]
        imul    eax,eax,27
        shr     eax,4
        mov     [V(vCH)],eax
        lea     eax,[rcx+rdi-1]         ; columns: always an even number
        cdq
        div     edi
        add     eax,eax
        mov     [V(vCols)],eax
        imul    ecx,eax,16
        mov     [V(vGlowRow)],ecx
        imul    eax,[V(vCW)]
        mov     [V(vBmi+4)],eax         ; dots in a line
        shl     eax,2
        mov     [V(vPitch)],eax
        imul    eax,[V(vCH)]
        mov     [V(vLetter)],eax
        mov     eax,[V(vRect+12)]
        cdq
        div     dword [V(vCH)]
%ifdef SIGN
        imul    ecx,eax
        add     ecx,GLOW-16*SIGNLEN
        mov     [V(vSign)],ecx
%endif
        inc     eax
        mov     [V(vRows)],eax
        add     eax,96                  ; above the picture there is room for 96 letters: the bitmap is its own font
        imul    eax,[V(vCH)]
        neg     eax
        mov     [V(vBmi+8)],eax
        mov     dword [V(vBmi+12)],200001h
        mov     byte [V(vBmi)],40

        ; the picture is a bitmap whose dots we can write ourselves
        xor     ecx,ecx
        push    rcx
        push    rcx
        sub     esp,32                  ; (all memory of this program, its stacks, too, is below 2 GB)
        lea     r9d,[V(vAtlas)]
        xor     r8d,r8d
        lea     edx,[V(vBmi)]
        call    [W(CreateDIBSection)]
        xchg    edi,eax
        xor     ecx,ecx
        call    [W(CreateCompatibleDC)]
        mov     [V(vMem)],eax
        mov     edx,edi
        xchg    ecx,eax
        call    [W(SelectObject)]
        ; the letters: any fixed font of the system, bold
        xor     eax,eax
        push    sFont
        push    31h                     ; fixed pitch, modern
        push    4                       ; smooth edges
        push    rax
        push    rax
        push    rax
        push    rax
        push    rax
        push    rax
        push    700
        sub     esp,32
        xor     r9d,r9d
        xor     r8d,r8d
        mov     edx,[V(vCW)]
        mov     ecx,[V(vCH)]
        call    [W(CreateFontA)]
        xchg    edx,eax
        mov     ecx,[V(vMem)]
        call    [W(SelectObject)]
        xor     r12d,r12d
        push    32
        pop     rdi
.type:  push    rdi
        mov     r9d,esp
        push    1
        sub     esp,32
        mov     r8d,r12d
        xor     edx,edx
        mov     ecx,[V(vMem)]
        call    [W(TextOutA)]
        add     r12d,[V(vCH)]
        inc     dil
        jns     .type
        xor     ecx,ecx                 ; these two calls also make Windows finish all drawing
        call    [W(ShowCursor)]
        xchg    ecx,esi
        call    [W(GetDC)]
        mov     [V(vDC)],eax
        TITLE_START

        ; how much ink is in each of the 4 x 4 fields of every letter
        imul    eax,[V(vLetter)],96
        mov     edi,[V(vAtlas)]
        add     eax,edi
        mov     [V(vPic)],eax
        xor     esi,esi                 ; line of dots x 4
.line:  mov     eax,esi
        cdq
        div     dword [V(vCH)]
        lea     ebp,[COV+rax*4]
        imul    ecx,[V(vCW)],4          ; dot x 4, from the right
.dot:   sub     ecx,4
        not     dword [rdi+rcx]         ; Windows draws black letters on white
        movzx   eax,byte [rdi+rcx]
        shl     eax,4
        cdq
        div     dword [V(vCH)]
        cdq
        div     dword [V(vCW)]
        push    rax
        mov     eax,ecx
        cdq
        div     dword [V(vCW)]
        pop     rdx
        add     [rax+rbp],dl
        or      dword [rdi+rcx],48484848h ; the paper is not black but a dark tone of the ink
        test    ecx,ecx
        jnz     .dot
        add     edi,[V(vPitch)]
        add     esi,4
        cmp     edi,[V(vPic)]
        jb      .line

        ; numbers eight times, the rays of the first eight samples
        mov     esi,kList
        mov     edi,YK
        push    KN
        pop     rdx
.wide:  lodsd
        mov     cl,8                    ; (the rest of ecx is 0)
        rep     stosd
        dec     edx
        jnz     .wide
        push    8                       ; (vX0 is next; and rsi stands at the second number of kHalf)
        pop     rcx
        fild    dword [V(vCols)]
        fmul    dword [rsi+cLeft-kHalf-4]
.ray:   fadd    dword [rsi+cStepX-kHalf-4]
        fst     dword [rdi]
        scasd
        loop    .ray
        fstp    st0

        ; the music, all of it, then off it goes
%ifdef SONG
        SONG_PLAY
        push    7                       ; from memory, on its own, from now on; no beep if there is no sound
        pop     r8
        xor     edx,edx
        lea     ecx,[rdi-44]
%else
        TESTCALL test_begin
        push    CHUNKS
        pop     rax
        mov     edx,synth
        call    par
        ECHO
        TESTCALL test_music
        push    7                       ; from memory, on its own, from now on; no beep if there is no sound
        pop     r8
        xor     edx,edx
        mov     ecx,WAV
%endif
        call    [W(PlaySoundA)]
        lea     ecx,[V(vT0)]
        call    [W(GetSystemTimePreciseAsFileTime)]

frame:  lea     ecx,[V(vNow)]
        call    [W(GetSystemTimePreciseAsFileTime)]
        fild    qword [V(vNow)]
        fild    qword [V(vT0)]
        fsubp
%ifdef SONG
        fmul    dword [V(vClock)]
        fstp    dword [V(vSong)]
        TESTCALL test_time
        mov     eax,[V(vSong)]
        cmp     eax,[V(vTotal)]
        jge     quit
%else
        fmul    dword [cBar]
        fstp    dword [V(vBar)]
        TESTCALL test_time
        cmp     word [V(vBar)+2],4280h  ; the upper half of 64.0
        jae     quit
%endif
        mov     ebp,RP
        call    build
        TESTCALL test_tick
        mov     eax,[V(vRows)]
        mov     edx,strip
        call    par
        TESTCALL test_tick
        call    blur
        TESTCALL test_tick
        push    rax
        push    0CC0020h                ; copy the dots as they are
        imul    eax,[V(vCH)],96
        push    rax
        push    0
        push    qword [V(vMem)]
        push    qword [V(vRect+12)]
        sub     esp,32
        mov     r9d,[V(vRect+8)]
        xor     r8d,r8d
        xor     edx,edx
        mov     ecx,[V(vDC)]
        call    [W(BitBlt)]
        add     esp,80
        call    poll
        call    [W(DwmFlush)]           ; sleeps until the screen has shown the last picture
        jmp     frame

; Is there a message for us? Any thread may ask, only the one that made the window gets an answer.
poll:   push    1                       ; take the message away
        sub     esp,32
        xor     r9d,r9d
        xor     r8d,r8d
        xor     edx,edx
        lea     ecx,[V(vMsg)]
        call    [W(PeekMessageA)]
        mov     al,[V(vMsg)+16]         ; the key, if it was one
        cmp     al,27                   ; Esc
        je      quit
        cmp     al,73h                  ; F4, with or without Alt
        je      quit
        cmp     word [V(vMsg)+16],0F060h ; Close in the task bar
        je      quit
        cmp     byte [V(vMsg)+8],10h    ; a request to close
        jne     none
quit:   xor     ecx,ecx
        call    [W(ExitProcess)]
none:   add     esp,40
        ret

%ifdef TEST
%include "test.inc"
%endif
%include "imports.inc"
CODEEND:
%ifdef TEST
        times   (BSS-CODE)-($-$$) db 0
%else
        times   (-($-$$)) & 511 db 0
%endif
ENDCODE:
absolute 0
        resb    BSS-CODE-(ENDCODE-CODESTART)    ; an error here: the code reaches the variables, BSS must be larger
%ifdef SONG
        resb    1E000000h-(FILE-vars+BASE+BSS+FILEMAX)  ; an error here: the file does not end far enough below 512 MB, see look
%endif
