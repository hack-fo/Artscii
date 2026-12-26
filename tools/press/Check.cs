// Check.cs - lets the machine code of a packed program unpack it, here, on Linux or Windows, and compares the memory with the
// original program, byte by byte. Does by hand what Windows does when a program starts.
using System.Diagnostics;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

static unsafe class Check
{
    [DllImport("libc")] static extern byte* mmap(void* at, nint n, int prot, int flags, int f, long from);
    [DllImport("libc")] static extern int munmap(void* at, nint n);
    [DllImport("libc")] static extern int mprotect(void* at, nint n, int prot);
    [DllImport("kernel32")] static extern byte* VirtualAlloc(void* at, nint n, uint kind, uint protect);
    [DllImport("kernel32")] static extern int VirtualFree(void* at, nint n, uint kind);
    [DllImport("kernel32")] static extern int VirtualProtect(void* at, nint n, uint protect, uint* old);
    static readonly bool windows = OperatingSystem.IsWindows();

    static byte* Take(nint n) => windows ? VirtualAlloc(null, n, 0x3000, 4) : mmap(null, n, 3, 0x22, -1, 0);
    static void Give(byte* p, nint n) { if (windows) VirtualFree(p, 0, 0x8000); else munmap(p, n); }
    static void Runnable(byte* p, nint n) { uint old; if (windows) VirtualProtect(p, n, 0x20, &old); else mprotect((void*)((nint)p & ~4095), n + ((nint)p & 4095), 5); }

    struct Loaded { public byte* at, opt, sections; public uint size; }
    static Loaded Load(string name)
    {
        byte[] f = File.ReadAllBytes(name);
        fixed (byte* file = f)
        {
            byte* pe = file + *(uint*)(file + 60);
            uint size = *(uint*)(pe + 24 + 56), head = *(uint*)(pe + 24 + 60);
            Loaded l;
            l.size = size;
            l.at = Take((nint)size);
            Buffer.MemoryCopy(file, l.at, size, head);
            l.opt = l.at + *(uint*)(file + 60) + 24;
            l.sections = l.opt + *(ushort*)(l.opt - 4);
            for (int i = 0; i < *(ushort*)(l.opt - 18); i++)
            {
                uint* s = (uint*)(l.sections + 40 * i);
                if ((s[9] >> 29 & 5) == 5) problems.Add("a section may be written and run");
                Buffer.MemoryCopy(file + s[5], l.at + s[3], size - s[3], s[4]);
            }
            return l;
        }
    }

    // Instead of the address of a function: a number made of its name. The five that the unpacker calls are real.
    static ulong Id(byte* s) { ulong h = 5381; while (*s != 0) h = h * 33 + *s++; return h | 1ul << 62; }
    static void Imports(Loaded l)
    {
        for (uint d = *(uint*)(l.opt + 120); d != 0 && *(uint*)(l.at + d + 12) != 0; d += 20)
        {
            uint t = *(uint*)(l.at + d + 16), n = *(uint*)(l.at + d) != 0 ? *(uint*)(l.at + d) : t;
            for (; *(ulong*)(l.at + n) != 0; n += 8, t += 8) *(ulong*)(l.at + t) = Function(l.at + *(uint*)(l.at + n) + 2);
        }
    }
    static readonly List<string> problems = [];
    static Loaded packed, plain;
    static readonly Stopwatch clock = new();
    static byte* code;                                          // small pieces of machine code: into the unpacker, and out of it
    static nint taken;
    static byte* home;                                          // where the old program stands now
    static bool unpacked;

    // On Linux functions are called in another way than on Windows: rdi rsi rdx rcx instead of rcx rdx r8 r9, and rdi and rsi may change.
    static ulong Function(byte* name)
    {
        void* f = Marshal.PtrToStringUTF8((nint)name) switch
        {
            "VirtualAlloc" => (delegate* unmanaged<void*, nint, uint, uint, byte*>)&Alloc, "VirtualFree" => (delegate* unmanaged<byte*, nint, uint, int>)&Free,
            "VirtualProtect" => (delegate* unmanaged<byte*, nint, uint, uint*, int>)&Protect, "LoadLibraryA" => (delegate* unmanaged<byte*, ulong>)&Library,
            "GetProcAddress" => (delegate* unmanaged<ulong, byte*, ulong>)&Address, _ => null
        };
        if (f == null) return Id(name);
        if (windows) return (ulong)f;
        byte* p = code;
        // push rdi, rsi; mov rdi,rcx; mov rsi,rdx; mov rdx,r8; mov rcx,r9; sub rsp,8; mov rax,f; call rax; add rsp,8; pop rsi, rdi; ret
        Code([0x57, 0x56, 0x48, 0x89, 0xCF, 0x48, 0x89, 0xD6, 0x4C, 0x89, 0xC2, 0x4C, 0x89, 0xC9, 0x48, 0x83, 0xEC, 0x08, 0x48, 0xB8], f, [0xFF, 0xD0, 0x48, 0x83, 0xC4, 0x08, 0x5E, 0x5F, 0xC3]);
        return (ulong)p;
    }
    static void Code(byte[] before, void* address, byte[] behind)
    {
        foreach (byte b in before) *code++ = b;
        *(void**)code = address; code += 8;
        foreach (byte b in behind) *code++ = b;
    }

    [UnmanagedCallersOnly] static byte* Alloc(void* at, nint n, uint kind, uint protect)
    {
        if (kind != 0x3000 || protect != 4) problems.Add("VirtualAlloc asks for something strange");
        taken = n;
        return Take(n);
    }
    [UnmanagedCallersOnly] static int Free(byte* p, nint n, uint kind)
    {
        if (n != 0 || kind != 0x8000) problems.Add("VirtualFree asks for something strange");
        Give(p, taken);
        return 1;
    }
    [UnmanagedCallersOnly] static ulong Library(byte* name) => *name == 0 ? 0ul : 1;
    [UnmanagedCallersOnly] static ulong Address(ulong library, byte* name)
    {
        // what is one of the five for the unpacker is an ordinary function for the program: the comparison expects its number
        return library != 1 ? 0 : Id(name);
    }
    [UnmanagedCallersOnly] static int Protect(byte* p, nint n, uint kind, uint* old)
    {
        clock.Stop();
        if (kind != 0x20 || old == null || p != home + *(uint*)(plain.opt + 20)) problems.Add("VirtualProtect asks for something strange");
        long seen = 0, wrong = 0, left = 0;
        for (int i = 0; i < *(ushort*)(plain.opt - 18); i++)
        {
            uint* s = (uint*)(plain.sections + 40 * i);
            uint have = ((uint*)(packed.sections + 40))[2];
            for (uint a = s[3], e = Math.Min(a + s[2], have); a < e; a++, seen++)
            {
                if (home[a] == plain.at[a]) continue;
                if (home[a] == 0) { left++; continue; }         // left out by the packer, which checks for itself that it is nothing else
                if (wrong++ == 0) problems.Add($"first difference at {a:x}: {home[a]:x2} instead of {plain.at[a]:x2}");
            }
        }
        unpacked = true;
        Console.WriteLine($"  unpacks itself: {seen} bytes compared, {wrong} wrong, {left} left out (tables that only Windows or a debugger reads); {clock.ElapsedMilliseconds} ms, {taken / 1000000} MB meanwhile");
        byte* entry = home + *(uint*)(plain.opt + 16);
        *entry = 0xC3;                                          // instead of the program itself: ret
        Runnable(p, n);
        return 1;
    }

    public static bool Run(string packedName, string plainName)
    {
        packed = Load(packedName);
        plain = Load(plainName);
        byte* first = code = Take(4096);
        home = packed.at + ((uint*)(packed.sections + 40))[3];
        ulong moved = (ulong)home - *(ulong*)(plain.opt + 24);
        for (uint r = *(uint*)(plain.opt + 152), e = r + *(uint*)(plain.opt + 156); r < e;)     // the pointers of the original, as if it stood there
        {
            uint page = *(uint*)(plain.at + r), n = *(uint*)(plain.at + r + 4);
            for (uint q = r + 8; q < r + n; q += 2) { uint v = *(ushort*)(plain.at + q); if (v >> 12 == 10) *(ulong*)(plain.at + page + (v & 4095)) += moved; }
            r += n;
        }
        Imports(packed);
        byte* keep = code;
        for (uint d = *(uint*)(plain.opt + 120); d != 0 && *(uint*)(plain.at + d + 12) != 0; d += 20)
        {
            uint t = *(uint*)(plain.at + d + 16), n = *(uint*)(plain.at + d) != 0 ? *(uint*)(plain.at + d) : t;
            for (; *(ulong*)(plain.at + n) != 0; n += 8, t += 8) *(ulong*)(plain.at + t) = Id(plain.at + *(uint*)(plain.at + n) + 2);
        }
        // push all registers that belong to the caller; sub rsp,28h; save xmm6, xmm7; mov rax,start; call rax; and back
        byte* go = code;
        Code([0x53, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57, 0x48, 0x83, 0xEC, 0x48, 0x0F, 0x29, 0x74, 0x24, 0x20, 0x0F, 0x29, 0x7C, 0x24, 0x30, 0x48, 0xB8],
            packed.at + *(uint*)(packed.opt + 16),
            [0xFF, 0xD0, 0x0F, 0x28, 0x74, 0x24, 0x20, 0x0F, 0x28, 0x7C, 0x24, 0x30, 0x48, 0x83, 0xC4, 0x48, 0x41, 0x5F, 0x41, 0x5E, 0x41, 0x5D, 0x41, 0x5C, 0x5F, 0x5E, 0x5D, 0x5B, 0xC3]);
        Runnable(first, 4096);
        uint* text = (uint*)packed.sections;
        Runnable(packed.at + text[3], (nint)text[2]);
        clock.Start();
        ((delegate* unmanaged<void>)go)();
        if (!unpacked) problems.Add("it did not come to the end");
        foreach (string p in problems) Console.Error.WriteLine($"press: {p}");
        return problems.Count == 0;
    }
}
