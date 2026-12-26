; decode_hot.asm - the inner loops of the FLAC and MP3 decoders, for x86-64 with AVX2, FMA and BMI2.
; decode_hot.c says the same in plain C, decode.h what they do. Arguments always come the Linux way: rdi, rsi, rdx, rcx, r8, r9.
;
;   nasm -f elf64 decode_hot.asm      Linux
;   nasm -f win64 decode_hot.asm      Windows

default rel
global rice
global predict
global pairs
global mix
global fold
section .text

; --------------------------------------------------------------------------------------------- reading bits quickly
; w holds the next bits, the first one on top, and `have` says how many of them are counted. FILL reads eight bytes, but
; only moves on by the whole bytes that fit; the bits beyond are there already and later get written over with themselves.
%define data r12
%define p    r10
%define w    r11
%define have rbx

%macro START 0                          ; rax = the place in bits
    mov p, rax
    shr p, 3
    add p, data
    and eax, 7
    mov w, [p]
    bswap w
    shlx w, w, rax
    add p, 7
    lea ebx, [rax - 56]
    neg ebx
%endmacro

%macro FILL 1                           ; afterwards there are 56 to 63 bits; %1 = a free register
    mov %1, [p]
    bswap %1
    shrx %1, %1, have
    or w, %1
    mov %1, have
    xor %1, 63
    shr %1, 3
    add p, %1
    or have, 56
%endmacro

%macro PLACE 0                          ; rax = the place in bits
    mov rax, p
    sub rax, data
    shl rax, 3
    sub rax, have
%endmacro

enter:                                  ; saves the registers and starts at the place in Bits (.data, .bytes, .pos)
    pop rax
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    push rdi
    push rax
    mov data, [rdi]
    mov rax, [rdi + 16]
    START
    ret
leave:                                  ; the place goes back to Bits
    PLACE
leave_at:
    pop rdi
    mov [rdi + 16], rax
    mov rcx, [rdi + 8]
    shl rcx, 3
    cmp rcx, rax                        ; still inside? The answer of rice()
    setae al
    movzx eax, al
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    vzeroupper
    ret

; ------------------------------------------------------------------------------------------------------------ rice
; int rice(Bits *b, int32_t *out, int64_t step, int64_t n, int k)
; One filling is enough for two numbers of music with 24 bits.
%define out  rsi
%define step rdx
%define n    rcx
%define k    r8
%define k1   rdi                        ; k + 1
%define tail rbp                        ; 63 - k
%define last r9                         ; no reading from beyond here
%define z    rax
%define u    r13
%define t    r14

%macro NUMBER 1                         ; one number out of w; goes to %1 and changes nothing if there are not enough bits
    lzcnt z, w
    lea t, [z + k1]
    cmp t, have
    ja %1
    sub have, t
    shlx u, w, z                        ; the 1 after the zeros is on top now
    shlx w, w, t
    shrx u, u, tail                     ; the 1 and the k bits after it
    dec z
    shlx z, z, k
    add u, z                            ; (zeros - 1) * 2^k + 2^k + bits
    mov [out], r13d
    add out, step
    dec n
    jz leave
%endmacro

rice:
    mov last, [rdi]
    add last, [rdi + 8]
    add last, 8
    call enter
    test n, n
    jz leave
    shl step, 2
    mov r8d, r8d
    lea k1, [k + 1]
    mov tail, k
    xor tail, 63
.two:
    cmp p, last
    ja .end
    FILL u
    NUMBER .slow
    NUMBER .two
    jmp .two

.slow:                                  ; a very long row of zeros: bit by bit
    PLACE
    mov u, -1
.zero:
    lea t, [rax + 64]                   ; is the place still inside?
    shr t, 3
    add t, data
    cmp t, last
    ja .bad
    inc u
    mov t, rax
    xor t, 7                            ; the highest bit of a byte comes first
    inc rax
    bt [data], t
    jnc .zero
    shlx u, u, k
    mov r15, rax
    START
    shrx t, w, tail
    shr t, 1
    or u, t
    lea rax, [r15 + k]
    START
    mov [out], r13d
    add out, step
    dec n
    jnz .two
.end:
    jmp leave
.bad:                                   ; not a place inside: rice() answers 0
    jmp leave_at

; --------------------------------------------------------------------------------------------------------- predict
; void predict(int32_t *s, int64_t n, const Guess *g, int64_t pairs)       Guess: .shift[2], .c[36][2], all 64 bits
;
; Every sample has to wait for the one before it: that is what makes this slow, not the multiplications. So left and
; right are done side by side, and the sums are turned round: a finished sample is at once multiplied with all weights
; and added to the sums of the samples to come. Those stand on the stack, two moments in time (left, right, left, right)
; to a register. Only the very next sample takes the short way, through registers alone.
%define s     rdi
%define left  rsi
%define shift rdx
%define c     rdx + 16

predict:
    mov r11, rsp
    sub rsp, 17 * 32
    and rsp, -32
    vpxor xmm0, xmm0, xmm0              ; xmm0 = the sum for the next sample
    shl rcx, 5
    lea rax, [rcx + 32]
.clear:
    vmovdqa [rsp + rax - 32], ymm0
    sub rax, 32
    jnz .clear
.moment:
    vmovdqu xmm5, [s]
    vpsrld xmm4, xmm5, 1
    vpslld xmm5, xmm5, 31
    vpsrad xmm5, xmm5, 31
    vpxor xmm5, xmm5, xmm4              ; 0 1 2 3 4 -> 0 -1 1 -2 2
    vpsrlvq xmm1, xmm0, [shift]         ; only the lower halves count: it does not matter that zeros come in on top
    vpmovzxdq xmm3, xmm5
    vpaddq xmm1, xmm1, xmm3             ; xmm1 = the first sample, left and right
    vpmuldq xmm3, xmm1, [c]
    vpaddq xmm3, xmm3, [rsp + 16]
    vpsrlvq xmm3, xmm3, [shift]
    vpunpckhdq xmm5, xmm5, xmm5
    vpaddq xmm2, xmm3, xmm5             ; xmm2 = the second one
    vshufps xmm3, xmm1, xmm2, 0x88
    dec left
    jz .one
    vmovups [s], xmm3
    vpmuldq xmm5, xmm1, [c + 16]
    vpaddq xmm5, xmm5, [rsp + 32]
    vpmuldq xmm0, xmm2, [c]
    vpaddq xmm0, xmm0, xmm5
    vinserti128 ymm1, ymm1, xmm1, 1
    vinserti128 ymm2, ymm2, xmm2, 1
    xor eax, eax
.ahead:
    vpmuldq ymm3, ymm1, [c + rax + 16]
    vpmuldq ymm4, ymm2, [c + rax]
    vpaddq ymm3, ymm3, [rsp + rax + 32]
    vpaddq ymm3, ymm3, ymm4
    vmovdqa [rsp + rax], ymm3
    add rax, 32
    cmp rax, rcx
    jb .ahead
    add s, 16
    dec left
    jnz .moment
    jmp .out
.one:
    vmovlps [s], xmm3
.out:
    mov rsp, r11
    vzeroupper
    ret

; ----------------------------------------------------------------------------------------------------------- pairs
; void pairs(Bits *b, float *out, int64_t n, const uint32_t *quick, const Codes *codes, int more)
; No branch asks whether a number is 0: that would be guessed wrong all the time. A 0 may get a sign, it does no harm.
%define quick rcx
%define power r8
%define LEAF  8208 * 4
%define more  r9
%define e     rax                       ; the answer of the table
%define a     r13
%define v     r14

%macro SIGNED 3                         ; out[%1] = the number at bit %2 of e, its sign %3 bits away
    rorx v, e, %2
    and r14d, 15
    rorx a, e, %3
    shlx a, w, a
    shr a, 63
    shl r13d, 31
    or r13d, [power + v * 4]
    mov [out + %1], r13d
%endmacro

pairs:
    call enter
    mov r9d, r9d
.next:
    FILL a
    mov e, w
    shr e, 64 - 9
    mov eax, [quick + e * 4]
    cmp eax, 1 << 30
    jae .rare
.known:
    SIGNED 0, 22, 12
    SIGNED 4, 18, 6
    shlx w, w, e
    and eax, 63
    sub have, e
    add out, 8
.done:
    dec rdx
    jnz .next
    jmp leave
.rare:
    test eax, eax
    jns .more
    movzx eax, ax                       ; the code is longer than 9 bits: go through the leaves, they are sorted
    lea v, [power + LEAF + e * 8]
    mov a, w
    mov ebp, -1
    or a, rbp
.leaf:
    add v, 8
    cmp a, [v]
    ja .leaf
    mov eax, [v - 8]
    bt eax, 30
    jnc .known
.more:                                  ; 15 is 15 plus some bits
    rorx a, e, 12
    and r13d, 63
    shlx w, w, a
    sub have, a
    mov ebp, 2
.number:
    rorx v, e, 22
    and r14d, 15
    jz .zero
    cmp r14d, 15
    jne .small
    mov a, more
    neg a
    shrx a, w, a
    add v, a
    shlx w, w, more
    sub have, more
.small:
    mov a, w
    shr a, 63
    shl r13d, 31
    add w, w
    dec have
    or r13d, [power + v * 4]
    mov [out], r13d
    jmp .on
.zero:
    mov [out], r14d
.on:
    add out, 4
    shl eax, 4
    dec ebp
    jnz .number
    jmp .done

; ------------------------------------------------------------------------------------------------------------- mix
; void mix(float *sum, const float *x, int64_t step, const float *matrix, int64_t rows)
; Eight sums of eight, because a processor starts two of these every step and needs four steps for each.
mix:
%assign i 0
%rep 8
    vxorps xmm %+ i, xmm %+ i, xmm %+ i
%assign i i + 1
%endrep
    sub rcx, -128
    sub rdi, -128
.row:
    vbroadcastsd ymm8, [rsi]
    add rsi, rdx
%assign i 0
%rep 8
    vfmadd231ps ymm %+ i, ymm8, [rcx + i * 32 - 128]
%assign i i + 1
%endrep
    add rcx, 256
    dec r8
    jnz .row
%assign i 0
%rep 8
    vmovups [rdi + i * 32 - 128], ymm %+ i
%assign i i + 1
%endrep
    vzeroupper
    ret

; ------------------------------------------------------------------------------------------------------------ fold
; void fold(float *out, const float *v, const float *window)
fold:
%assign i 0
%rep 4
    vxorps xmm %+ i, xmm %+ i, xmm %+ i
%assign i i + 1
%endrep
    mov eax, 16
    mov rcx, -128                       ; half a row back, and then one and a half
.row:
%assign i 0
%rep 4
    vmovups ymm4, [rsi + i * 32]
    vfmadd231ps ymm %+ i, ymm4, [rdx + i * 32]
%assign i i + 1
%endrep
    sub rdx, -128
    add rsi, rcx
    xor rcx, -128 ^ -384
    dec eax
    jnz .row
%assign i 0
%rep 4
    vmovups [rdi + i * 32], ymm %+ i
%assign i i + 1
%endrep
    vzeroupper
    ret

%ifidn __OUTPUT_FORMAT__, elf64
section .note.GNU-stack noalloc noexec nowrite progbits
%endif
