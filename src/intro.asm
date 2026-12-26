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
%define BSS     5000h
%else
%define BSS     3000h
%endif

N       equ 125                         ; blocks (5 x 5 x 5)
BOX     equ 128                         ; bytes of one record
MAXC    equ 65536                       ; room for so many letters

; Short addresses: rbx always points into the variables, rbp into the constants.
%define V(x)    rbx-RB+x
%define C(x)    rbp-RP+x
%define Y(k)    rbp-YP+YK+(k-kList)*8   ; while the picture is computed rbp points to constants that exist eight times
%define YF(k)   YK+(k-kList)*8          ; the same, from anywhere

%include "pe.inc"                       ; the file header

; ------------------------------------------------------------------------------------------------ memory that starts as zeros
section .bss nobits vstart=BASE+BSS
sectalign off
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
        resd    2*CHUNK                 ; silence before the first sample
DRY:    resd 2*CHUNK*(CHUNKS+1)         ; two floats a sample: straight, and what goes to the echo
%ifdef TEST
%include "testvars.inc"
%endif
ENDMEM:

; ------------------------------------------------------------------------------------------------ code
section code
%include "data.inc"

; Hands `eax` pieces of work to everybody: edx is called with the number of a piece in eax.
par:    sub     rsp,40
        mov     [V(vFunc)],edx
        mov     [V(vDone)],eax
        mov     [V(vNext)],eax      ; from here on it can be taken
        push    15
        pop     rsi
.ask:   xor     r8d,r8d
        xor     edx,edx
        mov     ecx,worker
        call    [C(QueueUserWorkItem)]
        dec     esi
        jnz     .ask
        call    worker                  ; this thread helps
.wait:  pause
        cmp     [V(vDone)],esi
        jne     .wait
        add     rsp,40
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
        lock xadd [V(vNext)],eax
        dec     eax
        js      .out
        call    [V(vFunc)]
        lock dec dword [V(vDone)]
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
        call    [C(SetProcessDPIAware)]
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
        call    [C(CreateWindowExA)]
        xchg    esi,eax
        lea     edx,[V(vRect)]
        mov     ecx,esi
        call    [C(GetClientRect)]
        mov     ecx,esi
        call    [C(GetDC)]
        xchg    esi,eax                 ; esi: the screen
        xor     ecx,ecx
        call    [C(ShowCursor)]
%ifdef TEST
        call    test_size
%endif

        ; how large a letter is: 90 of them on the short side, a multiple of four dots wide
        mov     eax,[V(vRect+8)]
        mov     ecx,[V(vRect+12)]
        cmp     eax,ecx
        cmova   eax,ecx
        cdq
        push    90
        pop     rcx
        div     ecx
        and     al,0FCh
        mov     [V(vCW)],eax
        lea     ecx,[rax+rax]
        imul    eax,eax,27
        shr     eax,4
        mov     [V(vCH)],eax
        xchg    edi,eax                 ; edi: height of a letter
        mov     eax,[V(vRect+8)]    ; columns: always an even number
        lea     eax,[rax+rcx-1]
        cdq
        div     ecx
        imul    ecx,eax
        add     eax,eax
        mov     [V(vCols)],eax
        mov     [V(vBmi+4)],ecx     ; dots in a line
        shl     ecx,2
        mov     [V(vPitch)],ecx
        mov     eax,[V(vRect+12)]
        lea     eax,[rax+rdi-1]
        cdq
        div     edi
        mov     [V(vRows)],eax
        mov     ecx,[V(vCols)]
        imul    ecx,eax
        mov     [V(vCells)],ecx
        add     eax,128                 ; below the picture there is room for the 128 letters: the bitmap is its own font
        imul    eax,edi
        neg     eax
        mov     [V(vBmi+8)],eax
        mov     dword [V(vBmi+12)],200001h
        mov     byte [V(vBmi)],40

        ; the picture is a bitmap whose dots we can write ourselves
        push    0
        push    0
        sub     rsp,32
        lea     r9d,[V(vBits)]
        xor     r8d,r8d
        lea     edx,[V(vBmi)]
        mov     ecx,esi
        call    [C(CreateDIBSection)]
        xchg    r12d,eax
        mov     ecx,esi
        call    [C(CreateCompatibleDC)]
        mov     [V(vMem)],eax
        mov     edx,r12d
        xchg    ecx,eax
        call    [C(SelectObject)]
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
        mov     edx,[V(vCW)]
        mov     ecx,edi
        call    [C(CreateFontA)]
        xchg    edx,eax
        mov     ecx,[V(vMem)]
        call    [C(SelectObject)]
        push    32
        pop     r13
.type:  mov     [V(vTmp)],r13d
        push    rax
        push    1
        sub     rsp,32
        lea     r9d,[V(vTmp)]
        mov     r8d,[V(vRows)]
        add     r8d,r13d
        imul    r8d,edi
        xor     edx,edx
        mov     ecx,[V(vMem)]
        call    [C(TextOutA)]
        add     rsp,48
        inc     r13d
        test    r13b,r13b
        jns     .type
        mov     edx,r12d                ; a call that gives back a handle makes Windows finish all drawing first
        mov     ecx,[V(vMem)]
        call    [C(SelectObject)]

        ; how much ink is in each of the 4 x 4 fields of every letter
        mov     edi,[V(vRows)]
        imul    edi,[V(vCH)]
        imul    edi,[V(vPitch)]
        add     edi,[V(vBits)]
        xor     r8d,r8d                 ; line of dots
.line:  lea     eax,[r8*4]
        cdq
        div     dword [V(vCH)]
        lea     r9d,[COV+rax*4]
        xor     ecx,ecx
.dot:   lea     eax,[rcx*4]
        cdq
        div     dword [V(vCW)]
        lea     r10d,[r9+rax]
        movzx   eax,byte [rdi+rcx*4]
        xor     al,255                  ; black letters on white
        imul    eax,eax,24
        cdq
        div     dword [V(vCH)]
        cdq
        div     dword [V(vCW)]
        add     [r10],al
        jnc     .ok
        or      byte [r10],-1
.ok:    inc     ecx
        cmp     ecx,[V(vCW)]
        jb      .dot
        add     edi,[V(vPitch)]
        inc     r8d
        mov     eax,[V(vCH)]
        shl     eax,7
        cmp     r8d,eax
        jb      .line

        ; bytes to floats, constants eight times, the rays of the first eight samples
        xor     ecx,ecx
.form:  movzx   eax,byte [bForm+rcx]
        cvtsi2ss xmm0,eax
        mulss   xmm0,[C(cQuarter)]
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
        push    8
        pop     rcx
.ray:   lea     eax,[rcx-1]
        sub     eax,[V(vCols)]
        sub     eax,[V(vCols)]
        mov     [V(vTmp)],eax
        fild    dword [V(vTmp)]
        fmul    dword [C(cKX)]
        fstp    dword [V(vX0-4+rcx*4)]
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
        call    [C(PlaySoundA)]
        lea     ecx,[V(vT0)]
        call    [C(GetSystemTimePreciseAsFileTime)]

frame:  lea     ecx,[V(vNow)]
        call    [C(GetSystemTimePreciseAsFileTime)]
        fild    qword [V(vNow)]
        fild    qword [V(vT0)]
        fsubp
        fmul    dword [C(cBar)]
        fstp    dword [V(vBar)]
%ifdef TEST
        call    test_time
%endif
        cmp     dword [V(vBar)],__float32__(64.0)
        jae     quit
        call    picture

        push    rax
        push    0CC0020h                ; copy the dots as they are
        push    0
        push    0
        push    qword [V(vMem)]
        push    qword [V(vRect+12)]
        sub     rsp,32
        mov     r9d,[V(vRect+8)]
        xor     r8d,r8d
        xor     edx,edx
        mov     ecx,esi
        call    [C(BitBlt)]
        add     rsp,80
        push    0
        push    1                       ; take the message away
        sub     rsp,32
        xor     r9d,r9d
        xor     r8d,r8d
        xor     edx,edx
        mov     ecx,MSG
        call    [C(PeekMessageA)]
        add     rsp,48
        cmp     byte [MSG+16],27
        je      quit
        call    [C(DwmFlush)]       ; sleeps until the screen has shown the last picture
        jmp     frame

quit:   xor     ecx,ecx
        call    [C(ExitProcess)]

; One picture.
picture:
        push    rsi
        call    build
        mov     eax,[V(vRows)]
        mov     edx,strip
        call    par
        call    blur
        call    sign
        mov     eax,[V(vRows)]
        mov     edx,press
        call    par
        pop     rsi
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
