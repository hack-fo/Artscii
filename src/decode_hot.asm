; decode_hot.asm - the inner loops of the FLAC and MP3 decoders, for x86-64 with AVX2, FMA and BMI2.
; decode_hot.c says the same in plain C, decode.h what they do. Inside, arguments come the Linux way: rdi, rsi, rdx, rcx, r8, r9.
;
;   nasm -f elf64 decode_hot.asm      Linux
;   nasm -f win64 decode_hot.asm      Windows

default rel
global frame
global pairs
global mix
global fold
section .text

%ifidn __OUTPUT_FORMAT__, win64
%ifndef LINUX_WAY
%define WINDOWS_WAY
%endif
%endif
%ifdef WINDOWS_WAY
; Windows hands over arguments in rcx, rdx, r8, r9 and on the stack, and wants rdi, rsi and xmm6 to 15 back as they were.
guest:                                  ; rax = the function
    push rdi
    push rsi
    mov rdi, rcx
    mov rsi, rdx
    mov rdx, r8
    mov rcx, r9
    mov r8, [rsp + 56]
    mov r9, [rsp + 64]
    sub rsp, 56
    vmovups [rsp], xmm6
    vmovups [rsp + 16], xmm7
    vmovups [rsp + 32], xmm8
    call rax
    vmovups xmm6, [rsp]
    vmovups xmm7, [rsp + 16]
    vmovups xmm8, [rsp + 32]
    add rsp, 56
    pop rsi
    pop rdi
    ret
%macro PUBLIC 1
%1:
    lea rax, [%%inside]
    jmp guest
%%inside:
%endmacro
%else
%macro PUBLIC 1
%1:
%endmacro
%endif

; --------------------------------------------------------------------------------------------- reading bits quickly
; w holds the next bits, the first one on top, and `have` says how many of them are counted. FILL reads eight bytes, but
; only moves on by the whole bytes that fit; the bits beyond are there already and later get written over with themselves.
%define data r12
%define p    r10
%define w    r11
%define have rbx

%macro START 0-1                        ; rax = the place in bits; goes to %1 if it is not in the file any more
    mov p, rax
    shr p, 3
    add p, data
%if %0
    cmp p, last
    ja %1
%endif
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

%define last r9                         ; no reading from beyond here
%define step rdx

; --------------------------------------------------------------------------------------------- one frame of a FLAC file
; size_t frame(const Flac *f, size_t at, int64_t want, int64_t spot[2])       see decode.h
; All of it, by hand, because it is so much shorter. While it works: data = the file, place = where we are, in bits.
%define place r15
%define guess rdi                       ; the weights of this channel
%define to    rsi                       ; the next sample goes here, the one after it `step` bytes further on
%define bits  ebx
%define size  ebp
%define order r13d
%define left  r14d

%define F_FILE  0                       ; Flac
%define F_BYTES 8
%define F_OUT   24
%define F_TOTAL 32
%define F_BLOCK 40
%define F_BITS  48
%define G_C     16                      ; Guess
%define G_WASTE 592
%define GUESS   608

%define V_N     rsp                     ; what stands on the stack: samples in the frame
%define V_LEFT  rsp + 8                 ; channels to come
%define V_KIND  rsp + 16                ; how they belong together, times 8, plus the number of the channel
%define V_MOST  rsp + 24                ; the largest order
%define V_OUT   rsp + 32                ; where the samples go, 0 = nowhere
%define V_WANT  rsp + 40
%define V_AT    rsp + 48
%define V_FLAC  rsp + 56
%define V_SPOT  rsp + 64
%define V_GUESS rsp + 72                ; two of them, the second one for what nobody hears

simple: db 0, 0, 0, 0,  1, 0, 0, 0,  2, -1, 0, 0,  3, -3, 1, 0,  4, -6, 4, -1      ; the weights of the simple guesses, order 0 to 4
fold16: dq 0xfffbffe7ffaffe1f, 0x8005   ; x^80 / (x^16 + x^15 + x^2 + 1) without its first bit; and the divisor without its first

get:                                    ; eax = the next cl bits, 0 to 32; changes rcx and r11
    movzx ecx, cl
    mov rax, place
    shr rax, 3
    add rax, data
    cmp rax, last
    cmova rax, last
    mov rax, [rax]
    bswap rax
    mov r11d, r15d
    and r11d, 7
    shlx rax, rax, r11
    add place, rcx
    shr rax, 1
    not ecx
    shrx rax, rax, rcx
    ret

get_signed:
    call get
    inc ecx                             ; = 32 - the number of bits: the shifts only look at the last five bits of it
    shl eax, cl
    sar eax, cl
    ret

%macro SIGN_LAST 0                      ; eax: 0 -1 1 -2 2 -> 0 1 2 3 4
    mov ecx, eax
    sar ecx, 31
    add eax, eax
    xor eax, ecx
%endmacro

; The checksum over everything from byte rsi of the file up to the place, the checksum itself included: then the remainder
; is 0 (jz). dx = the divisor without its first bit. Eight bytes at a time: v x^16 minus the quotient times the divisor.
checksum:
    add rsi, data
    mov rdi, place
    shr rdi, 3
    add rdi, data
    xor eax, eax
.eight:
    cmp dh, 7                           ; the short one over the head has another divisor
    je .byte
    lea rcx, [rsi + 8]
    cmp rcx, rdi
    ja .byte
    shl rax, 48
    mov r8, [rsi]
    bswap r8
    xor rax, r8
    vmovq xmm0, rax
    vpclmulqdq xmm1, xmm0, [fold16], 0x00
    vpunpckhqdq xmm1, xmm1, xmm1
    vpxor xmm1, xmm1, xmm0
    vpclmulqdq xmm1, xmm1, [fold16], 0x10
    vmovq rax, xmm1
    mov rsi, rcx
    jmp .eight
.byte:
    cmp rsi, rdi
    jae .done
    xor ah, [rsi]
    inc rsi
    mov cl, 8
.bit:
    add ax, ax
    jnc .none
    xor eax, edx
.none:
    dec cl
    jnz .bit
    jmp .byte
.done:
    test ax, ax
    ret

PUBLIC frame
    mov rax, [rdi + F_FILE]
    mov eax, [rax + rsi]
    bswap eax                           ; 15 fixed bits, 1 how frames are counted, 4 size, 4 rate, 4 channels, 4 not needed
    mov r8d, eax
    shr r8d, 17
    cmp r8d, 0x7ffc
    je .head
    xor eax, eax
    ret
.head:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    mov ebx, eax
    sub rsp, 2 * GUESS
    push rcx
    push rdi
    push rsi
    push rdx
    mov data, [rdi + F_FILE]
    mov last, [rdi + F_BYTES]
    lea last, [last + data + 8]
    mov place, rsi
    shl place, 3
    add place, 32
    lea rdi, [rsp + 32]
    mov ecx, 2 * GUESS / 4
    xor eax, eax
    rep stosd

    mov cl, 8                           ; the number of the frame, written like a letter in UTF-8
    call get
    mov r13d, eax
    not al
    lzcnt ebp, eax
    xor ebp, 31                         ; 7 = one byte, 5 = two, 4 = three..
    bzhi r13d, r13d, ebp
.more:
    cmp ebp, 6
    jae .number
    inc ebp
    mov cl, 8
    call get
    and eax, 63
    shl r13, 6
    or r13, rax
    jmp .more
.number:

    mov ecx, ebx                        ; how many samples
    shr ecx, 12
    and ecx, 15
    jz .no
    mov eax, 1
    cmp cl, 8
    jae .power
    cmp cl, 6
    jae .written
    mov al, 144
    cmp cl, 1
    jne .power
    mov al, 96
.power:
    shl eax, cl
    jmp .samples
.written:
    sub ecx, 5
    shl ecx, 3
    call get
    inc eax
.samples:
    mov left, eax

    mov ecx, ebx                        ; the rate may be written here once more: not needed
    shr ecx, 8
    and ecx, 15
    sub ecx, 12
    jb .rate
    add place, 8
    jrcxz .rate
    add place, 8
.rate:
    add place, 8                        ; the checksum of the head
    mov rsi, [rsp + 8]
    mov edx, 0x700
    call checksum
    jnz .no

    mov rdi, [rsp + 16]
    bt ebx, 16                          ; counted in samples or in frames
    jc .counted
    imul r13, [rdi + F_BLOCK]
.counted:
    mov rax, [rsp + 24]
    mov [rax], r13
    mov [rax + 8], r14
    xor eax, eax
    mov rdx, [rsp]
    test rdx, rdx
    js .where                           ; only looking
    cmp rdx, r13
    jne .no
    lea rax, [rdx + r14]
    cmp rax, [rdi + F_TOTAL]
    ja .no
    shl rdx, 3
    mov rax, [rdi + F_OUT]
    add rax, rdx
.where:
    push rax
    push 1

    mov eax, ebx                        ; how the channels belong together: 0 there is only one, 4 not at all,
    shr eax, 4                          ; 1 left and difference, 2 difference and right, 3 middle and difference
    and eax, 15
    lea ecx, [rax + 1]
    sub eax, 7
    ja .related
    xor eax, eax
    cmp cl, 1
    je .kind
    mov al, 4
    jmp .kind
.related:
    mov cl, 2
    cmp al, 3
    jbe .kind
    mov al, 5                           ; there is no such kind
.kind:
    shl eax, 3
    push rax
    push rcx
    push r14
    cmp al, 32
    ja .bad

.channel:
    mov left, [V_N]
    mov ecx, [V_KIND]
    mov eax, 1 << 9 | 1 << 16 | 1 << 25 ; a difference needs one bit more
    mov rbx, [V_FLAC]
    mov bits, [rbx + F_BITS]
    bt eax, ecx
    adc bits, 0
    and ecx, 7
    lea guess, [V_GUESS + GUESS]        ; this one is not heard: all its samples go to one place
    lea to, [guess + G_WASTE + 8]
    xor edx, edx
    cmp ecx, 1
    ja .kinds
    mov rax, [V_OUT]
    test rax, rax
    jz .kinds
    lea guess, [V_GUESS + rcx * 8]
    lea to, [rax + rcx * 4]
    mov dl, 8
.kinds:

    mov cl, 8
    call get
    xor ebp, ebp
    shr eax, 1
    jnc .whole
    mov r8d, eax
.wasted:                                ; the lowest bits are all 0 and left out: a 0 for each, then a 1
    inc ebp
    dec bits
    jz .bad
    mov cl, 1
    call get
    dec eax
    jnz .wasted
    mov eax, r8d
.whole:
    mov [guess + G_WASTE], rbp
    mov r8d, eax                        ; r8 = kind: 0 always the same, 1 written out, 8 to 12 simple guess, 32 to 63 own weights
    cmp eax, 64
    jae .bad
    lea order, [rax - 31]
    cmp eax, 32
    jae .first
    xor eax, 1
    mov order, eax
    cmp eax, 1
    jbe .first                          ; always the same = guess the one before, and no difference
    lea order, [r8 - 8]
    cmp order, 4
    ja .bad
.first:
    cmp order, left
    ja .bad
    cmp order, [V_MOST]
    jbe .most
    mov [V_MOST], order
.most:
    mov ebp, order
.start:                                 ; the first samples are written out
    dec ebp
    js .weights
    mov ecx, bits
    call get_signed
    mov [to], eax
    add to, step
    jmp .start

.weights:
    cmp r8d, 32
    jb .known
    mov cl, 4
    call get
    lea r8d, [rax + 33]
    mov cl, 5
    call get
    cmp eax, 15
    ja .bad
    mov [guess], rax
.known:
    lea r10, [simple]
    lea r10, [r10 + r13 * 4]
    xor ebp, ebp
.weight:
    cmp ebp, order
    jae .weighted
    movsx eax, byte [r10 + rbp]
    cmp r8d, 32
    jb .take
    lea ecx, [r8 - 32]
    call get_signed
.take:
    cdqe
    mov ecx, ebp
    shl ecx, 4
    mov [guess + rcx + G_C], rax
    inc ebp
    jmp .weight

.weighted:                              ; the first samples become differences, too, from a guess out of silence
    test edx, edx
    jz .parts
    mov r10, to
.back:
    dec ebp
    js .parts
    sub r10, 8
    xor ecx, ecx
    xor r11d, r11d
.sum:
    cmp ecx, ebp
    jae .summed
    mov rax, rcx
    neg rax
    movsxd rax, dword [r10 + rax * 8 - 8]
    add ecx, ecx
    imul rax, [guess + rcx * 8 + G_C]
    shr ecx, 1
    add r11, rax
    inc ecx
    jmp .sum
.summed:
    mov ecx, [guess]
    sar r11, cl
    mov eax, [r10]
    sub eax, r11d
    SIGN_LAST
    mov [r10], eax
    jmp .back

.parts:                                 ; the differences, in 1, 2, 4.. parts with a k of their own
    mov size, left
    xor eax, eax
    cmp r8d, 1
    cmove eax, bits
    jbe .plain
    mov cl, 2
    call get
    cmp eax, 1
    ja .bad
    lea bits, [rax + 4]                 ; bits = how many bits tell k
    mov cl, 4
    call get
    shrx size, left, eax
    shlx ecx, size, eax
    cmp ecx, left
    jne .bad
    cmp size, order
    jb .bad
.part:
    mov ecx, bits
    call get
    inc eax
    bt eax, bits
    jc .long
    lea r8d, [rax - 1]
    mov ecx, size
    sub ecx, order
    call rice
    jmp .next
.long:                                  ; all bits of k are 1: written out plainly
    mov cl, 5
    call get
.plain:                                 ; eax = bits for each
    mov r8d, eax
    sub order, size
.same:
    jz .next
    mov ecx, r8d
    call get_signed
    SIGN_LAST
    mov [to], eax
    add to, step
    inc order
    jmp .same
.next:
    xor order, order
    sub left, size
    jnz .part
    inc dword [V_KIND]
    dec dword [V_LEFT]
    jnz .channel

    add place, 7 + 16
    and place, -8
    mov rax, place
    shr rax, 3
    lea rax, [rax + data + 8]
    cmp rax, last
    ja .bad
    mov rsi, [V_AT]
    mov edx, 0x8005
    call checksum
    jnz .bad
    mov rdi, [V_OUT]
    test rdi, rdi
    jz .good
    mov rsi, [V_N]
    lea rdx, [V_GUESS]
    mov ecx, [V_MOST]
    inc ecx
    shr ecx, 1
    call predict

    mov rdi, [V_OUT]                    ; whole numbers become floats, and the difference of two channels two channels
    mov rdx, [V_FLAC]
    mov eax, 128
    sub eax, [rdx + F_BITS]
    shl eax, 23
    vmovd xmm4, eax
    vbroadcastss ymm4, xmm4             ; 2 ^ (1 - bits)
    vbroadcasti128 ymm5, [V_GUESS + G_WASTE]
    vpshufd ymm5, ymm5, 0x88
    vpcmpeqd ymm3, ymm3, ymm3
    mov left, [V_N]
    mov ecx, [V_KIND]
    shr ecx, 3
.four:
    vmovdqu ymm0, [rdi]                 ; a b a b a b a b
    vpsllvd ymm0, ymm0, ymm5
    cmp ecx, 3
    ja .float
    vpshufd ymm1, ymm0, 0xf5            ; b b b b ..
    vpshufd ymm2, ymm0, 0xa0            ; a a a a ..
    je .middle
    dec ecx
    js .one
    jz .left
    vpaddd ymm2, ymm2, ymm1             ; difference and right: a + b, b
    vpblendd ymm0, ymm0, ymm2, 0x55
    jmp .again
.left:                                  ; left and difference: a, a - b
    vpsubd ymm2, ymm2, ymm1
    vpblendd ymm0, ymm0, ymm2, 0xaa
    jmp .again
.one:
    vmovdqa ymm0, ymm2
.again:
    inc ecx
    jmp .float
.middle:                                ; middle and difference: a + (b + 1) / 2, a - b / 2
    vpsubd ymm0, ymm1, ymm3
    vpsrad ymm0, ymm0, 1
    vpaddd ymm0, ymm0, ymm2
    vpsrad ymm1, ymm1, 1
    vpsubd ymm2, ymm2, ymm1
    vpblendd ymm0, ymm0, ymm2, 0xaa
.float:
    vcvtdq2ps ymm0, ymm0
    vmulps ymm0, ymm0, ymm4
    sub left, 4
    jb .rest
    vmovups [rdi], ymm0
    add rdi, 32
    jmp .four
.rest:                                  ; 0 to 3 more; what comes after them belongs to another core
    test r14b, 2
    jz .last
    vmovups [rdi], xmm0
    add rdi, 16
    vextractf128 xmm0, ymm0, 1
.last:
    test r14b, 1
    jz .good
    vmovlps [rdi], xmm0
.good:
    mov rax, place                      ; the length of the frame
    shr rax, 3
    sub rax, [V_AT]
.leave:
    add rsp, 72 + 2 * GUESS
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    vzeroupper
    ret
.bad:                                   ; what was written so far is noise
    mov rdi, [V_OUT]
    test rdi, rdi
    jz .zero
    mov ecx, [V_N]
    add ecx, ecx
    xor eax, eax
    rep stosd
.zero:
    xor eax, eax
    jmp .leave
.no:
    sub rsp, 40
    jmp .zero

; ------------------------------------------------------------------------------------------------------------ rice
; The next ecx numbers, each a row of zeros, a 1 and k bits, go to `to`. One filling is enough for two numbers of music with
; 24 bits. If the file ends before, the place is beyond its end afterwards, that is all.
%define n    rcx
%define k    r8
%define k1   rdi                        ; k + 1
%define tail rbp                        ; 63 - k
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
    mov [to], r13d
    add to, step
    dec ecx
    jz .end
%endmacro

rice:
    push rbx
    push rbp
    push rdi
    push r13
    push r14
    test ecx, ecx
    jz .out
    lea edi, [k + 1]
    mov tail, k
    xor tail, 63
    mov rax, place
    START .out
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
    mov place, rax
    lea t, [rax + 64]                   ; is the place still inside?
    shr t, 3
    add t, data
    cmp t, last
    ja .out
    inc u
    mov t, rax
    xor t, 7                            ; the highest bit of a byte comes first
    inc rax
    bt [data], t
    jnc .zero
    shlx u, u, k
    mov place, rax
    START .out
    shrx t, w, tail
    shr t, 1
    or u, t
    lea rax, [place + k]
    START .out
    mov [to], r13d
    add to, step
    dec ecx
    jnz .two
.end:
    PLACE
    mov place, rax
.out:
    pop r14
    pop r13
    pop rdi
    pop rbp
    pop rbx
    ret

; --------------------------------------------------------------------------------------------------------- predict
; rdi = the samples, left right left right.., rsi = how many of each, rdx = Guess, ecx = half the number of weights
;
; Every sample has to wait for the one before it: that is what makes this slow, not the multiplications. So left and
; right are done side by side, and the sums are turned round: a finished sample is at once multiplied with all weights
; and added to the sums of the samples to come. Those stand on the stack, two moments in time (left, right, left, right)
; to a register. Only the very next sample takes the short way, through registers alone.
%define s     rdi
%define todo  rsi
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
    dec todo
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
    dec todo
    jnz .moment
    jmp .out
.one:
    vmovlps [s], xmm3
.out:
    mov rsp, r11
    ret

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
    pop rdi
    mov [rdi + 16], rax
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    vzeroupper
    ret

; ----------------------------------------------------------------------------------------------------------- pairs
; void pairs(Bits *b, float *out, int64_t n, const uint32_t *quick, const Codes *codes, int more)
; No branch asks whether a number is 0: that would be guessed wrong all the time. A 0 may get a sign, it does no harm.
%define out   rsi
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

PUBLIC pairs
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
PUBLIC mix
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
PUBLIC fold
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
