; artscii, the small one: a demo in one source file of assembler. By hack.fo.
; 125 blocks that are a cloud, a cube, a knot, a tunnel, a flower. Everything is drawn by the processor, as letters.
;
;   nasm -f bin -o artscii4k.exe intro.asm              the intro
;   nasm -f bin -DTEST -o artscii4k-test.exe intro.asm  the same code with test switches around it (see test.inc)
;
; Windows 10/11, 64 bit, a processor with AVX2 and FMA. README.md explains every trick used here.

bits 64
default rel

%define BASE    400000h                 ; fixed address below 2 GB: every pointer fits into 32 bits, which makes shorter code
%define CODE    1000h
%ifdef TEST
%define BSS     4000h
%else
%define BSS     2000h
%endif

N       equ 125                         ; blocks (5 x 5 x 5)
BOX     equ 128                         ; bytes of one record
MAXC    equ 65536                       ; room for so many letters

%include "pe.inc"                       ; the file header

; ------------------------------------------------------------------------------------------------ memory that starts as zeros
absolute BASE+BSS
        alignb 64
vars:   resb 128                        ; rbx points to the middle, so that short addresses reach all of it
vX0:    resd 8                          ; -128 .. is vars, here the rays of the leftmost eight samples
vNow:   resq 1                          ; the clock
vT0:    resq 1                          ; and what it said when the music began
vBar:   resd 1                          ; time in bars
vI:     resd 1                          ; which block
vK8:    resd 1                          ; first bar of this part
vMix:   resd 4                          ; how much of the last shape is left
vSwirl: resd 1
vGlow:  resd 4                          ; own light of this block
vRect:  resd 4
vTmp:   resd 2
vEnd:
RB      equ vars+128

vCW     equ vars                        ; size of a letter
vCH     equ vars+4
vCols   equ vars+8                      ; how many letters
vRows   equ vars+12
vPitch  equ vars+16                     ; bytes from one line of dots to the next
vBits   equ vars+24                     ; the picture
vNext   equ vars+32                     ; work: what is still to be given out, what is not finished yet, and who does it
vDone   equ vars+36
vFunc   equ vars+40
vCells  equ vars+48                     ; columns x rows
vRing   equ vars+52                     ; how far the ring on the floor has run
vGain   equ vars+56                     ; the picture's fade in and out
vMem    equ vars+64                     ; the dc the picture is in
vBmi    equ vars+72                     ; 40 bytes of BITMAPINFOHEADER

        alignb 64
YK:     resb 32*24                      ; every constant eight times
bufA:   resb 96                         ; a block: three axes, place, (length twist flow distance), (size, tilt)
bufB:   resb 96
bufW:   resb 96
FORM:   resd 256                        ; the shapes as floats
COV:    resb 16*256                     ; how much of its 4 x 4 fields every letter inks
MSG:    resb 64
        alignb 64
BOXES:  resb BOX*(2*N+1)                ; blocks, their mirror images, and the room
ROOM    equ BOXES+BOX*2*N
GLYPH:  resb MAXC
CELL:   resb 16*MAXC                    ; colour of every letter
        resb 65536
GLOW:   resb 16*MAXC                    ; the light round it
        resb 65536
RATE    equ 44100
CHUNK   equ 65536                       ; samples computed in one go
CHUNKS  equ 60
WAV:    resb 44
PCM:    resb CHUNK*CHUNKS*4
        resb 44
        alignb 64
DRY:    resd 2*CHUNK*(CHUNKS+1)         ; two floats a sample: straight, and what goes to the echo
%ifdef TEST
%include "testvars.inc"
%endif
ENDMEM:

; ------------------------------------------------------------------------------------------------ code
section code
%include "data.inc"

; Hands `eax` pieces of work to everybody: edx is called with the number of a piece in eax.
par:    mov     [rbx-RB+vFunc],edx
        mov     [rbx-RB+vDone],eax
        mov     [rbx-RB+vNext],eax      ; from here on it can be taken
        push    15
        pop     rsi
.ask:   xor     r8d,r8d
        xor     edx,edx
        mov     ecx,worker
        call    [rbp-RP+QueueUserWorkItem]
        dec     esi
        jnz     .ask
        push    rax                     ; keeps the stack at 16
        call    worker                  ; this thread helps
        pop     rax
.wait:  pause
        cmp     [rbx-RB+vDone],esi
        jne     .wait
        ret

; What a thread of the system's pool does. Windows wants its registers back: fxsave keeps the 16 xmm in four bytes of code.
worker: push    rbx
        push    rbp
        push    rsi
        push    rdi
        push    r12
        push    r13
        push    r14
        push    r15
        sub     rsp,520
        fxsave  [rsp]
        fninit
.next:  mov     ebx,RB
        mov     ebp,RP
        or      eax,-1
        lock xadd [rbx-RB+vNext],eax
        dec     eax
        js      .out
        call    [rbx-RB+vFunc]
        lock dec dword [rbx-RB+vDone]
        jmp     .next
.out:   vzeroupper
        fxrstor [rsp]
        add     rsp,520
        pop     r15
        pop     r14
        pop     r13
        pop     r12
        pop     rdi
        pop     rsi
        pop     rbp
        pop     rbx
        ret

%include "shape.inc"                    ; where the blocks are
%include "trace.inc"                    ; what each sample sees, and which letter that is
%include "press.inc"                    ; letters into dots
%include "synth.inc"                    ; the music

; ------------------------------------------------------------------------------------------------ and here it starts
start:  mov     ebp,RP
        mov     ebx,RB
        xor     edi,edi
        push    rdi
        sub     rsp,32
        call    [rbp-RP+SetProcessDPIAware]
%ifdef TEST
        call    test_args
%endif
        push    12
        pop     rcx
.zero:  push    rdi                     ; eight arguments that are zero, and the 32 bytes every call wants
        loop    .zero
        mov     r9d,91000000h           ; popup, visible, as large as the screen
        xor     r8d,r8d
        mov     edx,sStatic
        call    [rbp-RP+CreateWindowExA]
        xchg    esi,eax
        lea     edx,[rbx-RB+vRect]
        mov     ecx,esi
        call    [rbp-RP+GetClientRect]
        mov     ecx,esi
        call    [rbp-RP+GetDC]
        xchg    esi,eax                 ; esi: the screen
        xor     ecx,ecx
        call    [rbp-RP+ShowCursor]
%ifdef TEST
        call    test_size
%endif

        ; how large a letter is: 90 of them on the short side, a multiple of four dots wide
        mov     eax,[rbx-RB+vRect+8]
        mov     ecx,[rbx-RB+vRect+12]
        cmp     eax,ecx
        cmova   eax,ecx
        cdq
        push    90
        pop     rcx
        div     ecx
        and     al,0FCh
        mov     [rbx-RB+vCW],eax
        lea     ecx,[rax+rax]
        imul    eax,eax,27
        shr     eax,4
        mov     [rbx-RB+vCH],eax
        xchg    edi,eax                 ; edi: height of a letter
        mov     eax,[rbx-RB+vRect+8]    ; columns: always an even number
        lea     eax,[rax+rcx-1]
        cdq
        div     ecx
        imul    ecx,eax
        add     eax,eax
        mov     [rbx-RB+vCols],eax
        mov     [rbx-RB+vBmi+4],ecx     ; dots in a line
        shl     ecx,2
        mov     [rbx-RB+vPitch],ecx
        mov     eax,[rbx-RB+vRect+12]
        lea     eax,[rax+rdi-1]
        cdq
        div     edi
        mov     [rbx-RB+vRows],eax
        mov     ecx,[rbx-RB+vCols]
        imul    ecx,eax
        mov     [rbx-RB+vCells],ecx
        add     eax,128                 ; below the picture there is room for the 128 letters: the bitmap is its own font
        imul    eax,edi
        neg     eax
        mov     [rbx-RB+vBmi+8],eax
        mov     dword [rbx-RB+vBmi+12],200001h
        mov     byte [rbx-RB+vBmi],40

        ; the picture is a bitmap whose dots we can write ourselves
        push    rax
        push    rax
        push    0
        push    0
        sub     rsp,32
        lea     r9d,[rbx-RB+vBits]
        xor     r8d,r8d
        lea     edx,[rbx-RB+vBmi]
        mov     ecx,esi
        call    [rbp-RP+CreateDIBSection]
        xchg    r12d,eax
        mov     ecx,esi
        call    [rbp-RP+CreateCompatibleDC]
        mov     [rbx-RB+vMem],eax
        mov     edx,r12d
        xchg    ecx,eax
        call    [rbp-RP+SelectObject]
        ; the letters: any fixed font of the system, bold
        push    sFont
        push    31h                     ; fixed pitch, modern
        push    4                       ; smooth edges
        push    0
        push    0
        push    0
        push    0
        push    0
        push    0
        push    700
        sub     rsp,32
        xor     r9d,r9d
        xor     r8d,r8d
        mov     edx,[rbx-RB+vCW]
        mov     ecx,edi
        call    [rbp-RP+CreateFontA]
        xchg    edx,eax
        mov     ecx,[rbx-RB+vMem]
        call    [rbp-RP+SelectObject]
        push    32
        pop     r13
.type:  mov     [rbx-RB+vTmp],r13d
        push    rax
        push    1
        sub     rsp,32
        lea     r9d,[rbx-RB+vTmp]
        mov     r8d,[rbx-RB+vRows]
        add     r8d,r13d
        imul    r8d,edi
        xor     edx,edx
        mov     ecx,[rbx-RB+vMem]
        call    [rbp-RP+TextOutA]
        add     rsp,48
        inc     r13d
        test    r13b,r13b
        jns     .type
        mov     edx,r12d                ; a call that gives back a handle makes Windows finish all drawing first
        mov     ecx,[rbx-RB+vMem]
        call    [rbp-RP+SelectObject]

        ; how much ink is in each of the 4 x 4 fields of every letter
        mov     edi,[rbx-RB+vRows]
        imul    edi,[rbx-RB+vCH]
        imul    edi,[rbx-RB+vPitch]
        add     edi,[rbx-RB+vBits]
        xor     r8d,r8d                 ; line of dots
.line:  lea     eax,[r8*4]
        cdq
        div     dword [rbx-RB+vCH]
        lea     r9d,[COV+rax*4]
        xor     ecx,ecx
.dot:   lea     eax,[rcx*4]
        cdq
        div     dword [rbx-RB+vCW]
        lea     r10d,[r9+rax]
        movzx   eax,byte [rdi+rcx*4]
        xor     al,255                  ; black letters on white
        imul    eax,eax,24
        cdq
        div     dword [rbx-RB+vCH]
        cdq
        div     dword [rbx-RB+vCW]
        add     [r10],al
        jnc     .ok
        or      byte [r10],-1
.ok:    inc     ecx
        cmp     ecx,[rbx-RB+vCW]
        jb      .dot
        add     edi,[rbx-RB+vPitch]
        inc     r8d
        mov     eax,[rbx-RB+vCH]
        shl     eax,7
        cmp     r8d,eax
        jb      .line

        ; bytes to floats, constants eight times, the rays of the first eight samples
        xor     ecx,ecx
.form:  movzx   eax,byte [bForm+rcx]
        cvtsi2ss xmm0,eax
        mulss   xmm0,[rbp-RP+cQuarter]
        movss   [FORM+rcx*4],xmm0
        inc     cl
        jnz     .form
        push    KN-1
        pop     rcx
.wide:  mov     eax,ecx
        shl     eax,5
        vbroadcastss ymm0,[kList+rcx*4]
        vmovaps [YK+rax],ymm0
        dec     ecx
        jns     .wide
        mov     cl,8
.ray:   lea     eax,[rcx-1]
        sub     eax,[rbx-RB+vCols]
        sub     eax,[rbx-RB+vCols]
        mov     [rbx-RB+vTmp],eax
        fild    dword [rbx-RB+vTmp]
        fmul    dword [rbp-RP+cKX]
        fstp    dword [rbx-RB+vX0-4+rcx*4]
        loop    .ray

%ifdef TEST
        call    test_begin
%endif
        ; the music, all of it, then off it goes
        call    music
%ifdef TEST
        call    test_music
%endif
        mov     r8d,2005h               ; from memory, on its own, from now on; no beep if there is no sound
        xor     edx,edx
        mov     ecx,WAV
        call    [rbp-RP+PlaySoundA]
        lea     ecx,[rbx-RB+vT0]
        call    [rbp-RP+GetSystemTimePreciseAsFileTime]

frame:  lea     ecx,[rbx-RB+vNow]
        call    [rbp-RP+GetSystemTimePreciseAsFileTime]
        fild    qword [rbx-RB+vNow]
        fild    qword [rbx-RB+vT0]
        fsubp
        fmul    dword [rbp-RP+cBar]
        fstp    dword [rbx-RB+vBar]
%ifdef TEST
        call    test_time
%endif
        cmp     dword [rbx-RB+vBar],__float32__(64.0)
        jae     quit
        call    picture

        push    0CC0020h                ; SRCCOPY
        push    0
        push    0
        push    qword [rbx-RB+vMem]
        push    qword [rbx-RB+vRows]    ; overwritten in the next line
        mov     eax,[rbx-RB+vRect+12]
        mov     [rsp],rax
        sub     rsp,40
        mov     eax,[rsp+40]
        mov     [rsp+32],rax
        mov     eax,[rsp+48]
        mov     [rsp+40],rax
        and     qword [rsp+48],0
        mov     r9d,[rbx-RB+vRect+8]
        xor     r8d,r8d
        xor     edx,edx
        mov     ecx,esi
        call    [rbp-RP+BitBlt]
        add     rsp,80
        push    0
        push    1                       ; take the message away
        sub     rsp,32
        xor     r9d,r9d
        xor     r8d,r8d
        xor     edx,edx
        mov     ecx,MSG
        call    [rbp-RP+PeekMessageA]
        add     rsp,48
        cmp     byte [MSG+16],27
        je      quit
        call    [rbp-RP+DwmFlush]       ; sleeps until the screen has shown the last picture
        jmp     frame

quit:   xor     ecx,ecx
        call    [rbp-RP+ExitProcess]

; One picture.
picture:
        push    rsi
        call    build
        mov     eax,[rbx-RB+vRows]
        mov     edx,strip
        call    par
        call    blur
        mov     eax,[rbx-RB+vRows]
        mov     edx,press
        call    par
        pop     rsi
        ret

%ifdef TEST
%include "test.inc"
%endif
CODEEND:
%ifdef TEST
        times   (BSS-CODE)-($-$$) db 0
%else
        times   (-($-$$)) & 511 db 0
%endif
ENDCODE:
