// Unpacker.cs - the packed program: header, the functions of Windows it needs, the machine code of the unpacker, the packed bytes.
//
// The same as src/unpress.asm, where the explanations are, without the need for NASM. test/unpress.sh compares both.
using System.Globalization;
using System.Text;

static class Unpacker
{
    public const uint PAGE = 0x1000, FILE = 0x200;
    static uint Up(uint x, uint a) => (x + a - 1) / a * a;

    // Two digits: a byte.  #NAME 'NAME: a number, four bytes or one.  ~NAME >NAME: how far it is from the end of this instruction to a
    // place, four bytes or one.  =NAME: r15 = this number, the shorter way if it is small.  ?NAME: only if this number is not 0.
    const string code = """
        start:    48 83 EC 28                       ; sub rsp,28h
                  48 8D 3D ~OLD_CODE                ; lea rdi,[OLD+CODE]
                  4C 8D 25 ~MASK                    ; lea r12,[MASK]
                  6A 01                             ; push 1
                  5D                                ; pop rbp
                  45 31 ED                          ; xor r13d,r13d
                  45 31 F6                          ; xor r14d,r14d
                  41 BF #CODELEN                    ; mov r15d,CODELEN
                  E8 ~unpack                        ; call unpack
                  ?GAP 48 81 C7 #GAP                ; add rdi,GAP
                  4C 8D 25 ~MASKD                   ; lea r12,[MASKD]
                  =DATALEN                          ; mov r15,DATALEN
                  E8 ~unpack                        ; call unpack
                  ?RAWLEN 48 8D 35 ~RAW             ; lea rsi,[RAW]
                  ?RAWLEN B9 #RAWLEN                ; mov ecx,RAWLEN
                  ?RAWLEN F3 A4                     ; rep movsb
                  ?RAWLEN =TAILLEN                  ; mov r15,TAILLEN
                  ?RAWLEN E8 ~unpack                ; call unpack
                  48 8D 1D ~OLD_CODE                ; lea rbx,[OLD+CODE]
                  ?MENDS 48 8D 35 ~MEND             ; lea rsi,[MEND]
                  ?MENDS B9 #MENDS                  ; mov ecx,MENDS
        mend:     ?MENDS AD                         ; lodsd
                  ?MENDS 92                         ; xchg eax,edx
                  ?MENDS AD                         ; lodsd
                  ?MENDS 89 44 13 FC                ; mov [rbx+rdx-4],eax
                  ?MENDS E2 >mend                   ; loop .mend
                  ?MARK 48 8D B3 #CODELEN           ; lea rsi,[rbx+CODELEN]
        ptr:      ?MARK AD                          ; lodsd
                  ?MARK 83 3E 'MARK                 ; cmp dword [rsi],MARK
                  ?MARK 75 >none                    ; jne .none
                  ?MARK 48 01 D8                    ; add rax,rbx
                  ?MARK 48 89 46 FC                 ; mov [rsi-4],rax
        none:     ?MARK AD                          ; lodsd
                  ?MARK 48 39 FE                    ; cmp rsi,rdi
                  ?MARK 72 >ptr                     ; jb .ptr
                  48 8D 35 ~OLD_NAMES               ; lea rsi,[OLD+NAMES]
                  48 8D BB #IATPLACE_CODE           ; lea rdi,[rbx+IATPLACE-CODE]
        dll:      56                                ; push rsi
                  59                                ; pop rcx
                  FF 15 ~pLoadLibraryA              ; call [pLoadLibraryA]
                  48 95                             ; xchg rbp,rax
        over:     AC                                ; lodsb
                  C6 46 FF 00                       ; mov byte [rsi-1],0
                  84 C0                             ; test al,al
                  75 >over                          ; jnz .over
                  38 06                             ; cmp [rsi],al
                  74 >last                          ; je .last
                  56                                ; push rsi
                  5A                                ; pop rdx
                  55                                ; push rbp
                  59                                ; pop rcx
                  FF 15 ~pGetProcAddress            ; call [pGetProcAddress]
                  48 AB                             ; stosq
                  EB >over                          ; jmp .over
        last:     48 AF                             ; scasq
                  48 FF C6                          ; inc rsi
                  38 06                             ; cmp [rsi],al
                  75 >dll                           ; jne .dll
                  53                                ; push rbx
                  59                                ; pop rcx
                  BA #CODELEN                       ; mov edx,CODELEN
                  6A 20                             ; push 20h
                  41 58                             ; pop r8
                  4C 8D 4C 24 20                    ; lea r9,[rsp+20h]
                  FF 15 ~pVirtualProtect            ; call [pVirtualProtect]
                  48 83 C4 28                       ; add rsp,28h
                  E9 ~OLD_ENTRY                     ; jmp OLD+ENTRY
        unpack:   8F 44 24 20                       ; pop qword [rsp+20h]
                  31 C9                             ; xor ecx,ecx
                  BA #MEMORY                        ; mov edx,MEMORY
                  41 B8 00 30 00 00                 ; mov r8d,3000h
                  6A 04                             ; push 4
                  41 59                             ; pop r9
                  FF 15 ~pVirtualAlloc              ; call [pVirtualAlloc]
                  50                                ; push rax
                  57                                ; push rdi
                  48 97                             ; xchg rdi,rax
                  B8 #WEIGHT                        ; mov eax,WEIGHT
                  B9 00 20 01 00                    ; mov ecx,(SETS+1)*256*(N+4)
                  F3 AB                             ; rep stosd
                  48 8D 97 B2 00 00 00              ; lea rdx,[rdi+FACE]
                  0F C8                             ; bswap eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  5F                                ; pop rdi
                  48 89 62 D0                       ; mov [rdx-STACK0],rsp
                  B8 #DOUBTS                        ; mov eax,DOUBTS
                  66 0F 6E E0                       ; movd xmm4,eax
                  0F 14 E4                          ; unpcklps xmm4,xmm4
                  0F 57 FF                          ; xorps xmm7,xmm7
                  4C 8D 82 0E 01 00 00              ; lea r8,[rdx+OVER]
                  41 B3 10                          ; mov r11b,16
        byte:     8A 5F FF                          ; mov bl,[rdi-1]
                  48 8B 47 F9                       ; mov rax,[rdi-7]
                  0F B7 77 FE                       ; movzx esi,word [rdi-2]
                  4C 8D 94 32 #AFTER_TWO            ; lea r10,[rdx+rsi+AFTER+TWO]
                  41 8A 02                          ; mov al,[r10]
                  48 89 42 F0                       ; mov [rdx-16],rax
                  8A 42 F8                          ; mov al,[rdx-8]
                  48 8D 35 ~LIST0                   ; lea rsi,[LIST0]
                  41 F6 C4 'DATABITS                ; test r12b,(MASKD-TEXT) & 71h
                  75 >data                          ; jnz .data
                  84 C0                             ; test al,al
                  78 >vex                           ; js .vex
                  74 >opcode                        ; jz .opcode
                  A8 20                             ; test al,20h
                  74 >less                          ; jz .less
                  A8 40                             ; test al,40h
                  75 >sib                           ; jnz .sib
                  88 5A FA                          ; mov [rdx-6],bl
                  0F B6 F0                          ; movzx esi,al
                  83 E6 10                          ; and esi,10h
                  88 5C 32 CE                       ; mov [rdx+rsi-LAST],bl
                  2C 20                             ; sub al,20h
                  80 FB C0                          ; cmp bl,0C0h
                  73 >step                          ; jae .step
                  88 DC                             ; mov ah,bl
                  80 E4 07                          ; and ah,7
                  80 EC 04                          ; sub ah,4
                  75 >nosib                         ; jnz .nosib
                  04 60                             ; add al,60h
        nosib:    00 DB                             ; add bl,bl
                  72 >byte4                         ; jc .byte4
                  78 >byte1                         ; js .byte1
                  FE CC                             ; dec ah
                  75 >step                          ; jnz .step
                  57                                ; push rdi
        byte4:    04 03                             ; add al,3
        byte1:    04 02                             ; add al,2
        less:     FF C8                             ; dec eax
        step:     E9 ~done                          ; jmp .done
        sib:      2C 60                             ; sub al,60h
                  80 E3 07                          ; and bl,7
                  80 FB 05                          ; cmp bl,5
                  75 >done                          ; jne .done
                  80 7A FA 40                       ; cmp byte [rdx-6],40h
                  72 >byte4                         ; jb .byte4
                  EB >done                          ; jmp .done
        data:     8B 47 E0                          ; mov eax,[rdi-32]
                  89 42 FB                          ; mov [rdx-5],eax
                  8A 47 F8                          ; mov al,[rdi-8]
                  88 42 FF                          ; mov [rdx-1],al
                  89 F8                             ; mov eax,edi
                  24 03                             ; and al,3
                  88 42 F8                          ; mov [rdx-8],al
                  E9 ~after                         ; jmp .after
        vex:      A8 40                             ; test al,40h
                  74 >opcode                        ; jz .opcode
                  88 5A F9                          ; mov [rdx-7],bl
                  A8 20                             ; test al,20h
                  74 >single                        ; jz .single
                  80 E3 03                          ; and bl,3
                  8D 43 D0                          ; lea eax,[rbx-30h]
                  EB >done                          ; jmp .done
        single:   24 BF                             ; and al,0BFh
                  EB >done                          ; jmp .done
        opcode:   88 DC                             ; mov ah,bl
                  86 62 F9                          ; xchg ah,[rdx-7]
                  88 62 FB                          ; mov [rdx-5],ah
                  24 03                             ; and al,3
                  74 >first                         ; jz .first
                  48 83 C6 'LIST0LEN                ; add rsi,LIST1-LIST0
                  3C 02                             ; cmp al,2
                  72 >find                          ; jb .find
                  B3 C6                             ; mov bl,0C6h
                  77 >find                          ; ja .find
                  88 C3                             ; mov bl,al
        first:    80 FB E8                          ; cmp bl,0E8h
                  75 >other                         ; jne .other
                  57                                ; push rdi
        other:    80 FB 40                          ; cmp bl,40h
                  73 >find                          ; jae .find
                  80 E3 07                          ; and bl,7
        find:     66 AD                             ; lodsw
                  38 C3                             ; cmp bl,al
                  77 >find                          ; ja .find
                  8A 42 F8                          ; mov al,[rdx-8]
                  24 10                             ; and al,10h
                  08 E0                             ; or al,ah
                  3C 08                             ; cmp al,8
                  75 >done                          ; jne .done
                  84 42 FB                          ; test [rdx-5],al
                  75 >done                          ; jnz .done
                  D0 E8                             ; shr al,1
        done:     A8 AF                             ; test al,0AFh
                  75 >field                         ; jnz .field
                  FF 42 E0                          ; inc dword [rdx-MANY]
                  8B 72 E0                          ; mov esi,[rdx-MANY]
                  48 89 BC F2 #BEGIN                ; mov [rdx+rsi*8+BEGIN],rdi
                  A8 40                             ; test al,40h
                  8A 42 F9                          ; mov al,[rdx-7]
                  74 >end                           ; jz .end
                  0F BE DB                          ; movsx ebx,bl
                  3C EB                             ; cmp al,0EBh
                  74 >short                         ; je .short
                  84 C0                             ; test al,al
                  79 >short                         ; jns .short
                  8B 5F FC                          ; mov ebx,[rdi-4]
                  0F CB                             ; bswap ebx
        short:    01 F3                             ; add ebx,esi
                  89 9C B2 #JUMP                    ; mov [rdx+rsi*4+JUMP],ebx
                  0F B7 DB                          ; movzx ebx,bx
                  C6 84 1A #MARKS 01                ; mov byte [rdx+rbx+MARKS],1
        end:      40 F6 C7 03                       ; test dil,3
                  75 >inside                        ; jnz .inside
                  3C 90                             ; cmp al,90h
                  74 >begin                         ; je .begin
                  3C C3                             ; cmp al,0C3h
                  75 >inside                        ; jne .inside
        begin:    FF 42 E4                          ; inc dword [rdx-FUNCS]
                  8B 42 E4                          ; mov eax,[rdx-FUNCS]
                  89 BC 82 #FUNC                    ; mov [rdx+rax*4+FUNC],edi
        inside:   31 C0                             ; xor eax,eax
                  88 42 F8                          ; mov [rdx-8],al
                  48 C1 62 F8 18                    ; shl qword [rdx-8],24
        field:    88 42 F8                          ; mov [rdx-8],al
                  0F B6 F0                          ; movzx esi,al
                  83 E6 10                          ; and esi,10h
                  8A 44 32 CE                       ; mov al,[rdx+rsi-LAST]
                  24 38                             ; and al,38h
                  88 42 F0                          ; mov [rdx-16],al
                  8A 42 FA                          ; mov al,[rdx-6]
                  24 C7                             ; and al,0C7h
                  88 42 F3                          ; mov [rdx-13],al
                  8B 72 E0                          ; mov esi,[rdx-MANY]
                  6A 40                             ; push 64
                  58                                ; pop rax
                  F3 48 0F BC 84 32 #MARKS          ; tzcnt rax,[rdx+rsi+MARKS]
                  88 42 F1                          ; mov [rdx-15],al
        after:    8B 72 F8                          ; mov esi,[rdx-8]
                  81 E6 FF FF C7 00                 ; and esi,0C7FFFFh
                  4C 8D 8C 32 #AFTER                ; lea r9,[rdx+rsi+AFTER]
                  41 8A 01                          ; mov al,[r9]
                  88 42 F2                          ; mov [rdx-14],al
                  FE 42 F7                          ; inc byte [rdx-9]
        next_bit: 41 F6 C3 10                       ; test r11b,16
                  74 >bit                           ; jz .bit
                  6A 1B                             ; push N-1
                  5B                                ; pop rbx
        guesser:  41 0F B7 04 5C                    ; movzx eax,word [r12+rbx*2]
                  89 C6                             ; mov esi,eax
                  49 89 D3                          ; mov r11,rdx
                  EB >next                          ; jmp .next
        mix:      41 32 33                          ; xor sil,[r11]
                  69 F6 #PRIME                      ; imul esi,esi,PRIME
        next:     49 FF CB                          ; dec r11
                  66 01 C0                          ; add ax,ax
                  72 >mix                           ; jc .mix
                  75 >next                          ; jnz .next
                  89 74 9A 70                       ; mov [rdx+rbx*4+4*N],esi
                  C1 EE 'SHIFT                      ; shr esi,32-BITS
                  41 0F 18 0C B0                    ; prefetcht0 [r8+rsi*4]
                  41 0F 18 4C B0 40                 ; prefetcht0 [r8+rsi*4+64]
                  FF CB                             ; dec ebx
                  79 >guesser                       ; jns .guesser
                  6A 01                             ; push 1
                  41 5B                             ; pop r11
        bit:      6A 1B                             ; push N-1
                  5B                                ; pop rbx
                  88 5A EF                          ; mov [rdx-17],bl
        model:    8B 34 9A                          ; mov esi,[rdx+rbx*4]
                  4C 01 C6                          ; add rsi,r8
                  48 01 CE                          ; add rsi,rcx
                  80 06 01                          ; add byte [rsi],1
                  80 1E 00                          ; sbb byte [rsi],0
                  48 83 F6 01                       ; xor rsi,1
                  80 06 07                          ; add byte [rsi],7
                  C0 2E 03                          ; shr byte [rsi],3
                  8B 74 9A 70                       ; mov esi,[rdx+rbx*4+4*N]
                  89 F0                             ; mov eax,esi
                  C1 EE 'SHIFT                      ; shr esi,32-BITS
                  44 30 DE                          ; xor sil,r11b
                  49 8D 34 B0                       ; lea rsi,[r8+rsi*4]
                  53                                ; push rbx
                  66 8B 1E                          ; mov bx,[rsi]
                  66 39 46 02                       ; cmp [rsi+2],ax
                  74 >known                         ; je .known
                  48 83 C6 40                       ; add rsi,64
                  66 39 46 02                       ; cmp [rsi+2],ax
                  74 >known                         ; je .known
                  66 3B 1E                          ; cmp bx,[rsi]
                  73 >new                           ; jae .new
                  48 83 EE 40                       ; sub rsi,64
        new:      C1 E0 10                          ; shl eax,16
                  89 06                             ; mov [rsi],eax
                  FE 42 EF                          ; inc byte [rdx-17]
        known:    5B                                ; pop rbx
                  66 0F 6E 06                       ; movd xmm0,[rsi]
                  4C 29 C6                          ; sub rsi,r8
                  89 34 9A                          ; mov [rdx+rbx*4],esi
                  66 0F 60 C7                       ; punpcklbw xmm0,xmm7
                  66 0F 61 C7                       ; punpcklwd xmm0,xmm7
                  0F 5B C0                          ; cvtdq2ps xmm0,xmm0
                  0F 58 C4                          ; addps xmm0,xmm4
                  66 0F 70 C8 01                    ; pshufd xmm1,xmm0,1
                  66 0F FA C8                       ; psubd xmm1,xmm0
                  66 0F 7E 8C 9A 5E FF FF FF        ; movd [rdx+rbx*4+16-FACE],xmm1
                  FF CB                             ; dec ebx
                  79 >model                         ; jns .model
                  0F 57 DB                          ; xorps xmm3,xmm3
                  E8 ~weigh                         ; call weigh
                  F2 0F 7C C0                       ; haddps xmm0,xmm0
                  F2 0F 7C C0                       ; haddps xmm0,xmm0
                  F3 0F 2D C0                       ; cvtss2si eax,xmm0
                  0F B7 72 F7                       ; movzx esi,word [rdx-9]
                  C1 E6 05                          ; shl esi,5
                  89 C3                             ; mov ebx,eax
                  C1 FB 18                          ; sar ebx,24
                  01 DE                             ; add esi,ebx
                  48 8D B4 B2 #FIXES                ; lea rsi,[rdx+rsi*4+FIXES]
                  03 06                             ; add eax,[rsi]
                  03 46 04                          ; add eax,[rsi+4]
                  BB 00 00 80 3F                    ; mov ebx,3F800000h
                  66 0F 6E EB                       ; movd xmm5,ebx
                  01 D8                             ; add eax,ebx
                  66 0F 6E C0                       ; movd xmm0,eax
                  0F 28 C8                          ; movaps xmm1,xmm0
                  F3 0F 58 CD                       ; addss xmm1,xmm5
                  F3 0F 5E C1                       ; divss xmm0,xmm1
                  EB >full                          ; jmp .full
        read:     44 0F A3 35 ~STREAM               ; bt [STREAM],r14d
                  45 11 ED                          ; adc r13d,r13d
                  41 FF C6                          ; inc r14d
                  01 ED                             ; add ebp,ebp
        full:     85 ED                             ; test ebp,ebp
                  79 >read                          ; jns .read
                  8D 45 FE                          ; lea eax,[rbp-2]
                  C1 E8 0C                          ; shr eax,12
                  F3 0F 2A C8                       ; cvtsi2ss xmm1,eax
                  F3 0F 59 C8                       ; mulss xmm1,xmm0
                  F3 0F 2C C1                       ; cvttss2si eax,xmm1
                  C1 E0 0C                          ; shl eax,12
                  FF C0                             ; inc eax
                  95                                ; xchg eax,ebp
                  41 39 ED                          ; cmp r13d,ebp
                  72 >one                           ; jb .one
                  41 29 ED                          ; sub r13d,ebp
                  29 E8                             ; sub eax,ebp
                  95                                ; xchg eax,ebp
        one:      19 C9                             ; sbb ecx,ecx
                  73 >zero                          ; jnc .zero
                  F3 0F 5C C5                       ; subss xmm0,xmm5
        zero:     B8 #LEARNING                      ; mov eax,LEARNING
                  2B 42 DF                          ; sub eax,[rdx-MANY-1]
                  66 0F 6E D8                       ; movd xmm3,eax
                  F3 0F 59 D8                       ; mulss xmm3,xmm0
                  0F C6 DB 00                       ; shufps xmm3,xmm3,0
                  F3 0F 59 05 ~FIX                  ; mulss xmm0,[FIX]
                  F3 0F 2D C0                       ; cvtss2si eax,xmm0
                  29 06                             ; sub [rsi],eax
                  29 46 04                          ; sub [rsi+4],eax
                  E8 ~weigh                         ; call weigh
                  F7 D9                             ; neg ecx
                  46 8D 1C 59                       ; lea r11d,[rcx+r11*2]
                  D0 52 F7                          ; rcl byte [rdx-9],1
                  0F 83 ~next_bit                   ; jnc .next_bit
                  8A 42 F7                          ; mov al,[rdx-9]
                  41 88 01                          ; mov [r9],al
                  41 88 02                          ; mov [r10],al
                  AA                                ; stosb
                  41 FF CF                          ; dec r15d
                  0F 85 ~byte                       ; jnz .byte
                  8B 72 E0                          ; mov esi,[rdx-MANY]
        jump:     8B 8C B2 #JUMP                    ; mov ecx,[rdx+rsi*4+JUMP]
                  E3 >stays                         ; jrcxz .stays
                  0F BA F1 10                       ; btr ecx,16
                  48 8B 84 F2 #BEGIN                ; mov rax,[rdx+rsi*8+BEGIN]
                  8B 8C CA #BEGIN                   ; mov ecx,[rdx+rcx*8+BEGIN]
                  9C                                ; pushfq
                  29 C1                             ; sub ecx,eax
                  9D                                ; popfq
                  88 48 FF                          ; mov [rax-1],cl
                  73 >stays                         ; jnc .stays
                  89 48 FC                          ; mov [rax-4],ecx
        stays:    FF CE                             ; dec esi
                  79 >jump                          ; jns .jump
                  48 8B 72 D0                       ; mov rsi,[rdx-STACK0]
                  41 B9 #CONSTANTS                  ; mov r9d,CONSTANTS
                  FD                                ; std
        place:    48 AD                             ; lodsq
                  8B 08                             ; mov ecx,[rax]
                  0F C9                             ; bswap ecx
                  89 CB                             ; mov ebx,ecx
                  C1 EB 0B                          ; shr ebx,11
                  75 >far                           ; jnz .far
                  84 ED                             ; test ch,ch
                  74 >near                          ; jz .near
                  8B 8C 8A #FUNC_STEP               ; mov ecx,[rdx+rcx*4+FUNC-4*256]
                  83 E9 04                          ; sub ecx,4
                  EB >seen                          ; jmp .seen
        near:     41 8D 4C 09 80                    ; lea ecx,[r9+rcx-128]
                  44 39 C9                          ; cmp ecx,r9d
                  76 >far                           ; jbe .far
                  41 89 C9                          ; mov r9d,ecx
        far:      8D 8C 39 #CODEBACK                ; lea ecx,[rdi+rcx-CODE-CODELEN]
        seen:     29 C1                             ; sub ecx,eax
                  89 08                             ; mov [rax],ecx
                  48 39 E6                          ; cmp rsi,rsp
                  73 >place                         ; jae .place
                  FC                                ; cld
                  48 8B 62 D0                       ; mov rsp,[rdx-STACK0]
                  59                                ; pop rcx
                  31 D2                             ; xor edx,edx
                  41 B8 00 80 00 00                 ; mov r8d,8000h
                  FF 15 ~pVirtualFree               ; call [pVirtualFree]
                  FF 64 24 20                       ; jmp [rsp+20h]
        weigh:    0F 57 C0                          ; xorps xmm0,xmm0
                  6A 08                             ; push SETS
                  5B                                ; pop rbx
        set:      41 0F B6 44 1C 3B                 ; movzx eax,byte [r12+rbx+2*N+4-1]
                  0F B6 44 02 EF                    ; movzx eax,byte [rdx+rax-17]
                  88 DC                             ; mov ah,bl
                  C1 E0 07                          ; shl eax,7
                  48 8D B4 02 4E 7F FB FF           ; lea rsi,[rdx+rax-BELOW]
                  6A 70                             ; push 4*N
                  58                                ; pop rax
        four:     0F 5B 8C 02 4E FF FF FF           ; cvtdq2ps xmm1,[rdx+rax-FACE]
                  0F 28 D1                          ; movaps xmm2,xmm1
                  0F 59 D3                          ; mulps xmm2,xmm3
                  0F 58 14 06                       ; addps xmm2,[rsi+rax]
                  0F 29 14 06                       ; movaps [rsi+rax],xmm2
                  0F 59 D1                          ; mulps xmm2,xmm1
                  0F 58 C2                          ; addps xmm0,xmm2
                  83 E8 10                          ; sub eax,16
                  79 >four                          ; jns .four
                  FF CB                             ; dec ebx
                  75 >set                           ; jnz .set
                  C3                                ; ret
        """;

    // What comes behind an opcode, see unpress.asm. Model.cs reads the same lists.
    public static readonly byte[] list0 = [
        0x03, 0x20,  0x04, 0x01,  0x05, 0x04,  0x07, 0x81,  0x4f, 0x80,  0x5f, 0x00,  0x65, 0x20,  0x66, 0x80,  0x68, 0x20,  0x69, 0x24,
        0x6c, 0x21,  0x7f, 0x41,  0x80, 0x21,  0x82, 0x24,  0x83, 0x21,  0x8e, 0x20,  0xa7, 0x00,  0xa8, 0x01,  0xa9, 0x04,  0xbf, 0x08,
        0xc1, 0x21,  0xc3, 0x00,  0xc4, 0xf0,  0xc5, 0xd1,  0xc6, 0x21,  0xc7, 0x24,  0xcc, 0x00,  0xde, 0x20,  0xe5, 0x80,  0xe8, 0x04,
        0xe9, 0x44,  0xeb, 0x41,  0xf3, 0x80,  0xf6, 0x21,  0xff, 0x20];
    public static readonly byte[] list1 = [
        0x37, 0x20,  0x38, 0x82,  0x6f, 0x20,  0x73, 0x02,  0x76, 0x20,  0x77, 0x00,  0x7f, 0x20,  0x8f, 0x44,  0xc1, 0x20,  0xc6, 0x21,
        0xff, 0x20];

    static readonly string[] functions = ["VirtualAlloc", "VirtualFree", "VirtualProtect", "LoadLibraryA", "GetProcAddress"];

    // the numbers in `n` have to be complete, places in the new program are added here
    public static byte[] Write(Dictionary<string, uint> n, byte[] resources, byte[] raw, byte[] stream)
    {
        List<byte> text = [];
        uint Here() => PAGE + (uint)text.Count;
        void Put(params uint[] v) { foreach (uint i in v) text.AddRange(BitConverter.GetBytes(i)); }

        // What Windows itself looks up. In front of a name there should be a guess where in the library the function is. A wrong one does no
        // harm, Windows looks for the name then, so the last two bytes of what stands there have to do. The 0 behind the five places is also
        // the first number of the import table; the empty line that ends the table runs over into the icon, which begins with twelve zeros.
        uint thunks = Here(), imports = thunks + 8 * 5, place = imports + 28, name = place + Math.Max(12, (uint)resources.Length);
        foreach (string f in functions) { n["p" + f] = Here(); Put(name - 2, 0); name += (uint)f.Length + 1; }
        Put(0, 0, 0, name, thunks, 0, 0);
        text.AddRange(resources.Length > 0 ? resources : new byte[12]);
        text.AddRange(Encoding.ASCII.GetBytes(string.Join('\0', functions) + "\0kernel32.dll\0"));

        // the unpacker: first only its length and the places, then its bytes
        uint start = Here();
        var lines = code.Split('\n').Select(l => l.Split(';')[0].Split(' ', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)).ToArray();
        List<byte> Assemble(bool places)
        {
            List<byte> b = [];
            foreach (var line in lines)
            {
                var words = line.AsSpan();
                if (words[0][^1] == ':') { if (places) n[words[0][..^1]] = start + (uint)b.Count; words = words[1..]; }
                if (words[0][0] == '?') { if (n[words[0][1..]] == 0) continue; words = words[1..]; }
                foreach (string w in words)
                {
                    string s = w[1..];
                    uint v = "#'~>=".Contains(w[0]) && (!places || w[0] == '=') ? n[s] : 0, from = start + (uint)b.Count;
                    switch (w[0])
                    {
                        case '#': b.AddRange(BitConverter.GetBytes(v)); break;
                        case '\'': b.Add(Short(v)); break;
                        case '~': b.AddRange(BitConverter.GetBytes(places ? 0 : v - from - 4)); break;
                        case '>': b.Add(places ? (byte)0 : Short(v - from - 1)); break;
                        case '=': b.AddRange(v < 65536 ? [0x66, 0x41, 0xBF, (byte)v, (byte)(v >> 8)] : [0x41, 0xBF, .. BitConverter.GetBytes(v)]); break;
                        default: b.Add(byte.Parse(w, NumberStyles.HexNumber)); break;
                    }
                }
            }
            return b;
        }
        // The memory of the unpacker, seen from rdx: see unpress.asm
        const uint FACE = 50 + 4 * Model.W, BELOW = FACE + (Model.SETS + 1) * 256 * 4 * Model.W, OVER = (BELOW + 8 * Model.N + 63) / 64 * 64 - BELOW;
        n["FIXES"] = OVER + (4u << 32 - (int)n["SHIFT"]) + 64;
        n["AFTER"] = n["FIXES"] + (4 * 32 << 16);
        n["AFTER_TWO"] = n["AFTER"] + Model.TWO;
        n["BEGIN"] = n["AFTER_TWO"] + 0x10000;
        n["JUMP"] = n["BEGIN"] + 8 * Model.MANY;
        n["MARKS"] = n["JUMP"] + 4 * Model.MANY;
        n["FUNC"] = n["MARKS"] + 2 * Model.MANY;
        n["FUNC_STEP"] = n["FUNC"] - 4 * Model.STEP;
        n["MEMORY"] = n["FUNC"] + 4 * 2048 + BELOW;
        uint codeEnd = start + (uint)Assemble(true).Count;
        if ((codeEnd & 0x71) == 0) codeEnd++;
        n["LIST0LEN"] = (uint)list0.Length;
        n["MASK"] = 4;
        n["MASKD"] = codeEnd;
        n["DATABITS"] = codeEnd & 0x71;
        n["FIX"] = codeEnd + 2 * Model.N;
        n["MEND"] = n["FIX"] + 4 + Model.SETS;
        n["RAW"] = n["MEND"] + 4 * (uint)Exe.mend.Count;
        n["STREAM"] = n["RAW"] + (uint)raw.Length;
        uint textEnd = n["STREAM"] + (uint)stream.Length, image = Up(textEnd, PAGE);        // the place for the old program: exactly as it was, only further back
        foreach (string what in new[] { "CODE", "NAMES", "ENTRY" }) n["OLD_" + what] = image + n[what];

        // the header, 512 bytes. Windows reads nothing between "MZ" and byte 60, so the masks for the code stand there, and nothing behind
        // the sections. The masks for the data stand behind the unpacker, where one of these seven bits is set
        uint size = textEnd - PAGE;
        var h = new MemoryStream();
        var w = new BinaryWriter(h);
        void Words(params uint[] v) { foreach (uint i in v) w.Write((ushort)i); }
        void Dwords(params uint[] v) { foreach (uint i in v) w.Write(i); }
        void Section(string name, params uint[] v) { w.Write(Encoding.ASCII.GetBytes(name.PadRight(8, '\0'))); Dwords(v); }
        void Masks(int k, uint between)
        {
            for (int i = 0; i < Model.N; i++) w.Write((ushort)(Model.masks[k * Model.N + i] | 0x80));
            w.Write(between);
            w.Write(Model.looks.AsSpan(k * Model.SETS, Model.SETS));
        }
        Dwords(0x5A4D);
        Masks(0, 72);                                                   // where the new header is
        Dwords(0x4550);
        Words(0x8664, 2, 0, 0, 0, 0, 0, 0, 0xF0, 0x22);                 // for 64 bit Intel and AMD, two sections; can run, may use much memory
        Words(0x20B, 1);
        Dwords(Up(size, FILE), 0, n["IMAGESIZE"], start, PAGE, 0x40000000, 1, PAGE, FILE);
        Words(6, 0, 0, 0, n["WINDOWS"] & 0xffff, n["WINDOWS"] >> 16);   // which Windows it needs, the same as before
        Dwords(0, Up(image + n["IMAGESIZE"], PAGE), FILE, 0);
        Words(n["SUBSYSTEM"], 0x8160);                                  // any address, also above 4 GB; data can not be run as code
        Dwords(n["STACK"], 0, n["STACKNOW"], 0, 0x100000, 0, 0x1000, 0, 0, 16);
        Dwords(0, 0, imports, 40, resources.Length > 0 ? place : 0, (uint)resources.Length);
        w.Write(new byte[9 * 8]);
        Dwords(thunks, 48);
        w.Write(new byte[3 * 8]);
        Section(".text", size, PAGE, Up(size, FILE), FILE, 0, 0, 0, 0x60000020);        // code; read, run
        Section(".bss", n["IMAGESIZE"], image, 0, 0, 0, 0, 0, 0xC0000080);              // empty; read, write
        n["LIST0"] = (uint)h.Length; w.Write([.. list0, .. list1]);
        if (h.Length > FILE) throw new Fail("the header is full");
        w.Write(new byte[FILE - h.Length]);

        text.AddRange(Assemble(false));
        w.Write([.. text]);
        w.Write(new byte[codeEnd - Here()]);
        Masks(1, n["FIXING"]);
        foreach (uint i in Exe.mend) w.Write(i);
        w.Write([.. raw, .. stream]);
        w.Write(new byte[Up((uint)h.Length, FILE) - h.Length]);
        return h.ToArray();
    }
    static byte Short(uint v) => (int)v is >= -128 and < 128 ? (byte)v : throw new Fail("the unpacker does not fit together");
}
