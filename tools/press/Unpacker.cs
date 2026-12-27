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
                  49 83 C4 30                       ; add r12,MASKD-MASK
                  =DATALEN                          ; mov r15,DATALEN
                  E8 ~unpack                        ; call unpack
                  ?RAWLEN 48 8D 35 ~RAW             ; lea rsi,[RAW]
                  ?RAWLEN B9 #RAWLEN                ; mov ecx,RAWLEN
                  ?RAWLEN F3 A4                     ; rep movsb
                  ?RAWLEN =TAILLEN                  ; mov r15,TAILLEN
                  ?RAWLEN E8 ~unpack                ; call unpack
                  48 8D 1D ~OLD_CODE                ; lea rbx,[OLD+CODE]
                  53                                ; push rbx
                  5E                                ; pop rsi
                  B9 #CODELEN                       ; mov ecx,CODELEN
        look:     AC                                ; lodsb
                  3C E8                             ; cmp al,0E8h
                  74 >place                         ; je .place
                  24 C7                             ; and al,0C7h
                  3C 05                             ; cmp al,5
                  75 >no                            ; jne .no
        place:    8B 06                             ; mov eax,[rsi]
                  0F C8                             ; bswap eax
                  2D #PLACES                        ; sub eax,PLACES
                  3D #LIMIT                         ; cmp eax,LIMIT
                  73 >no                            ; jae .no
                  29 F0                             ; sub eax,esi
                  01 D8                             ; add eax,ebx
                  89 06                             ; mov [rsi],eax
                  AD                                ; lodsd
                  83 E9 04                          ; sub ecx,4
        no:       E2 >look                          ; loop .look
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
                  B9 00 D8 00 00                    ; mov ecx,(SETS+1)*256*(N+4)
                  F3 AB                             ; rep stosd
                  48 8D 57 72                       ; lea rdx,[rdi+FACE]
                  0F C8                             ; bswap eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  F7 D8                             ; neg eax
                  AB                                ; stosd
                  5F                                ; pop rdi
                  B8 #DOUBTS                        ; mov eax,DOUBTS
                  66 0F 6E E0                       ; movd xmm4,eax
                  0F 14 E4                          ; unpcklps xmm4,xmm4
                  0F 57 FF                          ; xorps xmm7,xmm7
                  4C 8D 82 CE 00 00 00              ; lea r8,[rdx+OVER]
                  41 B3 10                          ; mov r11b,16
        byte:     8A 5F FF                          ; mov bl,[rdi-1]
                  8A 42 F8                          ; mov al,[rdx-8]
                  48 8D 35 ~LIST0                   ; lea rsi,[LIST0]
                  41 F6 C4 10                       ; test r12b,16
                  75 >data                          ; jnz .data
                  84 C0                             ; test al,al
                  78 >vex                           ; js .vex
                  74 >opcode                        ; jz .opcode
                  A8 20                             ; test al,20h
                  75 >modrm                         ; jnz .modrm
                  FF C8                             ; dec eax
                  EB >done                          ; jmp .done
        data:     89 F8                             ; mov eax,edi
                  24 03                             ; and al,3
                  EB >field                         ; jmp .field
        vex:      A8 40                             ; test al,40h
                  74 >opcode                        ; jz .opcode
                  88 5A FB                          ; mov [rdx-5],bl
                  A8 20                             ; test al,20h
                  74 >single                        ; jz .single
                  80 E3 03                          ; and bl,3
                  8D 43 C0                          ; lea eax,[rbx-40h]
                  EB >done                          ; jmp .done
        single:   24 BF                             ; and al,0BFh
                  EB >done                          ; jmp .done
        opcode:   88 5A F9                          ; mov [rdx-7],bl
                  24 03                             ; and al,3
                  74 >first                         ; jz .first
                  48 8D 35 ~LIST1                   ; lea rsi,[LIST1]
                  3C 03                             ; cmp al,3
                  75 >find                          ; jne .find
                  B3 C6                             ; mov bl,0C6h
        first:    80 FB 40                          ; cmp bl,40h
                  73 >find                          ; jae .find
                  80 E3 07                          ; and bl,7
        find:     66 AD                             ; lodsw
                  38 C3                             ; cmp bl,al
                  77 >find                          ; ja .find
                  88 E0                             ; mov al,ah
                  EB >done                          ; jmp .done
        modrm:    88 5A FA                          ; mov [rdx-6],bl
                  2C 20                             ; sub al,20h
                  80 FB C0                          ; cmp bl,0C0h
                  73 >done                          ; jae .done
                  88 DC                             ; mov ah,bl
                  80 E4 07                          ; and ah,7
                  80 EC 04                          ; sub ah,4
                  75 >nosib                         ; jnz .nosib
                  FF C0                             ; inc eax
        nosib:    00 DB                             ; add bl,bl
                  72 >byte4                         ; jc .byte4
                  78 >byte1                         ; js .byte1
                  FE CC                             ; dec ah
                  75 >done                          ; jnz .done
        byte4:    04 03                             ; add al,3
        byte1:    FF C0                             ; inc eax
        done:     84 C0                             ; test al,al
                  75 >field                         ; jnz .field
                  48 C1 62 F8 18                    ; shl qword [rdx-8],24
        field:    88 42 F8                          ; mov [rdx-8],al
                  0F B7 72 F8                       ; movzx esi,word [rdx-8]
                  4C 8D 8C 32 #AFTER                ; lea r9,[rdx+rsi+AFTER]
                  0F B7 77 FE                       ; movzx esi,word [rdi-2]
                  4C 8D 94 32 #AFTER_TWO            ; lea r10,[rdx+rsi+AFTER+10000h]
                  48 8B 47 F9                       ; mov rax,[rdi-7]
                  41 8A 02                          ; mov al,[r10]
                  48 89 42 F0                       ; mov [rdx-16],rax
                  41 8A 01                          ; mov al,[r9]
                  88 42 F2                          ; mov [rdx-14],al
                  FE 42 F7                          ; inc byte [rdx-9]
        next_bit: 41 F6 C3 10                       ; test r11b,16
                  74 >bit                           ; jz .bit
                  6A 13                             ; push N-1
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
                  89 74 9A 50                       ; mov [rdx+rbx*4+4*N],esi
                  C1 EE 'SHIFT                      ; shr esi,32-BITS
                  41 0F 18 0C B0                    ; prefetcht0 [r8+rsi*4]
                  FF CB                             ; dec ebx
                  79 >guesser                       ; jns .guesser
                  6A 01                             ; push 1
                  41 5B                             ; pop r11
        bit:      6A 13                             ; push N-1
                  5B                                ; pop rbx
                  88 5A EF                          ; mov [rdx-17],bl
        model:    8B 34 9A                          ; mov esi,[rdx+rbx*4]
                  49 8D 34 B0                       ; lea rsi,[r8+rsi*4]
                  48 01 CE                          ; add rsi,rcx
                  80 06 01                          ; add byte [rsi],1
                  80 1E 00                          ; sbb byte [rsi],0
                  48 83 F6 01                       ; xor rsi,1
                  80 06 07                          ; add byte [rsi],7
                  C0 2E 03                          ; shr byte [rsi],3
                  8B 74 9A 50                       ; mov esi,[rdx+rbx*4+4*N]
                  89 F0                             ; mov eax,esi
                  C1 EE 'SHIFT                      ; shr esi,32-BITS
                  44 30 DE                          ; xor sil,r11b
                  89 34 9A                          ; mov [rdx+rbx*4],esi
                  49 8D 34 B0                       ; lea rsi,[r8+rsi*4]
                  66 39 46 02                       ; cmp [rsi+2],ax
                  74 >known                         ; je .known
                  C1 E0 10                          ; shl eax,16
                  89 06                             ; mov [rsi],eax
                  FE 42 EF                          ; inc byte [rdx-17]
        known:    66 0F 6E 06                       ; movd xmm0,[rsi]
                  66 0F 60 C7                       ; punpcklbw xmm0,xmm7
                  66 0F 61 C7                       ; punpcklwd xmm0,xmm7
                  0F 5B C0                          ; cvtdq2ps xmm0,xmm0
                  0F 58 C4                          ; addps xmm0,xmm4
                  66 0F 70 C8 01                    ; pshufd xmm1,xmm0,1
                  66 0F FA C8                       ; psubd xmm1,xmm0
                  66 0F 7E 4C 9A 9E                 ; movd [rdx+rbx*4+16-FACE],xmm1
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
        zero:     0F 28 D8                          ; movaps xmm3,xmm0
                  F3 0F 59 1D ~LEARN                ; mulss xmm3,[LEARN]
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
                  59                                ; pop rcx
                  31 D2                             ; xor edx,edx
                  41 B8 00 80 00 00                 ; mov r8d,8000h
                  FF 15 ~pVirtualFree               ; call [pVirtualFree]
                  FF 64 24 20                       ; jmp [rsp+20h]
        weigh:    0F 57 C0                          ; xorps xmm0,xmm0
                  6A 08                             ; push SETS
                  5B                                ; pop rbx
        set:      41 0F B6 44 1C F7                 ; movzx eax,byte [r12+rbx-SETS-1]
                  0F B6 44 02 EF                    ; movzx eax,byte [rdx+rax-17]
                  88 DC                             ; mov ah,bl
                  6B C0 60                          ; imul eax,eax,4*(N+4)
                  48 8D B4 02 8E 9F FC FF           ; lea rsi,[rdx+rax-BELOW]
                  6A 50                             ; push 4*N
                  58                                ; pop rax
        four:     0F 5B 4C 02 8E                    ; cvtdq2ps xmm1,[rdx+rax-FACE]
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

    // What comes behind an opcode, see unpress.asm: 58 bytes and 14. Model.cs reads the same lists.
    public static readonly byte[] list0 = [
        0x00, 0x80,  0x03, 0x20,  0x04, 0x01,  0x05, 0x04,  0x07, 0x81,  0x57, 0x80,  0x68, 0x20,  0x69, 0x24,  0x6c, 0x21,  0x7f, 0x01,
        0x80, 0x21,  0x82, 0x24,  0x83, 0x21,  0x8e, 0x20,  0xa7, 0x00,  0xb4, 0x01,  0xbf, 0x04,  0xc2, 0x21,  0xc3, 0x00,  0xc4, 0xe0,
        0xc5, 0xc1,  0xc6, 0x21,  0xc7, 0x24,  0xde, 0xc0,  0xe5, 0x80,  0xe9, 0x04,  0xf5, 0x01,  0xf6, 0x21,  0xff, 0x20];
    public static readonly byte[] list1 = [0x6f, 0x20,  0x73, 0x02,  0x7f, 0x20,  0x8f, 0x04,  0xc1, 0x20,  0xc6, 0x21,  0xff, 0x20];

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
        const uint FACE = 18 + 4 * Model.W, BELOW = FACE + (Model.SETS + 1) * 256 * 4 * Model.W, OVER = (BELOW + 8 * Model.N + 63) / 64 * 64 - BELOW;
        n["FIXES"] = OVER + (4u << 32 - (int)n["SHIFT"]);
        n["AFTER"] = n["FIXES"] + (4 * 32 << 16);
        n["AFTER_TWO"] = n["AFTER"] + 0x10000;
        n["MEMORY"] = n["AFTER"] + 0x20000 + BELOW;
        n["RAW"] = start + (uint)Assemble(true).Count;
        n["LIST1"] = n["RAW"] + (uint)raw.Length;
        n["STREAM"] = n["LIST1"] + (uint)list1.Length;
        uint textEnd = n["STREAM"] + (uint)stream.Length, image = Up(textEnd, PAGE);        // the place for the old program: exactly as it was, only further back
        foreach (string what in new[] { "CODE", "NAMES", "ENTRY" }) n["OLD_" + what] = image + n[what];

        // the header, 512 bytes. Windows reads nothing between "MZ" and byte 60, so the first list stands there, and nothing behind the sections
        uint size = textEnd - PAGE;
        var h = new MemoryStream();
        var w = new BinaryWriter(h);
        void Words(params uint[] v) { foreach (uint i in v) w.Write((ushort)i); }
        void Dwords(params uint[] v) { foreach (uint i in v) w.Write(i); }
        void Section(string name, params uint[] v) { w.Write(Encoding.ASCII.GetBytes(name.PadRight(8, '\0'))); Dwords(v); }
        w.Write("MZ"u8);
        n["LIST0"] = (uint)h.Length;
        w.Write(list0);
        Dwords(64, 0x4550);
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
        n["FIX"] = (uint)h.Length; Dwords(n["FIXING"]);
        n["LEARN"] = (uint)h.Length; Dwords(n["LEARNING"]);
        for (int k = 0; k < 2; k++)                                     // the code; the data: their place has bit 4 set, that is how the unpacker tells them apart
        {
            w.Write(Model.looks.AsSpan(k * Model.SETS, Model.SETS));
            if (k == 0) n["MASK"] = (uint)h.Length;
            if ((h.Length >> 4 & 1) != k) throw new Fail("the masks stand at the wrong place");
            for (int i = 0; i < Model.N; i++) w.Write((ushort)(Model.masks[k * Model.N + i] | 0x80));
        }
        if (h.Length > FILE) throw new Fail("the header is full");
        w.Write(new byte[FILE - h.Length]);

        text.AddRange(Assemble(false));
        w.Write([.. text, .. raw, .. list1, .. stream]);
        w.Write(new byte[Up((uint)h.Length, FILE) - h.Length]);
        return h.ToArray();
    }
    static byte Short(uint v) => (int)v is >= -128 and < 128 ? (byte)v : throw new Fail("the unpacker does not fit together");
}
