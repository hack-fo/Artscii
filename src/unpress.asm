; unpress.asm - a packed Windows program: the header, what Windows wants to know, our unpacker, and the packed bytes.
;
; This is the source for reading. The build does not need NASM: tools/press/Unpacker.cs holds the same bytes, instruction by
; instruction, and puts the numbers in. test/unpress.sh proves that both give the same file: it lets the packer write its numbers
; into press.inc and calls nasm with this file.
;
; The new program is an ordinary one with two sections: .text, that may be read and run, and .bss, empty memory that may be read
; and written. The unpacker writes the old program into .bss and then asks Windows to make its code runnable and no longer
; writable, so no memory is ever both. docs/PRESS.md
bits 64
default rel
%include "press.inc"                    ; the numbers of this one program: BITS, MASKS, ENTRY ...

BASE    equ 140000000h                  ; where Windows may put it; it may choose any other place as well
FILE    equ 200h                        ; sections begin at multiples of this in the file,
PAGE    equ 1000h                       ; and of this in memory
%define UP(x,a) (((x)+(a)-1) / (a) * (a))
IMAGE   equ BASE + UP(PAGE+TEXTSIZE,PAGE)       ; the place for the old program: exactly as it was, only further back
%define OLD TEXT + (IMAGE-BASE-PAGE)            ; the same, seen from here
%define N 16                             ; guessers
%define SETS 4                            ; sets of weights


; ------------------------------------------------------------------------------------------------ header
; Windows reads nothing between "MZ" and the last four bytes of the first 64, so what each guesser looks at stands there: 16 masks
; for the code, 16 for the data. "MZ" itself is one of them, and so are the last four bytes: 0040h and 0.
section head start=0 vstart=BASE align=1
MASK:   db      "MZ"
        dw      MASKS
        dd      64                      ; where the new header is
        db      "PE",0,0
        dw      8664h,2                 ; for 64 bit Intel and AMD, two sections
        dd      0,0,0
        dw      SECTS-OPT
        dw      22h                     ; can run, may use much memory
OPT:    dw      20Bh
        db      1,0
        dd      UP(TEXTSIZE,FILE),0,IMAGESIZE
        dd      start-BASE,PAGE
        dq      BASE
        dd      PAGE,FILE
        dw      6,0,0,0,WINDOWS         ; which Windows it needs, the same as before
        dd      0
        dd      UP(IMAGE-BASE+IMAGESIZE,PAGE)
        dd      FILE,0
        dw      SUBSYSTEM
        dw      8160h                   ; any address, also above 4 GB; data can not be run as code
        dq      STACK,STACKNOW,100000h,1000h
        dd      0,16
        dq      0                       ; the list of tables: no exports,
        dd      IMPORTS-BASE,IMPEND-IMPORTS
        dd      RESPLACE,RESSIZE
        times   9 dq 0
        dd      THUNKS-BASE,THUNKEND-THUNKS
        times   3 dq 0
SECTS:  db      ".text",0,0,0
        dd      TEXTSIZE,PAGE,UP(TEXTSIZE,FILE),FILE,0,0,0
        dd      60000020h               ; code; read, run
        db      ".bss",0,0,0,0
        dd      IMAGESIZE,IMAGE-BASE,0,0,0,0,0
        dd      0C0000080h              ; empty; read, write

; The header has to be 512 bytes long. Numbers for the unpacker live in the rest of it.
DOUBT:  dd      DOUBTS                  ; what we have "seen" before we have seen anything
        align   16,db 0
RATE:   times   4 dd LEARN              ; how much is learnt from a wrong guess
; What comes behind an opcode: up to this one that. 20h = a ModRM byte, and so many bytes more; 80h = a second opcode byte, from
; list 0, 1 (behind 0F) or 3; C0h = one byte of VEX before it, E0h = two. Good enough for what the compiler writes; a wrong guess
; costs a few bits. Up to 3F only the last three bits count, for ADD, OR .. CMP are all alike; 0F lands on 7.
LIST0:  db      3,20h, 4,1, 5,4, 7,81h, 4Fh,80h, 62h,0, 68h,20h, 69h,24h, 6Bh,21h, 7Fh,1, 80h,21h, 81h,24h, 83h,21h, 8Fh,20h, 0A7h,0
        db      0A8h,1, 0B7h,0, 0BFh,4, 0C1h,21h, 0C3h,0, 0C4h,0E0h, 0C5h,0C1h, 0C6h,21h, 0C7h,24h, 0CFh,0, 0DFh,20h, 0E9h,4
        db      0F5h,1, 0F6h,21h, 0FFh,20h
LIST1:  db      6Fh,20h, 73h,21h, 76h,20h, 77h,0, 7Fh,20h, 8Fh,4, 0C1h,20h, 0C6h,21h, 0FFh,20h
LIST3:  db      0FFh,21h
        times   FILE-($-$$) db 0

; ------------------------------------------------------------------------------------------------ what Windows reads
section .text start=FILE vstart=BASE+PAGE align=1
TEXT:
%if RESSIZE
        incbin  "press.res"             ; icon and version, not packed: the Explorer wants to see them
%endif
        align   8,db 0
; The five functions this unpacker calls; the names of the others are packed. In front of every name there should be a guess where in
; the library the function is. A wrong one does no harm, Windows looks for the name then: the last two bytes of what stands before.
THUNKS:
pVirtualAlloc:    dq own0-BASE-2
pVirtualFree:     dq own1-BASE-2
pVirtualProtect:  dq own2-BASE-2
pLoadLibraryA:    dq own3-BASE-2
pGetProcAddress:  dq own4-BASE-2
        dq      0
THUNKEND:
IMPORTS: dd     0,0,0,dll-BASE,THUNKS-BASE
        times 5 dd 0
IMPEND:
own0:   db      "VirtualAlloc",0
own1:   db      "VirtualFree",0
own2:   db      "VirtualProtect",0
own3:   db      "LoadLibraryA",0
own4:   db      "GetProcAddress",0
dll:    db      "kernel32.dll",0
        align   16,db 0

; ------------------------------------------------------------------------------------------------ the unpacker
; ebp, r13d, r14d: the arithmetic decoder: how wide its range is, where in it the packed number lies, how many bits are read
; rdi: the byte that is being written.  r12: the masks.  rdx: the memory of the guessers, below it what they look at (16 bytes),
; where in the memory they looked last, what they say, and their weights
%macro  LENGTH 1                        ; r15d is 0 when a piece is done
%if %1 < 65536
        mov     r15w,%1
%else
        mov     r15d,%1
%endif
%endmacro
CODESTART:
start:  sub     rsp,28h                 ; room that Windows wants to have on the stack
        lea     rdi,[OLD+CODE]
        lea     r12,[MASK]
        push    1
        pop     rbp
        xor     r13d,r13d
        xor     r14d,r14d
        mov     r15d,CODELEN
        call    unpack
%if GAP
        add     rdi,GAP                 ; on to the data
%endif
        add     r12,2*N
        LENGTH  DATALEN
        call    unpack
%if RAWLEN
        lea     rsi,[RAW]               ; a piece that was packed already is only copied
        mov     ecx,RAWLEN
        rep movsb
        LENGTH  TAILLEN
        call    unpack
%endif

; Calls and jumps say how far away their target is, and so do most instructions that use a variable. The packer wrote
; down the place itself instead, because that is the same number every time. Here it becomes a distance again.
        lea     rbx,[OLD+CODE]
        mov     rsi,rbx
        mov     ecx,CODELEN
.look:  lodsb
        xor     al,0E8h
        cmp     al,1
        jbe     .place                  ; E8 call, E9 jump
        and     al,0C7h
        cmp     al,0C5h
        jne     .no                     ; 05 0D 15 .. 3D: a variable, seen from here
.place: mov     eax,[rsi]
        cmp     eax,LIMIT
        jae     .no                     ; not a place inside the program
        sub     eax,esi
        add     eax,ebx
        mov     [rsi],eax
.no:    loop    .look

; Pointers in the data were written as places inside the program, with a mark in the upper half.
%if MARK
.ptr:   cmp     dword [rsi+4],MARK
        jne     .none
        mov     eax,[rsi]
        add     rax,rbx
        mov     [rsi],rax
.none:  lodsq
        cmp     rsi,rdi
        jb      .ptr
%endif

        lea     rsi,[OLD+NAMES]         ; the functions the program calls: the name of a library, the names of the functions,
        lea     rdi,[rbx+IATPLACE-CODE] ; an empty name, the next library .. and two empty names at the end
.dll:   mov     rcx,rsi
        call    [pLoadLibraryA]
        xchg    rbp,rax
.over:  lodsb                           ; over the name, which is wiped: this memory has to be empty when the program starts
        mov     byte [rsi-1],0
        test    al,al
        jnz     .over
        cmp     [rsi],al
        je      .last
        mov     rdx,rsi
        mov     rcx,rbp
        call    [pGetProcAddress]
        stosq
        jmp     .over
.last:  scasq                           ; there is an empty place between two libraries
        inc     rsi
        cmp     [rsi],al
        jne     .dll

        mov     rcx,rbx                 ; from now on the code may be run and not be written
        mov     edx,CODELEN
        push    20h
        pop     r8
        lea     r9,[rsp+20h]
        call    [pVirtualProtect]
        add     rsp,28h
        jmp     OLD+ENTRY

; Unpacks r15d bytes to rdi. Every guesser looks at some of the last bytes and at the bits of this byte that are known,
; and remembers what came next the last times it saw the same. The guesses are weighed; the weights are learnt too.
unpack: pop     qword [rsp+20h]
        xor     ecx,ecx
        mov     edx,BELOW + (4 << BITS)
        mov     r8d,3000h
        push    4
        pop     r9
        call    [pVirtualAlloc]
        push    rax
        push    rdi
        xchg    rdi,rax
        mov     eax,WEIGHT
        mov     ecx,(SETS+1)*256*(N+4)
        rep stosd
        bswap   eax                     ; four more guessers that always say the same: one that it is a one, three that
        stosd                           ; it is a zero, each a third as loud. The packer has chosen the last digits of
        rol     eax,8                   ; the weight so that its bytes in another order are these numbers.
        times 3 stosd
        lea     rdx,[rdi+8*N+16]        ; next come what the others say, where they looked, and what they look at
        pop     rdi
        fld     dword [DOUBT]
        movaps  xmm7,[RATE]
        mov     eax,3F800000h           ; 1.0
        movd    xmm5,eax
        pshufd  xmm5,xmm5,0
        cvtdq2ps xmm6,xmm5              ; the bits of 1.0, read as a whole number: 127 * 2^23

; What the guessers look at: the last seven bytes, this byte (no mask has it), and eight more that say where in an instruction we
; are: field, opcode, ModRM, prefix; the same of the instruction before; the opcode before that. For data the field is the place
; inside a group of four bytes, and nothing else.
.byte:  mov     bl,[rdi-1]
        mov     al,[rdx-8]
        lea     rsi,[LIST0]
        test    r12b,2*N
        jnz     .data
        test    al,al
        js      .vex
        jz      .opcode
        test    al,20h
        jnz     .modrm
        dec     eax                     ; one byte less to come
        jmp     .done
.data:  mov     eax,edi
        and     al,3
        jmp     .field
.vex:   test    al,40h
        jz      .opcode
        mov     [rdx-5],bl
        test    al,20h
        jz      .single
        and     bl,3                    ; the first of two bytes says which list
        lea     eax,[rbx-40h]
        jmp     .done
.single: and    al,0BFh
        jmp     .done
.opcode: mov    [rdx-7],bl
        and     al,3
        jz      .first
        add     rsi,LIST1-LIST0
        cmp     al,3
        jne     .find
        add     rsi,LIST3-LIST1
        jmp     .find
.first: cmp     bl,40h
        jae     .find
        and     bl,7
.find:  lodsw
        cmp     bl,al
        ja      .find
        mov     al,ah
        jmp     .done
.modrm: mov     [rdx-6],bl
        sub     al,20h
        cmp     bl,0C0h
        jae     .done                   ; only registers
        mov     ah,bl
        and     ah,7
        sub     ah,4
        jnz     .nosib
        inc     eax
.nosib: add     bl,bl
        jc      .byte4                  ; four bytes of distance
        js      .byte1
        dec     ah
        jnz     .done
.byte4: add     al,3
.byte1: inc     eax
.done:  test    al,al
        jnz     .field
        shl     qword [rdx-8],24        ; the next instruction
.field: mov     [rdx-8],al

        inc     byte [rdi]              ; a one in front of the bits shows when all eight are there
.bit:   mov     rax,[rdi-7]
        mov     [rdx-16],rax
        push    N-1
        pop     rbx
.model: movzx   eax,word [r12+rbx*2]
        mov     esi,eax                 ; every mask is its own start, so no two guessers share a memory
        mov     r8,rdx
        jmp     .next
.mix:   xor     sil,[r8]
        imul    esi,esi,PRIME
.next:  dec     r8
        add     ax,ax
        jc      .mix                    ; this byte counts
        jnz     .next
        shr     esi,32-BITS
        xor     sil,[rdi]               ; what is known of this byte: only the last step, so all of it lies close together
        mov     eax,[rdx+rbx*4-4*N-16]  ; where it looked for the bit before
        mov     [rdx+rbx*4-4*N-16],esi
        lea     eax,[rcx+rax*2]         ; rcx = that bit
        inc     word [rdx+rax*2]        ; seen once more,
        xor     al,1
        add     word [rdx+rax*2],3      ; and what it saw of the other kind counts only a quarter from now on
        shr     word [rdx+rax*2],2
        fld     st0
        fiadd   word [rdx+rsi*4+2]      ; ones
        fld     st1
        fiadd   word [rdx+rsi*4]        ; zeros
        fdivp
        fstp    dword [rdx+rbx*4-8*N-16]
        dec     ebx
        jns     .model

        xorps   xmm3,xmm3
        call    weigh                   ; xmm0 = sum of weight * logarithm of the odds
        haddps  xmm0,xmm0
        haddps  xmm0,xmm0
        addps   xmm0,xmm6
        cvtps2dq xmm0,xmm0              ; and back: the odds that the next bit is a one
        movaps  xmm1,xmm0
        addps   xmm1,xmm5
        divps   xmm0,xmm1               ; the probability

        jmp     .full
.read:  bt      [STREAM],r14d
        adc     r13d,r13d
        inc     r14d
        add     ebp,ebp
.full:  test    ebp,ebp
        jns     .read
        cvtsi2ss xmm1,rbp
        mulss   xmm1,xmm0
        cvttss2si rax,xmm1              ; the range is cut in two parts, as large as they are likely
%if CLAMP
        mov     esi,eax
        shr     esi,20
        sub     eax,esi
        inc     eax                     ; however sure we are, both parts are at least 1
%endif
        xchg    eax,ebp
        cmp     r13d,ebp
        jb      .one
        sub     r13d,ebp
        sub     eax,ebp
        xchg    eax,ebp
.one:   sbb     ecx,ecx                 ; -1 = one, 0 = zero
        jnc     .zero
        subps   xmm0,xmm5
.zero:  mulps   xmm0,xmm7               ; how wrong was the guess?
        movaps  xmm3,xmm0
        call    weigh
        neg     ecx
        rcl     byte [rdi],1
        jnc     .bit
        inc     rdi
        dec     r15d
        jnz     .byte

        fstp    st0
        pop     rcx
        xor     edx,edx
        mov     r8d,8000h
        call    [pVirtualFree]
        jmp     [rsp+20h]

; Which weights count depends on this byte so far, on the two before it and on the field: four sets, and the weights of all are added. First every weight learns (xmm3 = how much and in which direction), then it is used.
weigh:  xorps   xmm0,xmm0
        push    SETS
        pop     rbx
.set:   movzx   eax,byte [rdx+rbx-12]    ; the two bytes before, this one, field
        mov     ah,bl
        imul    eax,eax,4*(N+4)
        lea     rsi,[rdx+rax-BELOW]
        push    4*(N+4)
        pop     rax
.four:  cvtdq2ps xmm1,[rdx+rax-8*N-48]  ; the bits of a float, read as a whole number, are nearly its logarithm
        subps   xmm1,xmm6
        movaps  xmm2,xmm1
        mulps   xmm2,xmm3
        addps   xmm2,[rsi+rax-16]
        movaps  [rsi+rax-16],xmm2
        mulps   xmm2,xmm1
        addps   xmm0,xmm2
        sub     eax,16
        jnz     .four
        dec     ebx
        jnz     .set
        ret
CODEEND:
BELOW   equ     32 + 8*N + (SETS+1)*256*4*(N+4)

; ------------------------------------------------------------------------------------------------ the packed bytes
%if RAWLEN
RAW:    incbin  "press.raw"
%endif
STREAM: incbin  "press.bin"
TEXTSIZE equ    $-TEXT
        align   FILE,db 0
