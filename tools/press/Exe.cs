// Exe.cs - the program that is to be packed, as it stands in memory, and what is done to it so that it packs well.
using System.Runtime.InteropServices;
using System.Text;

static unsafe class Exe
{
    public static byte* image, opt, sect;                       // the program as it stands in memory; its header; its sections
    public static uint size, sects;
#pragma warning disable CS0649
    public struct Dir { public uint at, size; }
    public static readonly Dir[] dir = new Dir[16];             // Windows' name for these: data directories
    public const int EXPORTS = 0, IMPORTS = 1, RESOURCES = 2, UNWIND = 3, POINTERS = 5, DEBUG = 6;

    // What has to be packed, and in which pieces: code, data, perhaps something that is packed already, the rest of the data.
    public static uint code, codeEnd, data, dataEnd, raw, rawEnd, end, constants, mark;         // mark 0: no pointers

    static ushort U16(byte* p) => *(ushort*)p;
    static uint U32(byte* p) => *(uint*)p;
    static ulong U64(byte* p) => *(ulong*)p;
    static byte* At(uint r) => r < size ? image + r : throw new Fail("a table points out of the program");
    static string Text(uint r) => Marshal.PtrToStringUTF8((nint)At(r))!;
    static void Wipe(uint at, long n) { if (at + n <= size) new Span<byte>(image + at, (int)n).Clear(); }

    public static void Read(string name)
    {
        byte[] f = File.ReadAllBytes(name);
        byte* file = (byte*)NativeMemory.AllocZeroed((nuint)f.Length + 1024), pe;
        Marshal.Copy(f, 0, (nint)file, f.Length);
        if (f.Length < 512 || U16(file) != 0x5a4d || U32(file + 60) > f.Length - 256 || U32(pe = file + U32(file + 60)) != 0x4550) throw new Fail($"{name} is no Windows program");
        opt = pe + 24;
        if (U16(pe + 4) != 0x8664 || U16(opt) != 0x20b) throw new Fail("only for programs of 64-bit Windows");
        if ((U16(pe + 22) & 0x2000) != 0) throw new Fail("this is a library, not a program");
        if ((U16(pe + 22) & 1) != 0) throw new Fail("this program can only stand at one place; build it with its list of pointers");
        size = U32(opt + 56);
        image = (byte*)NativeMemory.AllocZeroed(size + 4096);
        sect = opt + U16(pe + 20);
        sects = U16(pe + 6);
        for (uint i = 0; i < sects; i++)
        {
            byte* s = sect + 40 * i;
            uint room = U32(s + 8), at = U32(s + 12), n = Math.Min(U32(s + 16), room);
            if (U32(s + 20) + (ulong)n > (ulong)f.Length || at + (ulong)n > size) throw new Fail($"{name} is damaged");
            Buffer.MemoryCopy(file + U32(s + 20), image + at, n, n);
            if ((U32(s + 36) & 0x20000000) != 0) { if (code != 0) throw new Fail("two sections with code: not made for that"); code = at; codeEnd = at + room; }
            else if (code == 0) throw new Fail("code has to come first");
            else if (data == 0) data = at;
        }
        if (data == 0) throw new Fail("no data");
        for (int i = 0; i < 16 && i < U32(opt + 108); i++) dir[i] = ((Dir*)(opt + 112))[i];
        foreach (var (i, what) in new[] { (EXPORTS, "exports"), (9, "thread variables"), (10, "a load configuration"), (13, "delayed imports"), (14, "the .NET runtime") })
            if (dir[i].size != 0) throw new Fail($"a program with {what}: not made for that");
        ReadImports();
        ReadPointers();
        TakeOut();
        end = iatEnd;
        for (uint i = 0; i < sects; i++)
        {
            uint at = U32(sect + 40 * i + 12), n = U32(sect + 40 * i + 8);
            if (at != dir[RESOURCES].at && at != dir[POINTERS].at && at + n > end) end = at + n;
        }
        while (codeEnd > code && image[codeEnd - 1] == 0) codeEnd--;
        for (dataEnd = size; dataEnd > data && image[dataEnd - 1] == 0;) dataEnd--;
        codeEnd = codeEnd + 7 & ~7u;                            // the search for pointers starts right behind the code
        dataEnd = dataEnd + 7 & ~7u;
        WriteNames();
        if (dataEnd > end) end = dataEnd;
        end = end + 7 & ~7u;
        MarkPointers();
    }

    // ---- the functions it calls. Their names become a list behind the data and are packed with it: a library, its functions,
    // an empty name, the next library .. The unpacker looks them up and wipes the list, for that memory has to be empty at the start.
    record Dll(string name, uint thunks, List<string> functions);
    static readonly List<Dll> dlls = [];
    public static uint iat = ~0u, iatEnd, names;                // where the addresses have to stand, where the list is
    public static int functions;

    static void ReadImports()
    {
        for (uint d = dir[IMPORTS].at; d != 0 && U32(At(d + 12)) != 0; d += 20)
        {
            var l = new Dll(Text(U32(image + d + 12)), U32(image + d + 16), []);
            Wipe(U32(image + d + 12), l.name.Length + 1);
            uint list = U32(image + d) != 0 ? U32(image + d) : l.thunks, k = 0;
            for (; ; k += 8)
            {
                ulong v = U64(At(list + k));
                Wipe(list + k, 8); Wipe(l.thunks + k, 8);
                if (v == 0) break;
                if (v >> 63 != 0) throw new Fail("a function without a name: not made for that");
                l.functions.Add(Text((uint)v + 2));
                Wipe((uint)v, l.functions[^1].Length + 3);
                functions++;
            }
            Wipe(d, 20);
            iat = Math.Min(iat, l.thunks);
            iatEnd = Math.Max(iatEnd, l.thunks + k + 8);
            dlls.Add(l);
        }
        if (dlls.Count == 0 || (iat & 7) != 0) throw new Fail("a strange table of functions");
        for (uint i = 0; i < sects; i++)                        // some linkers give the table a section of its own, with more in it
            if (U32(sect + 40 * i + 12) == dir[IMPORTS].at && U32(sect + 40 * i + 8) <= dir[IMPORTS].size) Wipe(dir[IMPORTS].at, dir[IMPORTS].size);
        dlls.Sort((a, b) => a.thunks.CompareTo(b.thunks));
        for (int d = 1; d < dlls.Count; d++) if (dlls[d].thunks != dlls[d - 1].thunks + 8 * dlls[d - 1].functions.Count + 8) throw new Fail("a table of functions with holes");
    }
    static void WriteNames()
    {
        names = dataEnd;
        var all = new StringBuilder();
        foreach (var l in dlls)                                 // Windows adds .dll itself, but only if there is no other ending
            all.Append(l.name.EndsWith(".dll") ? l.name[..^4] : l.name).Append('\0').AppendJoin('\0', l.functions).Append("\0\0");
        byte[] p = Encoding.ASCII.GetBytes(all.ToString());
        if (names + p.Length + 8 > size) throw new Fail("no room for the names");
        Marshal.Copy(p, 0, (nint)(image + names), p.Length);
        dataEnd = names + (uint)p.Length + 8 & ~7u;             // one more empty name ends the list
    }

    // ---- pointers: the only thing that depends on where the program stands. They become "so far from the start of the code"
    // with a mark in the upper half that nothing else has there, and so need no list.
    public static readonly List<uint> pointers = [];
    static void ReadPointers()
    {
        for (uint p = dir[POINTERS].at, e = p + dir[POINTERS].size, n; p < e; p += n)
        {
            uint page = U32(At(p));
            n = U32(image + p + 4);
            if (n < 8) throw new Fail("a broken list of pointers");
            for (uint q = p + 8; q < p + n; q += 2)
            {
                uint r = U16(image + q), at = page + (r & 4095);
                if (r >> 12 == 0) continue;
                if (r >> 12 != 10 || (at & 7) != 0) throw new Fail($"a pointer of a strange kind at {at:x}");
                ulong v = U64(image + at) - U64(opt + 24) - code;
                if (v >= size) throw new Fail($"a pointer out of the program at {at:x}");
                *(ulong*)(image + at) = v;
                pointers.Add(at);
            }
        }
    }
    static void MarkPointers()
    {
        if (pointers.Count == 0) return;
        mark = 1;
        for (uint a = data; a < dataEnd; a += 8) if (U32(image + a + 4) == mark) { mark++; a = data - 8; }
        foreach (uint p in pointers)
        {
            if (p < data || p >= dataEnd) throw new Fail($"a pointer outside the data at {p:x}");
            *(uint*)(image + p + 4) = mark;
        }
    }

    // ---- what the packed program does not need inside: the resources stay outside, where Windows can see them, and nobody
    // reads the lists for debuggers, for stepping back out of functions after a crash and for a garbage collector
    public static byte[] resources = [];
    static void TakeOut()
    {
        if (dir[RESOURCES].size != 0)
        {
            uint root = dir[RESOURCES].at;
            resources = new Span<byte>(At(root), (int)dir[RESOURCES].size).ToArray();
            var todo = new Stack<uint>([0]);
            fixed (byte* r = resources)
            while (todo.TryPop(out uint d))                     // folders in folders; the leaves say where their data is
                for (int i = 0, c = U16(r + d + 12) + U16(r + d + 14); i < c; i++)
                {
                    uint to = U32(r + d + 16 + 8 * i + 4);
                    if (to >> 31 != 0) todo.Push(to & 0x7fffffff); else *(uint*)(r + to) += Unpacker.PAGE + 68 - root;        // behind the table of imports
                }
            Wipe(root, dir[RESOURCES].size);
        }
        Wipe(dir[POINTERS].at, dir[POINTERS].size);
        // 12 bytes for every function; the third number says where more is, and NativeAOT puts even more right behind that
        uint low = ~0u, high = 0;
        for (uint d = dir[UNWIND].at; d < dir[UNWIND].at + dir[UNWIND].size; d += 12)
        {
            uint u = U32(image + d + 8);
            if (u == 0) continue;
            byte* info = At(u);
            if ((*info >> 3 & 3) != 0) throw new Fail("this program catches exceptions: not made for that");
            low = Math.Min(low, u);
            high = Math.Max(high, u + 4 + 2 * (uint)(info[2] + 1 & ~1));
        }
        if (low < high) Wipe(low, high - low);
        Wipe(dir[UNWIND].at, dir[UNWIND].size);
        for (uint d = dir[DEBUG].at; d < dir[DEBUG].at + dir[DEBUG].size; d += 28) Wipe(U32(image + d + 20), U32(image + d + 16));
        Wipe(dir[DEBUG].at, dir[DEBUG].size);
        // The table with which the runtime library of .NET finds its way about: "RTR", 31 or so parts of 24 bytes, most of them empty.
        // A program without that library never looks at it.
        for (uint a = data + 7 & ~7u; a + 16 < size; a += 8)
        {
            uint n = 16 + U16(image + a + 12) * 24u;
            if (U32(image + a) != 0x00525452 || U32(image + a + 12) >> 16 != 0x0118 || a + n > size || Used(a, n)) continue;
            TakeAway(a, n);
        }
    }
    static void TakeAway(uint a, uint n)                        // and the pointers in it, and those that lead there
    {
        pointers.RemoveAll(p =>
        {
            if (p - a < n) return true;
            if (U32(image + p) + code - a >= n) return false;
            Wipe(p, 8);
            return true;
        });
        Wipe(a, n);
    }
    // Does an instruction lead there, or a pointer that an instruction leads to?
    static bool Used(uint a, uint n)
    {
        for (uint i = code + 1; i < codeEnd - 4; i++) if (IsRef(image[i - 1]) && U32(image + i) + i + 4 - a < n) return true;
        foreach (uint p in pointers) if (p - a >= n && U32(image + p) + code - a < n && Used(p, 8)) return true;
        return false;
    }

    // ---- calls, variables, jumps ----------------------------------------------------------------------------------
    // Behind E8 (call) and the ModRM bytes 05 0D 15 .. 3D (an instruction uses a variable) stands how far away the target is. Instead
    // of that is written, with the highest byte first, for that one is guessed best:
    //   0..255      128 + the distance to `constants`, if it is short. The compiler lays the constants of a function in the order in
    //               which they are used, so `constants` moves on to every one that lies further back
    //   256..2047   256 + the number of the function that begins there: the unpacker counts them as it goes
    //   more        the place in the program, minus 4
    // Behind a jump stands how many instructions it is to the target, not how many bytes; in four bytes NEAR more, highest byte first.
    const uint FAR = Model.STEP + Model.FUNCTIONS;
    static bool IsRef(byte b) => b == 0xe8 || (b & 0xc7) == 5;
    static uint Swap(uint v) => System.Buffers.Binary.BinaryPrimitives.ReverseEndianness(v);
    public static readonly List<uint> mend = [];                // for the unpacker: behind this place in the code, these four bytes in front of it
    public static void Rewrite()
    {
        Model.Look* l = Model.Walk(image, code, (int)(codeEnd - code));
        uint[] target = new uint[l->places];
        for (int i = 0; i < target.Length; i++) target[i] = U32(image + l->place[i]) + l->place[i];
        if (target.Length > 0 && l->place[target.Length - 1] > codeEnd - 4) throw new Fail("the code ends inside an instruction");
        int most = -1;
        for (int i = 0; i < target.Length && i < 300; i++)      // where to begin? Where the most are reached by short steps
        {
            uint near = target[i] - 4;
            int n = 0;
            foreach (uint t in target) if (t - near + 128 < 256) { n++; near = Math.Max(near, t); }
            if (n > most && near > data) { most = n; constants = target[i] - 4; }
        }
        Dictionary<uint, uint> number = [];
        for (int i = 1; i <= l->functions && i < Model.FUNCTIONS; i++) number[l->function[i] - 4] = (uint)i;
        uint last = constants;
        for (int i = 0; i < target.Length; i++)
        {
            uint t = target[i], v = t;
            if (t - last + 128 < 256) { v = t - last + 128; last = Math.Max(last, t); }
            else if (number.TryGetValue(t, out uint f)) v = Model.STEP + f;
            else if (t < FAR) throw new Fail("a call or a variable leads into the header");
            *(uint*)(image + l->place[i]) = Swap(v);
        }
        number.Clear();
        for (int i = 1; i <= l->many; i++) number[l->begin[i]] = (uint)i;
        for (int i = 1; i <= l->many; i++)
        {
            if (l->size[i] == 0) continue;
            byte* to = image + l->begin[i];
            uint t = l->begin[i] + (l->size[i] == 1 ? (uint)(sbyte)to[-1] : U32(to - 4));
            if (!number.TryGetValue(t, out uint v)) { mend.Add(l->begin[i] - code); mend.Add(U32(to - 4)); v = (uint)i; }
            v -= (uint)i;
            if (l->size[i] == 1) to[-1] = (byte)v; else *(uint*)(to - 4) = Swap(v + Model.NEAR);
        }
        NativeMemory.Free(l);
    }
    public static void Back(byte* p, Model.Look* l)
    {
        uint last = constants;
        for (int i = 0; i < l->places; i++)
        {
            uint at = l->place[i], v = Swap(U32(p + at));
            if (v < 256) { v += last - 128; last = Math.Max(last, v); }
            else if (v < FAR) v = l->function[v - Model.STEP] - 4;
            *(uint*)(p + at) = v - at;
        }
        for (int i = l->many; i > 0; i--)
        {
            byte* to = p + l->begin[i];
            uint v = l->begin[(ushort)l->jump[i]] - l->begin[i];
            if (l->size[i] == 1) to[-1] = (byte)v; else if (l->size[i] == 4) *(uint*)(to - 4) = v;
        }
        for (int i = 0; i < mend.Count; i += 2) *(uint*)(p + code + mend[i] - 4) = mend[i + 1];
    }

    // ---- is there a piece that is packed already? Where guessing costs more than copying, it is copied.
    public static void FindPacked()
    {
        float[] cost = new float[dataEnd - data];
        double here = 0, best = 60;                             // the extra steps cost about this many bytes
        Model.Run(image, data, cost.Length, true, cost: cost);
        for (uint i = data, from = data; i < dataEnd; i++)
        {
            here += cost[i - data] / 8 - 1;
            if (here < 0) { here = 0; from = i + 1; }
            if (here > best) { best = here; raw = from; rawEnd = i + 1; }
        }
        if (raw != 0 && rawEnd > dataEnd - 8) rawEnd = dataEnd - 8;
    }

    // The pieces in the order in which they are unpacked. What lies between the last two is only copied.
    public static (uint at, int n, bool data)[] Pieces() => raw == 0
        ? [(code, (int)(codeEnd - code), false), (data, (int)(dataEnd - data), true)]
        : [(code, (int)(codeEnd - code), false), (data, (int)(raw - data), true), (rawEnd, (int)(dataEnd - rawEnd), true)];
    public static int LastPage(byte[] file) { int n = file.Length; while (file[n - 1] == 0) n--; return n - file.Length + 512; }
    public static double Total() => Pieces().Sum(p => Model.Run(image, p.at, p.n, p.data));
}
