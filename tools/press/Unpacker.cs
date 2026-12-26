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
        start:   48 83 EC 28                       ; sub rsp,28h                                   ; room that Windows wants to have on the stack
                 48 8D 3D ~OLD_CODE                ; lea rdi,[OLD+CODE]
                 4C 8D 25 ~MASK                    ; lea r12,[MASK]
                 6A 01                             ; push 1
                 5D                                ; pop rbp
                 45 31 ED                          ; xor r13d,r13d
                 45 31 F6                          ; xor r14d,r14d
                 41 BF #CODELEN                    ; mov r15d,CODELEN
                 E8 ~unpack                        ; call unpack
                 ?GAP 48 81 C7 #GAP                ; add rdi,GAP                                   ; on to the data
                 49 83 C4 20                       ; add r12,2*N
                 =DATALEN                          ; mov r15,DATALEN
                 E8 ~unpack                        ; call unpack
                 ?RAWLEN 48 8D 35 ~RAW             ; lea rsi,[RAW]                                 ; a piece that was packed already is only copied
                 ?RAWLEN B9 #RAWLEN                ; mov ecx,RAWLEN
                 ?RAWLEN F3 A4                     ; rep movsb
                 ?RAWLEN =TAILLEN                  ; mov r15,TAILLEN
                 ?RAWLEN E8 ~unpack                ; call unpack
                 48 8D 1D ~OLD_CODE                ; lea rbx,[OLD+CODE]
                 48 89 DE                          ; mov rsi,rbx
                 B9 #CODELEN                       ; mov ecx,CODELEN
        look:    AC                                ; lodsb
                 34 E8                             ; xor al,0E8h
                 3C 01                             ; cmp al,1
                 76 >place                         ; jbe .place                                    ; E8 call, E9 jump
                 24 C7                             ; and al,0C7h
                 3C C5                             ; cmp al,0C5h
                 75 >no                            ; jne .no                                       ; 05 0D 15 .. 3D: a variable, seen from here
        place:   8B 06                             ; mov eax,[rsi]
                 3D #LIMIT                         ; cmp eax,LIMIT
                 73 >no                            ; jae .no                                       ; not a place inside the program
                 29 F0                             ; sub eax,esi
                 01 D8                             ; add eax,ebx
                 89 06                             ; mov [rsi],eax
        no:      E2 >look                          ; loop .look
        ptr:     ?MARK 83 7E 04 'MARK              ; cmp dword [rsi+4],MARK
                 ?MARK 75 >none                    ; jne .none
                 ?MARK 8B 06                       ; mov eax,[rsi]
                 ?MARK 48 01 D8                    ; add rax,rbx
                 ?MARK 48 89 06                    ; mov [rsi],rax
        none:    ?MARK 48 AD                       ; lodsq
                 ?MARK 48 39 FE                    ; cmp rsi,rdi
                 ?MARK 72 >ptr                     ; jb .ptr
                 48 8D 35 ~OLD_NAMES               ; lea rsi,[OLD+NAMES]                           ; the functions the program calls: the name of a library, the names of the functions,
                 48 8D BB #IATPLACE_CODE           ; lea rdi,[rbx+IATPLACE-CODE]                   ; an empty name, the next library .. and two empty names at the end
        dll:     48 89 F1                          ; mov rcx,rsi
                 FF 15 ~pLoadLibraryA              ; call [pLoadLibraryA]
                 48 95                             ; xchg rbp,rax
        over:    AC                                ; lodsb                                         ; over the name, which is wiped: this memory has to be empty when the program starts
                 C6 46 FF 00                       ; mov byte [rsi-1],0
                 84 C0                             ; test al,al
                 75 >over                          ; jnz .over
                 38 06                             ; cmp [rsi],al
                 74 >last                          ; je .last
                 48 89 F2                          ; mov rdx,rsi
                 48 89 E9                          ; mov rcx,rbp
                 FF 15 ~pGetProcAddress            ; call [pGetProcAddress]
                 48 AB                             ; stosq
                 EB >over                          ; jmp .over
        last:    48 AF                             ; scasq                                         ; there is an empty place between two libraries
                 48 FF C6                          ; inc rsi
                 38 06                             ; cmp [rsi],al
                 75 >dll                           ; jne .dll
                 48 89 D9                          ; mov rcx,rbx                                   ; from now on the code may be run and not be written
                 BA #CODELEN                       ; mov edx,CODELEN
                 6A 20                             ; push 20h
                 41 58                             ; pop r8
                 4C 8D 4C 24 20                    ; lea r9,[rsp+20h]
                 FF 15 ~pVirtualProtect            ; call [pVirtualProtect]
                 48 83 C4 28                       ; add rsp,28h
                 E9 ~OLD_ENTRY                     ; jmp OLD+ENTRY
        unpack:  8F 44 24 20                       ; pop qword [rsp+20h]
                 31 C9                             ; xor ecx,ecx
                 BA #MEMORY                        ; mov edx,BELOW + (4 << BITS)
                 41 B8 00 30 00 00                 ; mov r8d,3000h
                 6A 04                             ; push 4
                 41 59                             ; pop r9
                 FF 15 ~pVirtualAlloc              ; call [pVirtualAlloc]
                 50                                ; push rax
                 57                                ; push rdi
                 48 97                             ; xchg rdi,rax
                 B8 #WEIGHT                        ; mov eax,WEIGHT
                 B9 00 64 00 00                    ; mov ecx,(SETS+1)*256*(N+4)
                 F3 AB                             ; rep stosd
                 0F C8                             ; bswap eax                                     ; four more guessers that always say the same: one that it is a one, three that
                 AB                                ; stosd                                         ; it is a zero, each a third as loud. The packer has chosen the last digits of
                 C1 C0 08                          ; rol eax,8                                     ; the weight so that its bytes in another order are these numbers.
                 AB AB AB                          ; times 3 stosd
                 48 8D 97 90 00 00 00              ; lea rdx,[rdi+8*N+16]                          ; next come what the others say, where they looked, and what they look at
                 5F                                ; pop rdi
                 D9 05 ~DOUBT                      ; fld dword [DOUBT]
                 0F 28 3D ~RATE                    ; movaps xmm7,[RATE]
                 B8 00 00 80 3F                    ; mov eax,3F800000h                             ; 1.0
                 66 0F 6E E8                       ; movd xmm5,eax
                 66 0F 70 ED 00                    ; pshufd xmm5,xmm5,0
                 0F 5B F5                          ; cvtdq2ps xmm6,xmm5                            ; the bits of 1.0, read as a whole number: 127 * 2^23
        byte:    8A 5F FF                          ; mov bl,[rdi-1]
                 8A 42 F8                          ; mov al,[rdx-8]
                 48 8D 35 ~LIST0                   ; lea rsi,[LIST0]
                 41 F6 C4 20                       ; test r12b,2*N
                 75 >data                          ; jnz .data
                 84 C0                             ; test al,al
                 78 >vex                           ; js .vex
                 74 >opcode                        ; jz .opcode
                 A8 20                             ; test al,20h
                 75 >modrm                         ; jnz .modrm
                 FF C8                             ; dec eax                                       ; one byte less to come
                 EB >done                          ; jmp .done
        data:    89 F8                             ; mov eax,edi
                 24 03                             ; and al,3
                 EB >field                         ; jmp .field
        vex:     A8 40                             ; test al,40h
                 74 >opcode                        ; jz .opcode
                 88 5A FB                          ; mov [rdx-5],bl
                 A8 20                             ; test al,20h
                 74 >single                        ; jz .single
                 80 E3 03                          ; and bl,3                                      ; the first of two bytes says which list
                 8D 43 C0                          ; lea eax,[rbx-40h]
                 EB >done                          ; jmp .done
        single:  24 BF                             ; and al,0BFh
                 EB >done                          ; jmp .done
        opcode:  88 5A F9                          ; mov [rdx-7],bl
                 24 03                             ; and al,3
                 74 >first                         ; jz .first
                 48 83 C6 3C                       ; add rsi,LIST1-LIST0
                 3C 03                             ; cmp al,3
                 75 >find                          ; jne .find
                 48 83 C6 12                       ; add rsi,LIST3-LIST1
                 EB >find                          ; jmp .find
        first:   80 FB 40                          ; cmp bl,40h
                 73 >find                          ; jae .find
                 80 E3 07                          ; and bl,7
        find:    66 AD                             ; lodsw
                 38 C3                             ; cmp bl,al
                 77 >find                          ; ja .find
                 88 E0                             ; mov al,ah
                 EB >done                          ; jmp .done
        modrm:   88 5A FA                          ; mov [rdx-6],bl
                 2C 20                             ; sub al,20h
                 80 FB C0                          ; cmp bl,0C0h
                 73 >done                          ; jae .done                                     ; only registers
                 88 DC                             ; mov ah,bl
                 80 E4 07                          ; and ah,7
                 80 EC 04                          ; sub ah,4
                 75 >nosib                         ; jnz .nosib
                 FF C0                             ; inc eax
        nosib:   00 DB                             ; add bl,bl
                 72 >byte4                         ; jc .byte4                                     ; four bytes of distance
                 78 >byte1                         ; js .byte1
                 FE CC                             ; dec ah
                 75 >done                          ; jnz .done
        byte4:   04 03                             ; add al,3
        byte1:   FF C0                             ; inc eax
        done:    84 C0                             ; test al,al
                 75 >field                         ; jnz .field
                 48 C1 62 F8 18                    ; shl qword [rdx-8],24                          ; the next instruction
        field:   88 42 F8                          ; mov [rdx-8],al
                 FE 07                             ; inc byte [rdi]                                ; a one in front of the bits shows when all eight are there
        bit:     48 8B 47 F9                       ; mov rax,[rdi-7]
                 48 89 42 F0                       ; mov [rdx-16],rax
                 6A 0F                             ; push N-1
                 5B                                ; pop rbx
        model:   41 0F B7 04 5C                    ; movzx eax,word [r12+rbx*2]
                 89 C6                             ; mov esi,eax                                   ; every mask is its own start, so no two guessers share a memory
                 49 89 D0                          ; mov r8,rdx
                 EB >next                          ; jmp .next
        mix:     41 32 30                          ; xor sil,[r8]
                 69 F6 #PRIME                      ; imul esi,esi,PRIME
        next:    49 FF C8                          ; dec r8
                 66 01 C0                          ; add ax,ax
                 72 >mix                           ; jc .mix                                       ; this byte counts
                 75 >next                          ; jnz .next
                 C1 EE 'SHIFT                      ; shr esi,32-BITS
                 40 32 37                          ; xor sil,[rdi]                                 ; what is known of this byte: only the last step, so all of it lies close together
                 8B 44 9A B0                       ; mov eax,[rdx+rbx*4-4*N-16]                    ; where it looked for the bit before
                 89 74 9A B0                       ; mov [rdx+rbx*4-4*N-16],esi
                 8D 04 41                          ; lea eax,[rcx+rax*2]                           ; rcx = that bit
                 66 FF 04 42                       ; inc word [rdx+rax*2]                          ; seen once more,
                 34 01                             ; xor al,1
                 66 83 04 42 03                    ; add word [rdx+rax*2],3                        ; and what it saw of the other kind counts only a quarter from now on
                 66 C1 2C 42 02                    ; shr word [rdx+rax*2],2
                 D9 C0                             ; fld st0
                 DE 44 B2 02                       ; fiadd word [rdx+rsi*4+2]                      ; ones
                 D9 C1                             ; fld st1
                 DE 04 B2                          ; fiadd word [rdx+rsi*4]                        ; zeros
                 DE F9                             ; fdivp
                 D9 9C 9A 70 FF FF FF              ; fstp dword [rdx+rbx*4-8*N-16]
                 FF CB                             ; dec ebx
                 79 >model                         ; jns .model
                 0F 57 DB                          ; xorps xmm3,xmm3
                 E8 ~weigh                         ; call weigh                                    ; xmm0 = sum of weight * logarithm of the odds
                 F2 0F 7C C0                       ; haddps xmm0,xmm0
                 F2 0F 7C C0                       ; haddps xmm0,xmm0
                 0F 58 C6                          ; addps xmm0,xmm6
                 66 0F 5B C0                       ; cvtps2dq xmm0,xmm0                            ; and back: the odds that the next bit is a one
                 0F 28 C8                          ; movaps xmm1,xmm0
                 0F 58 CD                          ; addps xmm1,xmm5
                 0F 5E C1                          ; divps xmm0,xmm1                               ; the probability
                 EB >full                          ; jmp .full
        read:    44 0F A3 35 ~STREAM               ; bt [STREAM],r14d
                 45 11 ED                          ; adc r13d,r13d
                 41 FF C6                          ; inc r14d
                 01 ED                             ; add ebp,ebp
        full:    85 ED                             ; test ebp,ebp
                 79 >read                          ; jns .read
                 F3 48 0F 2A CD                    ; cvtsi2ss xmm1,rbp
                 F3 0F 59 C8                       ; mulss xmm1,xmm0
                 F3 48 0F 2C C1                    ; cvttss2si rax,xmm1                            ; the range is cut in two parts, as large as they are likely
                 ?CLAMP 89 C6                      ; mov esi,eax
                 ?CLAMP C1 EE 14                   ; shr esi,20
                 ?CLAMP 29 F0                      ; sub eax,esi
                 ?CLAMP FF C0                      ; inc eax                                       ; however sure we are, both parts are at least 1
                 95                                ; xchg eax,ebp
                 41 39 ED                          ; cmp r13d,ebp
                 72 >one                           ; jb .one
                 41 29 ED                          ; sub r13d,ebp
                 29 E8                             ; sub eax,ebp
                 95                                ; xchg eax,ebp
        one:     19 C9                             ; sbb ecx,ecx                                   ; -1 = one, 0 = zero
                 73 >zero                          ; jnc .zero
                 0F 5C C5                          ; subps xmm0,xmm5
        zero:    0F 59 C7                          ; mulps xmm0,xmm7                               ; how wrong was the guess?
                 0F 28 D8                          ; movaps xmm3,xmm0
                 E8 ~weigh                         ; call weigh
                 F7 D9                             ; neg ecx
                 D0 17                             ; rcl byte [rdi],1
                 0F 83 ~bit                        ; jnc .bit
                 48 FF C7                          ; inc rdi
                 41 FF CF                          ; dec r15d
                 0F 85 ~byte                       ; jnz .byte
                 DD D8                             ; fstp st0
                 59                                ; pop rcx
                 31 D2                             ; xor edx,edx
                 41 B8 00 80 00 00                 ; mov r8d,8000h
                 FF 15 ~pVirtualFree               ; call [pVirtualFree]
                 FF 64 24 20                       ; jmp [rsp+20h]
        weigh:   0F 57 C0                          ; xorps xmm0,xmm0
                 6A 04                             ; push SETS
                 5B                                ; pop rbx
        set:     0F B6 44 1A F4                    ; movzx eax,byte [rdx+rbx-12]                   ; the two bytes before, this one, field
                 88 DC                             ; mov ah,bl
                 6B C0 50                          ; imul eax,eax,4*(N+4)
                 48 8D B4 02 60 6F FE FF           ; lea rsi,[rdx+rax-BELOW]
                 6A 50                             ; push 4*(N+4)
                 58                                ; pop rax
        four:    0F 5B 8C 10 50 FF FF FF           ; cvtdq2ps xmm1,[rdx+rax-8*N-48]                ; the bits of a float, read as a whole number, are nearly its logarithm
                 0F 5C CE                          ; subps xmm1,xmm6
                 0F 28 D1                          ; movaps xmm2,xmm1
                 0F 59 D3                          ; mulps xmm2,xmm3
                 0F 58 54 06 F0                    ; addps xmm2,[rsi+rax-16]
                 0F 29 54 06 F0                    ; movaps [rsi+rax-16],xmm2
                 0F 59 D1                          ; mulps xmm2,xmm1
                 0F 58 C2                          ; addps xmm0,xmm2
                 83 E8 10                          ; sub eax,16
                 75 >four                          ; jnz .four
                 FF CB                             ; dec ebx
                 75 >set                           ; jnz .set
                 C3                                ; ret
        """;

    // What comes behind an opcode, see unpress.asm. Model.cs reads the same lists.
    public static readonly byte[] list0 = [
        0x03, 0x20,  0x04, 0x01,  0x05, 0x04,  0x07, 0x81,  0x4f, 0x80,  0x62, 0x00,  0x68, 0x20,  0x69, 0x24,  0x6b, 0x21,  0x7f, 0x01,
        0x80, 0x21,  0x81, 0x24,  0x83, 0x21,  0x8f, 0x20,  0xa7, 0x00,  0xa8, 0x01,  0xb7, 0x00,  0xbf, 0x04,  0xc1, 0x21,  0xc3, 0x00,
        0xc4, 0xe0,  0xc5, 0xc1,  0xc6, 0x21,  0xc7, 0x24,  0xcf, 0x00,  0xdf, 0x20,  0xe9, 0x04,  0xf5, 0x01,  0xf6, 0x21,  0xff, 0x20];
    public static readonly byte[] list1 = [0x6f, 0x20,  0x73, 0x21,  0x76, 0x20,  0x77, 0x00,  0x7f, 0x20,  0x8f, 0x04,  0xc1, 0x20,  0xc6, 0x21,  0xff, 0x20];
    public static readonly byte[] list3 = [0xff, 0x21];

    static readonly string[] functions = ["VirtualAlloc", "VirtualFree", "VirtualProtect", "LoadLibraryA", "GetProcAddress"];

    // the numbers in `n` have to be complete, places in the new program are added here
    public static byte[] Write(Dictionary<string, uint> n, byte[] masks, byte[] resources, byte[] raw, byte[] stream)
    {
        List<byte> text = [.. resources];
        void Align(int a) { while (text.Count % a != 0) text.Add(0); }
        uint Here() => PAGE + (uint)text.Count;
        void Put(params uint[] v) { foreach (uint i in v) text.AddRange(BitConverter.GetBytes(i)); }

        // What Windows itself looks up. In front of every name there should be a guess where in the library the function is. A wrong
        // one does no harm, Windows looks for the name then, so the last two bytes of what stands before it have to do.
        Align(8);
        uint thunks = Here(), name = thunks + 8 * 6 + 40;
        foreach (string f in functions) { n["p" + f] = Here(); Put(name - 2, 0); name += (uint)f.Length + 1; }
        Put(0, 0);
        uint imports = Here();
        Put(0, 0, 0, name, thunks, 0, 0, 0, 0, 0);
        text.AddRange(Encoding.ASCII.GetBytes(string.Join('\0', functions) + "\0kernel32.dll\0"));
        Align(16);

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
        n["MASK"] = 0;
        n["RAW"] = start + (uint)Assemble(true).Count;
        n["STREAM"] = n["RAW"] + (uint)raw.Length;
        uint textEnd = n["STREAM"] + (uint)stream.Length, image = Up(textEnd, PAGE);        // the place for the old program: exactly as it was, only further back
        foreach (string place in new[] { "CODE", "NAMES", "ENTRY" }) n["OLD_" + place] = image + n[place];

        // the header, 512 bytes. Windows reads nothing between "MZ" and byte 60, so the masks stand there
        uint size = textEnd - PAGE;
        var h = new MemoryStream();
        var w = new BinaryWriter(h);
        void Words(params uint[] v) { foreach (uint i in v) w.Write((ushort)i); }
        void Dwords(params uint[] v) { foreach (uint i in v) w.Write(i); }
        void Section(string name, params uint[] v) { w.Write(Encoding.ASCII.GetBytes(name.PadRight(8, '\0'))); Dwords(v); }
        w.Write(masks);
        Dwords(0x4550);
        Words(0x8664, 2, 0, 0, 0, 0, 0, 0, 0xF0, 0x22);                 // for 64 bit Intel and AMD, two sections; can run, may use much memory
        Words(0x20B, 1);
        Dwords(Up(size, FILE), 0, n["IMAGESIZE"], start, PAGE, 0x40000000, 1, PAGE, FILE);
        Words(6, 0, 0, 0, n["WINDOWS"] & 0xffff, n["WINDOWS"] >> 16);   // which Windows it needs, the same as before
        Dwords(0, Up(image + n["IMAGESIZE"], PAGE), FILE, 0);
        Words(n["SUBSYSTEM"], 0x8160);                                  // any address, also above 4 GB; data can not be run as code
        Dwords(n["STACK"], 0, n["STACKNOW"], 0, 0x100000, 0, 0x1000, 0, 0, 16);
        Dwords(0, 0, imports, 40, resources.Length > 0 ? PAGE : 0, (uint)resources.Length);
        w.Write(new byte[9 * 8]);
        Dwords(thunks, 48);
        w.Write(new byte[3 * 8]);
        Section(".text", size, PAGE, Up(size, FILE), FILE, 0, 0, 0, 0x60000020);        // code; read, run
        Section(".bss", n["IMAGESIZE"], image, 0, 0, 0, 0, 0, 0xC0000080);              // empty; read, write
        n["DOUBT"] = (uint)h.Length;
        Dwords(n["DOUBTS"]);
        while (h.Length % 16 != 0) w.Write((byte)0);
        n["RATE"] = (uint)h.Length;
        Dwords(n["LEARN"], n["LEARN"], n["LEARN"], n["LEARN"]);
        n["LIST0"] = (uint)h.Length;
        w.Write(list0); w.Write(list1); w.Write(list3);
        if (h.Length > FILE) throw new Fail("the header is full");
        w.Write(new byte[FILE - h.Length]);

        text.AddRange(Assemble(false));
        w.Write([.. text, .. raw, .. stream]);
        w.Write(new byte[Up((uint)h.Length, FILE) - h.Length]);
        return h.ToArray();
    }
    static byte Short(uint v) => (int)v is >= -128 and < 128 ? (byte)v : throw new Fail("the unpacker does not fit together");
}
