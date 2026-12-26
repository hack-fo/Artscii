; letters.asm - the two inner loops of the letter engine, for x86-64 with AVX2 and FMA. letters.c says the same in plain C.
;
;   nasm -f elf64 letters.asm      Linux
;   nasm -f win64 letters.asm      Windows
;
; letters_choose   eight cells at a time: 120 samples of light in, eight letters with their colours out
; letters_set      four pixels at a time: letter, ink, ground and glow become 32-bit pixels

default rel
global letters_choose
global letters_set

; ------------------------------------------------------------------------------------------------ calling conventions
%ifidn __OUTPUT_FORMAT__, win64
%ifndef LINUX_WAY
%define WINDOWS_WAY
%endif
%endif
%macro ENTER_ 1                         ; %1 = bytes of own memory, aligned to 32. The argument ends up in rdi.
    push rbp
    mov rbp, rsp
    push rbx
    push r12
    push r13
    push r14
    push r15
%ifdef WINDOWS_WAY
    push rdi
    push rsi
    sub rsp, 160 + 8                    ; Windows wants xmm6 to xmm15 back
%assign i 6
%rep 10
    movups [rsp + (i - 6) * 16], xmm %+ i
%assign i i + 1
%endrep
    mov rdi, rcx
    mov rcx, rsp
%else
    mov rcx, rsp
%endif
    sub rsp, %1 + 32
    and rsp, -32
    mov [rsp + %1], rcx
%endmacro

%macro LEAVE_ 1
    mov rsp, [rsp + %1]
%ifdef WINDOWS_WAY
%assign i 6
%rep 10
    movups xmm %+ i, [rsp + (i - 6) * 16]
%assign i i + 1
%endrep
    add rsp, 160 + 8
    pop rsi
    pop rdi
%endif
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbx
    pop rbp
    vzeroupper
    ret
%endmacro

; ------------------------------------------------------------------------------------------------ numbers
%ifidn __OUTPUT_FORMAT__, win64
section .rdata align=32
%else
section .rodata align=32
%endif

%macro EIGHT 2
%1: times 8 dd %2
%endmacro

EIGHT c_r, 0.32                         ; how bright red, green and blue look
EIGHT c_g, 0.56
EIGHT c_b, 0.12
EIGHT c_max, 0.10
EIGHT one, 1.0
EIGHT far_away, 1000000000.0
EIGHT per15, 0.0666666666666667
EIGHT fifteen, 15.0
EIGHT thirteen, 13.0
EIGHT tiny, 0.0001
EIGHT half_curve, 512.0
EIGHT last_step, 1023.0
EIGHT k03, 0.03
EIGHT k80, 0.80
EIGHT k10, 0.10
EIGHT k42, 0.42
EIGHT four, 7.5
EIGHT k028, 0.028
EIGHT twenty, 20.0
EIGHT nineteen, 19.0
EIGHT k19, 1.9
EIGHT k12, 1.2
EIGHT k05, 0.5
EIGHT k006, 0.006
EIGHT k122, 1.22
EIGHT k14, 0.14
EIGHT k30, 0.30
EIGHT k04, 0.04
EIGHT k55, 0.55
EIGHT k25, 0.25
EIGHT k02, 0.02
EIGHT k08, 0.08
EIGHT k004, 0.004
EIGHT k22, 2.2
EIGHT five, 5.0
EIGHT positive, 0x7fffffff
EIGHT low5, 31
EIGHT byte1, 255
EIGHT seven, 7
%assign i 0
%rep 15
EIGHT bit %+ i, (1 << i)
%assign i i + 1
%endrep

; Three neighbours in memory belong to one cell. Eight cells are three registers; instead of sorting every one of them into
; "first of all cells, second of all cells ..." they are only mixed, and the sums are sorted once at the end.
sort0:   dd 0, 3, 6, 1, 4, 7, 2, 5       ; where cell 0..7 is in the mixed order of the first, second and third column
sort1:   dd 1, 4, 7, 2, 5, 0, 3, 6
sort2:   dd 2, 5, 0, 3, 6, 1, 4, 7
unsort0: dd 0, 3, 6, 1, 4, 7, 2, 5       ; and the way back
unsort1: dd 5, 0, 3, 6, 1, 4, 7, 2
unsort2: dd 2, 5, 0, 3, 6, 1, 4, 7

spread:  db 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1      ; one byte of cover for b, g, r and x of a pixel
         db 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3
across:  dw 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3

section .text

; ------------------------------------------------------------------------------------------------ letters_choose
struc JOB                                ; struct Choose of letters.h
.r:      resq 1
.g:      resq 1
.b:      resq 1
.z:      resq 1
.m:      resq 1
.pitch:  resq 1
.cells:  resq 1
.letter: resq 1
.told:   resq 1
.held:   resq 1
.ink:    resq 1
.paper:  resq 1
.lum:    resq 1
.plane:  resq 1
.grain:  resq 1
.turn:   resq 1
.curve:  resq 1
.ramps:  resq 1
.shape:  resq 1
.miss:   resq 1
endstruc

struc V                                 ; own memory: the 15 samples of eight cells, and what is known about the cells
.l:      resb 15 * 32
.sum:    resb 11 * 32                   ; r, g, b, brightness, brightest, darkest, family, empty, r g b of the empty ones
.tone:   resb 32
.sky:    resb 32
.edge:   resb 32
.was:    resb 32
.letter: resb 32
.big:    resb 32
.size:
endstruc
%define SUM(n) rsp + V.sum + 32 * n

%macro MIXED 4                          ; ymm%1 = eight samples from [%2], %3 %4: which ones from the second and third register
    vmovups ymm%1, [%2]
    vblendps ymm%1, ymm%1, [%2 + 32], %3
    vblendps ymm%1, ymm%1, [%2 + 64], %4
%endmacro

%macro COLUMN 3                         ; column %1 of three, and the two masks for MIXED
    vxorps ymm5, ymm5, ymm5             ; r g b
    vxorps ymm6, ymm6, ymm6
    vxorps ymm7, ymm7, ymm7
    vxorps ymm8, ymm8, ymm8             ; brightness
    vxorps ymm9, ymm9, ymm9             ; brightest
    vmovaps ymm10, [far_away]           ; darkest
    vxorps ymm11, ymm11, ymm11          ; family of the brightest
    vxorps ymm12, ymm12, ymm12          ; how many empty samples, and their r g b
    vxorps ymm13, ymm13, ymm13
    vxorps ymm14, ymm14, ymm14
    vxorps ymm15, ymm15, ymm15
    lea rcx, [rsp + V.l + %1 * 32]
    mov ebp, 5
%%row:
    MIXED 0, r8 + rax, %2, %3
    MIXED 1, r9 + rax, %2, %3
    MIXED 2, r10 + rax, %2, %3
    vmaxps ymm3, ymm0, ymm1
    vmaxps ymm3, ymm3, ymm2
    vmulps ymm3, ymm3, [c_max]
    vfmadd231ps ymm3, ymm2, [c_b]
    vfmadd231ps ymm3, ymm1, [c_g]
    vfmadd231ps ymm3, ymm0, [c_r]
    vmovaps [rcx], ymm3
    vaddps ymm5, ymm5, ymm0
    vaddps ymm6, ymm6, ymm1
    vaddps ymm7, ymm7, ymm2
    vaddps ymm8, ymm8, ymm3
    vminps ymm10, ymm10, ymm3
    vcmpgtps ymm4, ymm3, ymm9
    vmaxps ymm9, ymm3, ymm9
    MIXED 3, r12 + rax, %2, %3
    vblendvps ymm11, ymm11, ymm3, ymm4
    MIXED 4, r11 + rax, %2, %3
    vxorps ymm3, ymm3, ymm3
    vcmpeqps ymm4, ymm4, ymm3
    vandps ymm3, ymm4, [one]
    vaddps ymm12, ymm12, ymm3
    vandps ymm0, ymm0, ymm4
    vaddps ymm13, ymm13, ymm0
    vandps ymm1, ymm1, ymm4
    vaddps ymm14, ymm14, ymm1
    vandps ymm2, ymm2, ymm4
    vaddps ymm15, ymm15, ymm2
    add rax, rbx                        ; the next row of samples
    add rcx, 96
    dec ebp
    jnz %%row
    mov rax, r13
    vmovdqa ymm0, [sort%1]
%assign n 0
%rep 11
%assign from n + 5
    vpermps ymm1, ymm0, ymm %+ from
%if %1 = 0
%elif n = 4                             ; the brightest of the three columns, and its family
    vmovaps ymm2, [SUM(4)]
    vcmpgtps ymm3, ymm1, ymm2
    vblendvps ymm1, ymm2, ymm1, ymm3
%elif n = 5
    vminps ymm1, ymm1, [SUM(5)]
%elif n = 6
    vmovaps ymm2, [SUM(6)]
    vblendvps ymm1, ymm2, ymm1, ymm3
%else
    vaddps ymm1, ymm1, [SUM(n)]
%endif
    vmovaps [SUM(n)], ymm1
%assign n n + 1
%endrep
%endmacro

%macro CURVE_ 4                         ; ymm%1 = curve number %2 at the light ymm%3; ymm%4 is used
    vsqrtps ymm%3, ymm%3
    vmulps ymm%3, ymm%3, [half_curve]
    vminps ymm%3, ymm%3, [last_step]
    vcvttps2dq ymm%3, ymm%3
    vpcmpeqd ymm%4, ymm%4, ymm%4
    vgatherdps ymm%1, [rsi + ymm%3 * 4 + %2 * 4096], ymm%4
%endmacro

%macro PATTERN 1                        ; the samples of column %1 that are brighter than ymm8, as bits, added to ymm9
    vmovdqa ymm0, [unsort%1]
    vpermps ymm1, ymm0, ymm8
    vxorps ymm2, ymm2, ymm2
%assign y 0
%rep 5
%assign n y * 3 + %1
    vcmpltps ymm3, ymm1, [rsp + V.l + n * 32]
    vandps ymm3, ymm3, [bit %+ n]
    vorps ymm2, ymm2, ymm3
%assign y y + 1
%endrep
    vmovdqa ymm0, [sort%1]
    vpermps ymm2, ymm0, ymm2
    vorps ymm9, ymm9, ymm2
%endmacro

%macro MISS 2                           ; ymm%1 = how badly letter ymm%2 fits; ymm10 11 12: the three parts of the pattern. Uses ymm0 1 2
    vpslld ymm0, ymm%2, 5
    vpslld ymm1, ymm%2, 6
    vpaddd ymm0, ymm0, ymm1             ; 96 numbers a letter
%assign n 10
%rep 3
    vpaddd ymm1, ymm0, ymm %+ n
    vpcmpeqd ymm2, ymm2, ymm2
%if n = 10
    vgatherdps ymm%1, [rdx + ymm1 * 4], ymm2
%else
%assign at (n - 10) * 128
    vgatherdps ymm3, [rdx + ymm1 * 4 + at], ymm2
    vaddps ymm%1, ymm%1, ymm3
%endif
%assign n n + 1
%endrep
%endmacro

letters_choose:
    ENTER_ V.size
    mov r8, [rdi + JOB.r]
    mov r9, [rdi + JOB.g]
    mov r10, [rdi + JOB.b]
    mov r11, [rdi + JOB.z]
    mov r12, [rdi + JOB.m]
    mov rbx, [rdi + JOB.pitch]
    mov rsi, [rdi + JOB.curve]
    mov rdx, [rdi + JOB.miss]
    xor r13d, r13d                      ; bytes from the first sample
    xor r14d, r14d                      ; bytes from the first cell
    mov r15, [rdi + JOB.cells]
    mov rax, r13

.cells:
    COLUMN 0, 0x92, 0x24
    COLUMN 1, 0x24, 0x49
    COLUMN 2, 0x49, 0x92

    ; mean colour ymm13 14 15, brightest channel, brightness of an even area
    vmovaps ymm0, [per15]
    vmulps ymm13, ymm0, [SUM(0)]
    vmulps ymm14, ymm0, [SUM(1)]
    vmulps ymm15, ymm0, [SUM(2)]
    vmulps ymm1, ymm0, [SUM(3)]
    CURVE_ 7, 0, 1, 2
    vmovaps [rsp + V.tone], ymm7
    vmaxps ymm0, ymm13, ymm14
    vmaxps ymm0, ymm0, ymm15
    vmaxps ymm0, ymm0, [tiny]
    vmovaps [rsp + V.big], ymm0
    vmovaps ymm1, [SUM(7)]
    vcmpeqps ymm6, ymm1, [fifteen]
    vmovaps [rsp + V.sky], ymm6
    mov rax, [rdi + JOB.letter]
    vmovdqa ymm5, [rax + r14]
    vmovdqa [rsp + V.was], ymm5

    ; an even area: a letter as dense as it is bright; the brightness it is chosen for lags a little
    mov rax, [rdi + JOB.held]
    vmovaps ymm2, [rax + r14]
    vsubps ymm3, ymm7, ymm2
    vandps ymm3, ymm3, [positive]
    vmovaps ymm4, [k10]
    vblendvps ymm4, ymm4, [k028], ymm6
    vcmpltps ymm3, ymm3, ymm4
    vblendvps ymm12, ymm7, ymm2, ymm3
    mov rcx, [rdi + JOB.grain]
    vaddps ymm2, ymm12, [rcx + r14]
    vmulps ymm2, ymm2, [twenty]
    vxorps ymm3, ymm3, ymm3
    vmaxps ymm2, ymm2, ymm3
    vminps ymm2, ymm2, [nineteen]
    vcvttps2dq ymm2, ymm2
    vcvttps2dq ymm3, [SUM(6)]           ; the family; the empty sky has its own
    vpxor ymm4, ymm4, ymm4
    vpcmpeqd ymm4, ymm4, ymm3
    vpand ymm4, ymm4, ymm6
    vpand ymm4, ymm4, [seven]
    vpor ymm3, ymm3, ymm4
    vpslld ymm4, ymm3, 4                ; * 20
    vpslld ymm3, ymm3, 2
    vpaddd ymm3, ymm3, ymm4
    vpaddd ymm2, ymm2, ymm3
    vpcmpeqd ymm4, ymm4, ymm4
    mov rcx, [rdi + JOB.ramps]
    vpgatherdd ymm3, [rcx + ymm2 * 4], ymm4
    vmovdqa [rsp + V.letter], ymm3

    ; where an outline runs through the cell: 3 to 13 samples of something, or much contrast
    vmovaps ymm8, [SUM(4)]              ; brightest
    vmovaps ymm9, [SUM(5)]              ; darkest
    vcmpgtps ymm2, ymm1, [one]
    vcmpltps ymm3, ymm1, [thirteen]
    vandps ymm2, ymm2, ymm3
    vsubps ymm10, ymm8, ymm9
    vaddps ymm3, ymm8, [k03]
    vmulps ymm3, ymm3, [k80]
    vcmpgtps ymm3, ymm10, ymm3
    vorps ymm2, ymm2, ymm3
    vcmpgtps ymm3, ymm8, [k10]
    vandps ymm2, ymm2, ymm3
    vmovaps ymm3, [five]                ; in the empty sky only where it is a wire (family 5)
    vcmpneqps ymm3, ymm3, [SUM(6)]
    vandps ymm3, ymm3, ymm6
    vandnps ymm2, ymm3, ymm2
    vmovaps [rsp + V.edge], ymm2
    vmovmskps ecx, ymm2
    test ecx, ecx
    jz .no_edge

    vmovaps ymm11, ymm8
    CURVE_ 1, 1, 11, 3
    vmaxps ymm1, ymm7, ymm1
    vblendvps ymm7, ymm7, ymm1, ymm2    ; the tone of the outline
    vmovaps [rsp + V.tone], ymm7
    vblendvps ymm12, ymm12, ymm1, ymm2
    vfmadd132ps ymm10, ymm9, [k42]      ; darkest + 0.42 of the way
    vmovaps ymm8, ymm10
    vpxor ymm9, ymm9, ymm9
    PATTERN 0
    PATTERN 1
    PATTERN 2
    vpcmpeqd ymm2, ymm2, ymm2
    mov rcx, [rdi + JOB.shape]
    vpgatherdd ymm4, [rcx + ymm9], ymm2
    vpand ymm4, ymm4, [byte1]           ; the best letter for this pattern
    vpand ymm10, ymm9, [low5]
    vpsrld ymm11, ymm9, 5
    vpand ymm11, ymm11, [low5]
    vmovaps ymm8, ymm12                 ; keep
    vpsrld ymm12, ymm9, 10
    MISS 6, 5
    MISS 9, 4
    vmovaps ymm12, ymm8
    vsubps ymm6, ymm6, ymm9             ; does the old one do nearly as well?
    vcmpltps ymm6, ymm6, [four]
    vpxor ymm0, ymm0, ymm0
    vpcmpgtd ymm0, ymm5, ymm0
    vandps ymm6, ymm6, ymm0
    vblendvps ymm4, ymm4, ymm5, ymm6
    vmovaps ymm2, [rsp + V.edge]
    vmovaps ymm3, [rsp + V.letter]
    vblendvps ymm3, ymm3, ymm4, ymm2
    vmovaps [rsp + V.letter], ymm3
    vmovaps ymm6, [rsp + V.sky]
.no_edge:
    vmovaps [rax + r14], ymm12          ; held

    ; ink ymm8 9 10 for the letter, a darker shade ymm3 4 5 for the ground
    vmovaps ymm11, [rsp + V.big]
    vmovaps ymm0, [k122]
    vfmadd213ps ymm0, ymm7, [k14]
    vdivps ymm0, ymm0, ymm11
    vsubps ymm1, ymm7, [k05]
    vmulps ymm1, ymm1, [k12]
    vxorps ymm2, ymm2, ymm2
    vmaxps ymm1, ymm1, ymm2
    vmovaps ymm2, [k19]
    vsubps ymm1, ymm2, ymm1
    vblendvps ymm0, ymm0, ymm1, ymm6
    vmulps ymm8, ymm7, [k04]
    vblendvps ymm8, ymm8, [k006], ymm6
    vmovaps ymm9, ymm8
    vmovaps ymm10, ymm8
    vfmadd231ps ymm8, ymm13, ymm0
    vfmadd231ps ymm9, ymm14, ymm0
    vfmadd231ps ymm10, ymm15, ymm0
    vmovaps ymm1, ymm11
    CURVE_ 0, 2, 1, 2
    vmulps ymm0, ymm0, [k80]
    vmovaps ymm1, [k30]
    vblendvps ymm0, ymm1, ymm0, ymm6
    vmulps ymm3, ymm13, ymm0
    vmulps ymm4, ymm14, ymm0
    vmulps ymm5, ymm15, ymm0

    ; where sky shows through between the samples, its ground goes on
    vmovaps ymm0, [SUM(7)]
    vmaxps ymm0, ymm0, [one]
    vmovaps ymm1, [one]
    vdivps ymm12, ymm1, ymm0
    vmovaps ymm0, [SUM(8)]
    vmaxps ymm0, ymm0, [SUM(9)]
    vmaxps ymm0, ymm0, [SUM(10)]
    vmulps ymm0, ymm0, ymm12
    CURVE_ 1, 2, 0, 2
    vmulps ymm1, ymm1, [k80]
    vmulps ymm1, ymm1, ymm12
    vandnps ymm1, ymm6, ymm1
    vmulps ymm0, ymm1, [SUM(8)]
    vmaxps ymm3, ymm3, ymm0
    vmulps ymm0, ymm1, [SUM(9)]
    vmaxps ymm4, ymm4, ymm0
    vmulps ymm0, ymm1, [SUM(10)]
    vmaxps ymm5, ymm5, ymm0
    vmaxps ymm0, ymm3, ymm4             ; never brighter than 0.55
    vmaxps ymm0, ymm0, ymm5
    vmovaps ymm1, [k55]
    vmaxps ymm0, ymm0, ymm1
    vdivps ymm0, ymm1, ymm0
    vmulps ymm3, ymm3, ymm0
    vmulps ymm4, ymm4, ymm0
    vmulps ymm5, ymm5, ymm0

    ; letters take turns to change, unless the light has jumped
    mov rax, [rdi + JOB.told]
    vmovaps ymm12, [rax + r14]
    vsubps ymm0, ymm7, ymm12
    vandps ymm0, ymm0, [positive]
    vcmpltps ymm0, ymm0, [k30]
    vmovdqa ymm1, [rsp + V.was]
    vpxor ymm2, ymm2, ymm2
    vpcmpgtd ymm2, ymm1, ymm2
    vandps ymm0, ymm0, ymm2
    mov rcx, [rdi + JOB.turn]
    vmovdqa ymm2, [rcx + r14]
    vandnps ymm0, ymm2, ymm0
    vmovdqa ymm2, [rsp + V.letter]
    vblendvps ymm2, ymm2, ymm1, ymm0
    mov rcx, [rdi + JOB.letter]
    vmovdqa [rcx + r14], ymm2
    vpcmpeqd ymm11, ymm2, ymm1          ; the same letter as before
    vblendvps ymm12, ymm7, ymm12, ymm11
    vmovaps [rax + r14], ymm12

    ; and colours do not change for nothing: keep the old ones if nothing is far from them
    mov rax, [rdi + JOB.ink]
    add rax, r14
    mov rcx, [rdi + JOB.plane]
    vsubps ymm0, ymm8, [rax]
    vandps ymm0, ymm0, [positive]
    vsubps ymm1, ymm9, [rax + rcx]
    vandps ymm1, ymm1, [positive]
    vmaxps ymm0, ymm0, ymm1
    vsubps ymm1, ymm10, [rax + rcx * 2]
    vandps ymm1, ymm1, [positive]
    vmaxps ymm0, ymm0, ymm1
    vmaxps ymm1, ymm8, ymm9
    vmaxps ymm1, ymm1, ymm10
    vmovaps ymm2, [k02]
    vfmadd231ps ymm2, ymm1, [k10]
    vmovaps ymm7, [one]
    vblendvps ymm7, ymm7, [k25], ymm6
    vmulps ymm2, ymm2, ymm7
    vcmpltps ymm0, ymm0, ymm2
    vandps ymm11, ymm11, ymm0
    mov rax, [rdi + JOB.paper]
    add rax, r14
    vsubps ymm0, ymm3, [rax]
    vandps ymm0, ymm0, [positive]
    vsubps ymm1, ymm4, [rax + rcx]
    vandps ymm1, ymm1, [positive]
    vmaxps ymm0, ymm0, ymm1
    vsubps ymm1, ymm5, [rax + rcx * 2]
    vandps ymm1, ymm1, [positive]
    vmaxps ymm0, ymm0, ymm1
    vmaxps ymm1, ymm3, ymm4
    vmaxps ymm1, ymm1, ymm5
    vmovaps ymm2, [k004]
    vfmadd231ps ymm2, ymm1, [k08]
    vmulps ymm2, ymm2, ymm7
    vcmpltps ymm0, ymm0, ymm2
    vandps ymm11, ymm11, ymm0
    vblendvps ymm3, ymm3, [rax], ymm11
    vblendvps ymm4, ymm4, [rax + rcx], ymm11
    vblendvps ymm5, ymm5, [rax + rcx * 2], ymm11
    vmovaps [rax], ymm3
    vmovaps [rax + rcx], ymm4
    vmovaps [rax + rcx * 2], ymm5
    mov rax, [rdi + JOB.ink]
    add rax, r14
    vblendvps ymm8, ymm8, [rax], ymm11
    vblendvps ymm9, ymm9, [rax + rcx], ymm11
    vblendvps ymm10, ymm10, [rax + rcx * 2], ymm11
    vmovaps [rax], ymm8
    vmovaps [rax + rcx], ymm9
    vmovaps [rax + rcx * 2], ymm10

    ; only what is really bright glows
    vmovaps ymm0, [rsp + V.big]
    vsubps ymm1, ymm0, [k42]
    vxorps ymm2, ymm2, ymm2
    vmaxps ymm1, ymm1, ymm2
    vmovaps ymm2, [one]
    vblendvps ymm2, ymm2, [k55], ymm6
    vmulps ymm1, ymm1, ymm2
    vminps ymm1, ymm1, [k22]
    vdivps ymm1, ymm1, ymm0
    mov rax, [rdi + JOB.lum]
    add rax, r14
    vmulps ymm0, ymm13, ymm1
    vmovaps [rax], ymm0
    vmulps ymm0, ymm14, ymm1
    vmovaps [rax + rcx], ymm0
    vmulps ymm0, ymm15, ymm1
    vmovaps [rax + rcx * 2], ymm0

    add r13, 96
    mov rax, r13
    add r14, 32
    sub r15, 8
    jg .cells
    LEAVE_ V.size

; ------------------------------------------------------------------------------------------------ letters_set
struc SE                                ; struct Set of letters.h
.out:    resq 1
.pitch:  resq 1
.cells:  resq 1
.fours:  resq 1
.lines:  resq 1
.light:  resq 1
.letter: resq 1
.down:   resq 1
.dither: resq 1
.first:  resq 1
endstruc

letters_set:
    ENTER_ 0
    mov r8, [rdi + SE.out]
    mov r9, [rdi + SE.pitch]
    mov r10, [rdi + SE.cells]
    mov r11, [rdi + SE.fours]
    mov r12, [rdi + SE.lines]
    mov r13, [rdi + SE.light]
    mov r14, [rdi + SE.letter]
    mov r15, [rdi + SE.down]
    mov rbx, [rdi + SE.dither]
    mov rdx, [rdi + SE.first]
    vmovdqa ymm12, [spread]
    vmovdqa ymm13, [across]
    test r10, r10
    jz .done
    xor edi, edi                        ; bytes from the first line of the letters
.line:
    vmovdqa ymm15, [r15]                ; how far down in the cell
    mov eax, edx
    and eax, 3
    shl eax, 5
    vmovdqa ymm14, [rbx + rax]
    mov rsi, r8
    xor ecx, ecx                        ; cell
.cell:
    mov rax, rcx
    shl rax, 6
    vmovdqa ymm0, [r13 + rax + 32]
    vpmulhrsw ymm0, ymm0, ymm15
    vpaddw ymm0, ymm0, [r13 + rax]      ; at this line: ground, letter - ground, and their steps from pixel to pixel
    vpermq ymm1, ymm0, 0x00
    vpermq ymm2, ymm0, 0x55
    vpermq ymm3, ymm0, 0xaa
    vpermq ymm4, ymm0, 0xff
    vpmullw ymm5, ymm3, ymm13
    vpaddw ymm1, ymm1, ymm5             ; ground of four pixels
    vpmullw ymm6, ymm4, ymm13
    vpaddw ymm2, ymm2, ymm6             ; letter - ground
    vpsllw ymm3, ymm3, 2
    vpsllw ymm4, ymm4, 2
    mov rax, [r14 + rcx * 8]
    add rax, rdi
    mov rbp, r11
.four:
    vpbroadcastd ymm5, [rax]
    vpshufb ymm5, ymm5, ymm12
    vpmulhuw ymm5, ymm5, ymm2
    vpaddw ymm5, ymm5, ymm1
    vpaddw ymm5, ymm5, ymm14
    vpsrlw ymm5, ymm5, 7
    vextracti128 xmm6, ymm5, 1
    vpackuswb xmm5, xmm5, xmm6
    vmovdqu [rsi], xmm5
    vpaddw ymm1, ymm1, ymm3
    vpaddw ymm2, ymm2, ymm4
    add rax, 4
    add rsi, 16
    dec rbp
    jnz .four
    inc rcx
    cmp rcx, r10
    jb .cell
    add r8, r9
    add r15, 32
    lea rdi, [rdi + r11 * 4]
    inc edx
    dec r12
    jnz .line
.done:
    LEAVE_ 0

%ifidn __OUTPUT_FORMAT__, elf64
section .note.GNU-stack noalloc noexec nowrite progbits
%endif
