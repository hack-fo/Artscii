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
%include "press.inc"                    ; the numbers of this one program: N, SETS, BITS, MASKS, ENTRY ...

BASE    equ 140000000h                  ; where Windows may put it; it may choose any other place as well
FILE    equ 200h                        ; sections begin at multiples of this in the file,
PAGE    equ 1000h                       ; and of this in memory
%if RESSIZE
RESPLACE equ PAGE+68                    ; the icon: behind the table of imports
%else
RESPLACE equ 0
%endif
%define UP(x,a) (((x)+(a)-1) / (a) * (a))
IMAGE   equ BASE + UP(PAGE+TEXTSIZE,PAGE)       ; the place for the old program: exactly as it was, only further back
%define OLD TEXT + (IMAGE-BASE-PAGE)            ; the same, seen from here

; ------------------------------------------------------------------------------------------------ header
section head start=0 vstart=BASE align=1
        db      "MZ"
; The numbers for the unpacker lie where Windows does not look: here and behind the header, up to byte 512.
LIST0:  db      LISTS0                  ; what comes behind an opcode, see LIST1
        times   60-($-$$) db 0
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

FIX:    dd      FIXING
LEARN:  dd      LEARNING                ; how much is learnt from a wrong guess
        db      LOOKS0                  ; the code: which of the sixteen bytes choose the weights; 0 = how many guessers see something new
MASK:   dw      MASKS0                  ; which of them each guesser looks at
        db      LOOKS1                  ; the data
MASKD:  dw      MASKS1
        times   FILE-($-$$) db 0

; ------------------------------------------------------------------------------------------------ what Windows reads
section .text start=FILE vstart=BASE+PAGE align=1
TEXT:
; The five functions this unpacker calls; the names of the others are packed. In front of a name there should be a guess where in
; the library the function is. A wrong one does no harm, so the last two bytes of what stands there have to do.
THUNKS:
%macro  WINAPI 1-*
%rep %0
p%1:    dq      n%1-BASE-2
%rotate 1
%endrep
IMPORTS: dq     0                       ; ends the list above, and has to be 0 here as well
THUNKEND: dd    0,LIBRARY-BASE,THUNKS-BASE
        dq      0                       ; an empty one ends this list; the resources begin with the rest of it
%if RESSIZE
        times   68-($-$$) db 0
        incbin  "press.res"             ; icon and version, not packed: the Explorer wants to see them
%else
        times   12 db 0
%endif
IMPEND  equ     IMPORTS+40
%rep %0
n%1:    db      %str(%1),0
%rotate 1
%endrep
LIBRARY: db     "kernel32.dll",0
%endmacro
        WINAPI  VirtualAlloc,VirtualFree,VirtualProtect,LoadLibraryA,GetProcAddress

; ------------------------------------------------------------------------------------------------ the unpacker
; ebp, r13d, r14d: the arithmetic decoder: how wide its range is, where in it the packed number lies, how many bits are read
; rdi: the byte that is being written.  r12: the masks.  ecx: the last bit.  rdx: the memory of the guessers:
;   -BELOW  weights             -16  what the guessers look at, 16 bytes (.byte)
;   -FACE   what they say       0    where they looked last
;   -17     how many are new    OVER what they counted, 4 bytes for every situation; behind that the corrections of the sum
FACE    equ     18 + 4*(N+4)
BELOW   equ     FACE + (SETS+1)*256*4*(N+4)
OVER    equ     UP(BELOW+8*N,64)-BELOW
FIXES   equ     OVER + (4 << BITS)
AFTER   equ     FIXES + (4*32 << 16)
MEMORY  equ     BELOW + AFTER + (2 << 16)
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
        add     r12,MASKD-MASK
        LENGTH  DATALEN
        call    unpack
%if RAWLEN
        lea     rsi,[RAW]               ; a piece that was packed already is only copied
        mov     ecx,RAWLEN
        rep movsb
        LENGTH  TAILLEN
        call    unpack
%endif

; Calls say how far away their target is, and so do most instructions that use a variable. The packer wrote down the place
; itself instead, because that is the same number every time, highest byte first. Here it becomes a distance again.
        lea     rbx,[OLD+CODE]
        push    rbx
        pop     rsi
        mov     ecx,CODELEN
.look:  lodsb
        cmp     al,0E8h
        je      .place                  ; a call
        and     al,0C7h
        cmp     al,5
        jne     .no                     ; 05 0D 15 .. 3D: a variable, seen from here
.place: mov     eax,[rsi]
        bswap   eax
        sub     eax,PLACES
        cmp     eax,LIMIT
        jae     .no                     ; not a place inside the program
        sub     eax,esi
        add     eax,ebx
        mov     [rsi],eax
        lodsd
        sub     ecx,4
.no:    loop    .look

; Pointers in the data were written as places inside the program, with a mark in the upper half.
%if MARK
.ptr:   lodsd
        cmp     dword [rsi],MARK
        jne     .none
        add     rax,rbx
        mov     [rsi-4],rax
.none:  lodsd
        cmp     rsi,rdi
        jb      .ptr
%endif

        lea     rsi,[OLD+NAMES]         ; the functions the program calls: the name of a library, the names of the functions,
        lea     rdi,[rbx+IATPLACE-CODE] ; an empty name, the next library .. and two empty names at the end
.dll:   push    rsi
        pop     rcx
        call    [pLoadLibraryA]
        xchg    rbp,rax
.over:  lodsb                           ; over the name, which is wiped: this memory has to be empty when the program starts
        mov     byte [rsi-1],0
        test    al,al
        jnz     .over
        cmp     [rsi],al
        je      .last
        push    rsi
        pop     rdx
        push    rbp
        pop     rcx
        call    [pGetProcAddress]
        stosq
        jmp     .over
.last:  scasq                           ; there is an empty place between two libraries
        inc     rsi
        cmp     [rsi],al
        jne     .dll

        push    rbx                     ; from now on the code may be run and not be written
        pop     rcx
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
        mov     edx,MEMORY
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
        lea     rdx,[rdi+FACE]
        bswap   eax                     ; four more guessers that always say the same: yes, no, yes, no. The packer has chosen the
        stosd                           ; last digits of the weight so that its bytes in another order are this number
        neg     eax
        stosd
        neg     eax
        stosd
        neg     eax
        stosd
        pop     rdi
        mov     eax,DOUBTS              ; what we have "seen" before we have seen anything
        movd    xmm4,eax
        unpcklps xmm4,xmm4
        xorps   xmm7,xmm7
        lea     r8,[rdx+OVER]
        mov     r11b,16

; What the guessers look at: the last seven bytes, this byte (no mask has it), and eight more that say where in an instruction we
; are: field, opcode, ModRM, prefix; the same of the instruction before; the opcode before that. For data the field is the place
; inside a group of four bytes, and nothing else.
.byte:  mov     bl,[rdi-1]
        mov     al,[rdx-8]
        lea     rsi,[LIST0]
        test    r12b,16                 ; the masks of the data stand where this bit is set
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
        lea     rsi,[LIST1]
        cmp     al,3
        jne     .find
        mov     bl,0C6h                 ; 0F 3A: every opcode is like this one, with one byte behind the ModRM byte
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
        movzx   esi,word [rdx-8]
        lea     r9,[rdx+rsi+AFTER]      ; what came the last time in this field after this opcode?
        movzx   esi,word [rdi-2]
        lea     r10,[rdx+rsi+AFTER+10000h]      ; .. and after these two bytes?
        mov     rax,[rdi-7]
        mov     al,[r10]
        mov     [rdx-16],rax
        mov     al,[r9]
        mov     [rdx-14],al
        inc     byte [rdx-9]            ; a one in front of the bits shows when all eight are there
.next_bit: test r11b,16
        jz      .bit
        push    N-1
        pop     rbx
.guesser: movzx eax,word [r12+rbx*2]
        mov     esi,eax                 ; every mask is its own start, so no two guessers share a memory
        mov     r11,rdx
        jmp     .next
.mix:   xor     sil,[r11]
        imul    esi,esi,PRIME
.next:  dec     r11
        add     ax,ax
        jc      .mix                    ; this byte counts
        jnz     .next
        mov     [rdx+rbx*4+4*N],esi
        shr     esi,32-BITS
        prefetcht0 [r8+rsi*4]           ; all four answers; the memory can look for those of all guessers at once
        dec     ebx
        jns     .guesser
        push    1
        pop     r11
.bit:   push    N-1
        pop     rbx
        mov     [rdx-17],bl
.model: mov     esi,[rdx+rbx*4]         ; where it looked for the bit before. rcx = that bit
        lea     rsi,[r8+rsi*4]
        add     rsi,rcx
        add     byte [rsi],1            ; seen once more, up to 255 times
        sbb     byte [rsi],0
        xor     rsi,1
        add     byte [rsi],7            ; and what it saw of the other kind counts only an eighth from now on
        shr     byte [rsi],3
        mov     esi,[rdx+rbx*4+4*N]
        mov     eax,esi
        shr     esi,32-BITS
        xor     sil,r11b                ; the next bits of this byte: only the last step, so four answers lie side by side
        mov     [rdx+rbx*4],esi
        lea     rsi,[r8+rsi*4]
        cmp     [rsi+2],ax              ; the rest of the number tells whether this is the same situation
        je      .known
        shl     eax,16
        mov     [rsi],eax               ; no: nothing seen yet
        inc     byte [rdx-17]
.known: movd    xmm0,[rsi]              ; zeros, ones
        punpcklbw xmm0,xmm7
        punpcklwd xmm0,xmm7
        cvtdq2ps xmm0,xmm0
        addps   xmm0,xmm4
        pshufd  xmm1,xmm0,1             ; the bits of a float, read as a whole number, are nearly its logarithm: the difference
        psubd   xmm1,xmm0               ; is the logarithm of the odds
        movd    [rdx+rbx*4+16-FACE],xmm1
        dec     ebx
        jns     .model

        xorps   xmm3,xmm3
        call    weigh                   ; xmm0 = sum of weight * logarithm of the odds
        haddps  xmm0,xmm0
        haddps  xmm0,xmm0
        cvtss2si eax,xmm0
        movzx   esi,word [rdx-9]        ; this byte, field, and how large the sum is: what had to be added in such cases?
        shl     esi,5
        mov     ebx,eax
        sar     ebx,24
        add     esi,ebx
        lea     rsi,[rdx+rsi*4+FIXES]
        add     eax,[rsi]
        add     eax,[rsi+4]
        mov     ebx,3F800000h           ; 1.0
        movd    xmm5,ebx
        add     eax,ebx
        movd    xmm0,eax                ; and back: the odds that the next bit is a one
        movaps  xmm1,xmm0
        addss   xmm1,xmm5
        divss   xmm0,xmm1               ; the probability

        jmp     .full
.read:  bt      [STREAM],r14d
        adc     r13d,r13d
        inc     r14d
        add     ebp,ebp
.full:  test    ebp,ebp
        jns     .read
        lea     eax,[rbp-2]
        shr     eax,12
        cvtsi2ss xmm1,eax
        mulss   xmm1,xmm0
        cvttss2si eax,xmm1              ; the range is cut in two parts, as large as they are likely
        shl     eax,12
        inc     eax                     ; however sure we are, both parts are at least 1
        xchg    eax,ebp
        cmp     r13d,ebp
        jb      .one
        sub     r13d,ebp
        sub     eax,ebp
        xchg    eax,ebp
.one:   sbb     ecx,ecx                 ; -1 = one, 0 = zero
        jnc     .zero
        subss   xmm0,xmm5
.zero:  movaps  xmm3,xmm0               ; how wrong was the guess?
        mulss   xmm3,[LEARN]
        shufps  xmm3,xmm3,0
        mulss   xmm0,[FIX]
        cvtss2si eax,xmm0
        sub     [rsi],eax
        sub     [rsi+4],eax
        call    weigh
        neg     ecx
        lea     r11d,[rcx+r11*2]
        rcl     byte [rdx-9],1
        jnc     .next_bit
        mov     al,[rdx-9]
        mov     [r9],al
        mov     [r10],al
        stosb
        dec     r15d
        jnz     .byte

        pop     rcx
        xor     edx,edx
        mov     r8d,8000h
        call    [pVirtualFree]
        jmp     [rsp+20h]

; Which weights count depends on some of the sixteen bytes: a set for each of them, and the weights of all sets are added.
; First every weight learns (xmm3 = how much and in which direction), then it is used.
weigh:  xorps   xmm0,xmm0
        push    SETS
        pop     rbx
.set:   movzx   eax,byte [r12+rbx-SETS-1]
        movzx   eax,byte [rdx+rax-17]
        mov     ah,bl
        imul    eax,eax,4*(N+4)
        lea     rsi,[rdx+rax-BELOW]
        push    4*N
        pop     rax
.four:  cvtdq2ps xmm1,[rdx+rax-FACE]
        movaps  xmm2,xmm1
        mulps   xmm2,xmm3
        addps   xmm2,[rsi+rax]
        movaps  [rsi+rax],xmm2
        mulps   xmm2,xmm1
        addps   xmm0,xmm2
        sub     eax,16
        jns     .four
        dec     ebx
        jnz     .set
        ret
CODEEND:

; ------------------------------------------------------------------------------------------------ the packed bytes
%if RAWLEN
RAW:    incbin  "press.raw"
%endif
; What comes behind an opcode: up to this one that. 20h = a ModRM byte, and so many bytes more; 80h = a second opcode byte, from
; LIST0 or LIST1 (behind 0F); C0h = one byte of VEX before it, E0h = two. Good enough for what compilers write; a wrong guess
; costs a few bits. Up to 3F only the last three bits count, for ADD, OR .. CMP are all alike; 0F lands on 7.
LIST1:  db      LISTS1
STREAM: incbin  "press.bin"
TEXTSIZE equ    $-TEXT
        align   FILE,db 0
