// Press.cs - packs a finished Windows program into a much smaller one that unpacks itself. docs/PRESS.md
//
//   dotnet run -c Release --project tools/press -- in.exe out.exe [switches]
//
//   -t SECONDS   look for masks and settings that suit this one program better; what is found is printed as switches for the next time
//   -m -k -e -l -g -x   what was found: masks, looks, first count, speed of learning, first weight, speed of the last correction
//   -b           bits of memory
//   -r           leave out icon, version and manifest
//   -f           copy a third of the data as it is, for the test of that way
//   -w           only say how many bytes program and data take, with a fraction: to compare two builds
//   -v           tell more
//   -c FILE.map  only tells what every function costs, by the list that the linker writes with /MAP; out.exe: a float for every byte
//   -n FOLDER    also the pieces for NASM: press.inc, press.bin, press.raw, press.res (test/unpress.sh)
//
// At the end the new program is started here up to the point where the old one would begin, and its memory compared with the old
// program, byte by byte (Check.cs).
using System.Globalization;
using System.Runtime.InteropServices;
using System.Text;

static unsafe class Press
{
    static int Main(string[] args)
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        try { return Work(args); }
        catch (Exception e) when (e is Fail or IOException or FormatException) { Console.Error.WriteLine($"press: {e.Message}"); return 1; }
    }

    static int Work(string[] args)
    {
        List<string> names = [];
        string? folder = null, map = null;
        double time = 0;
        bool verbose = false, resources = true, force = false, weigh = false;
        for (int i = 0; i < args.Length; i++)
        {
            string a = args[i];
            string Next() => ++i < args.Length ? args[i] : throw new Fail($"{a} needs something behind it");
            switch (a)
            {
                case "-v": verbose = true; break;
                case "-f": force = true; break;
                case "-w": weigh = true; break;
                case "-r": resources = false; break;
                case "-t": time = double.Parse(Next()); break;
                case "-e": Model.doubt = float.Parse(Next()); break;
                case "-l": Model.learn = float.Parse(Next()); break;
                case "-g": Model.weight = float.Parse(Next()); break;
                case "-x": Model.fix = float.Parse(Next()); break;
                case "-b": Model.bits = int.Parse(Next()); break;
                case "-c": map = Next(); break;
                case "-n": folder = Next(); break;
                case "-m":
                case "-k":
                    string[] m = Next().Split(',');
                    int many = a == "-m" ? Model.masks.Length : Model.looks.Length;
                    if (m.Length != many) throw new Fail($"{a} wants {many} numbers");
                    for (int k = 0; k < many; k++) if (a == "-m") Model.masks[k] = ushort.Parse(m[k], NumberStyles.HexNumber); else Model.looks[k] = byte.Parse(m[k]);
                    break;
                default:
                    if (a[0] == '-') throw new Fail($"what is {a}? See the first lines of Press.cs");
                    names.Add(a);
                    break;
            }
        }
        if (names.Count != 2) throw new Fail("press in.exe out.exe [-t SECONDS] [-r] [-v]");
        if (Model.bits != 0 && Model.bits is < 18 or > 26) throw new Fail("-b 18..26");
        if (Model.looks.Max() > 16) throw new Fail("-k: 0 to 16");

        Exe.Read(names[0]);
        byte[] want = new Span<byte>(Exe.image, (int)Exe.size).ToArray();       // what has to stand there before the pointers are set
        Model.Init();
        bool choose = Model.bits == 0;
        if (choose) Model.bits = 24;                                            // 64 MB while it unpacks
        Exe.Rewrite();
        Exe.FindPacked();
        if (force) { uint third = (Exe.dataEnd - Exe.data) / 3; Exe.raw = Exe.data + third; Exe.rawEnd = Exe.raw + third; }
        if (weigh) { Console.WriteLine($"weight {Exe.Total():0.0}"); return 0; }
        if (time > 0) Tune(time);
        if (choose)
        {
            double usual = Exe.Total();
            Model.bits = 25;                                                    // 128 MB, if that helps
            if (Exe.Total() > usual * .996) Model.bits = 24;
        }
        if (map != null) return Costs(map, names[1]);

        // ---- pack, in the order in which it is unpacked: the first guesses look at what stands in front
        var pieces = Exe.Pieces();
        byte[] memory = new byte[Exe.size + 4096], stream;
        double[] cost = new double[pieces.Length];
        fixed (byte* mem = memory)
        {
            var o = new Model.Out();
            for (int i = 0; i < pieces.Length; i++)
            {
                var (at, n, data) = pieces[i];
                Copy(mem, at, (uint)n);
                cost[i] = Model.Run(mem, at, n, data, o);
                if (data && Exe.raw != 0) Copy(mem, Exe.raw, Exe.rawEnd - Exe.raw);
            }
            stream = o.End();
            // ---- unpack again and compare
            Array.Clear(memory);
            var again = new Model.In(stream);
            foreach (var (at, n, data) in pieces)
            {
                Model.Run(mem, at, n, data, null, again);
                if (data && Exe.raw != 0) Copy(mem, Exe.raw, Exe.rawEnd - Exe.raw);
            }
        }
        int wrong = memory.AsSpan(0, want.Length).CommonPrefixLength(want);
        if (wrong < want.Length) throw new Fail($"unpacking gives something else at {wrong:x}");
        if (verbose)
        {
            Console.WriteLine($"  code {pieces[0].n} -> {cost[0]:0} bytes, data {pieces.Skip(1).Sum(p => p.n)} -> {cost.Skip(1).Sum():0}, copied as it is {Exe.rawEnd - Exe.raw}, pointers {Exe.pointers.Count}, functions {Exe.functions}");
            Console.WriteLine($"  {4 << Model.bits >> 20} MB of memory");
        }

        // ---- put together
        byte[] raw = new Span<byte>(Exe.image + Exe.raw, (int)(Exe.rawEnd - Exe.raw)).ToArray(), icon = resources ? Exe.resources : [];
        var numbers = Numbers();
        if (folder != null)
        {
            Directory.CreateDirectory(folder);
            File.WriteAllBytes(Path.Combine(folder, "press.bin"), stream);
            File.WriteAllBytes(Path.Combine(folder, "press.raw"), raw);
            File.WriteAllBytes(Path.Combine(folder, "press.res"), icon);
            File.WriteAllBytes(Path.Combine(folder, "press.mnd"), MemoryMarshal.AsBytes(CollectionsMarshal.AsSpan(Exe.mend)).ToArray());
            File.WriteAllText(Path.Combine(folder, "press.inc"), ForNasm(numbers, (uint)icon.Length));
        }
        byte[] file = Unpacker.Write(numbers, icon, raw, stream);
        File.WriteAllBytes(names[1], file);
        Console.WriteLine($"{names[0]}: {new FileInfo(names[0]).Length} bytes, packed: {file.Length} bytes, {file.Length - (long)Unpacker.FILE + Exe.LastPage(file)} without the zeros at the end");
        return Check.Run(names[1], names[0]) ? 0 : throw new Fail("the unpacker does not work");
    }
    static void Copy(byte* mem, uint at, uint n) => Buffer.MemoryCopy(Exe.image + at, mem + at, n, n);

    static Dictionary<string, uint> Numbers()
    {
        uint first = Exe.raw != 0 ? Exe.raw : Exe.dataEnd;
        ushort Half(int at) => *(ushort*)(Exe.opt + at);
        return new()
        {
            ["SHIFT"] = 32 - (uint)Model.bits, ["PRIME"] = Model.prime, ["DOUBTS"] = Model.Bits(Model.doubt), ["LEARNING"] = Model.Bits(-Model.learn / 8388608f),
            ["FIXING"] = Model.Bits(Model.fix * 8388608f), ["WEIGHT"] = Model.Bits(Model.FirstWeight),
            ["ENTRY"] = *(uint*)(Exe.opt + 16), ["CODE"] = Exe.code, ["CODELEN"] = Exe.codeEnd - Exe.code, ["GAP"] = Exe.data - Exe.codeEnd,
            ["DATALEN"] = first - Exe.data, ["RAWLEN"] = Exe.rawEnd - Exe.raw, ["TAILLEN"] = Exe.raw != 0 ? Exe.dataEnd - Exe.rawEnd : 0,
            ["CONSTANTS"] = Exe.constants, ["MENDS"] = (uint)Exe.mend.Count / 2, ["CODEBACK"] = 0 - Exe.codeEnd, ["MARK"] = Exe.mark, ["IMAGESIZE"] = Exe.end, ["IATPLACE_CODE"] = Exe.iat - Exe.code, ["NAMES"] = Exe.names,
            ["WINDOWS"] = Half(48) | (uint)Half(50) << 16, ["SUBSYSTEM"] = Half(68), ["STACK"] = *(uint*)(Exe.opt + 72), ["STACKNOW"] = *(uint*)(Exe.opt + 80),
        };
    }
    static string ForNasm(Dictionary<string, uint> n, uint icon)
    {
        var s = new StringBuilder();
        foreach (var (name, v) in n) if (name is not ("SHIFT" or "WINDOWS" or "IATPLACE_CODE" or "CODEBACK")) s.Append($"%define {name} 0{v:x}h\n");
        s.Append($"%define BITS {Model.bits}\n%define N {Model.N}\n%define SETS {Model.SETS}\n%define IATPLACE 0{Exe.iat:x}h\n%define WINDOWS {n["WINDOWS"] & 0xffff},{n["WINDOWS"] >> 16}\n%define RESSIZE {icon}\n");
        void List<T>(string name, IEnumerable<T> v) => s.Append($"%define {name} {string.Join(',', v)}\n");
        for (int k = 0; k < 2; k++) { List($"MASKS{k}", Model.masks.Skip(k * Model.N).Take(Model.N).Select(m => m | 0x80)); List($"LOOKS{k}", Model.looks.Skip(k * Model.SETS).Take(Model.SETS)); }
        List("LISTS0", Unpacker.list0); List("LISTS1", Unpacker.list1);
        return s.ToString();
    }

    static void Tune(double time)
    {
        var pieces = Exe.Pieces();
        for (int i = 0; i < 2; i++) Model.Search(Exe.image, pieces[i].at, pieces[i].n, pieces[i].data, time * (i == 0 ? .75 : .25));
        double best = Exe.Total(), was = best;
        for (int k = 0; k < 8; k++)
        {
            ref float v = ref (k / 2 == 0 ? ref Model.learn : ref k / 2 == 1 ? ref Model.fix : ref k / 2 == 2 ? ref Model.weight : ref Model.doubt);
            float old = v;
            v = MathF.Round(old * (k % 2 != 0 ? .8f : 1.25f) * 1e5f) / 1e5f;
            Model.Init();
            double t = Exe.Total();
            if (t < best) best = t; else { v = old; Model.Init(); }
        }
        Console.WriteLine($"  other settings: {was:0} -> {best:0} bytes\n  for the next time: -e {Model.doubt} -l {Model.learn} -g {Model.weight} -x {Model.fix} -m {string.Join(',', Model.masks.Select(m => $"{m:x}"))} -k {string.Join(',', Model.looks)}");
    }

    // What every function and table costs; into the file: every byte, as 32-bit floats. Lines of the list: " 0001:00000200  name  0000000140001200  artscii.obj"
    static int Costs(string map, string file)
    {
        double[] cost = new double[Exe.size + 1];
        foreach (var (at, n, data) in Exe.Pieces())
        {
            float[] c = new float[n];
            Model.Run(Exe.image, at, n, data, cost: c);
            for (int i = 0; i < n; i++) cost[at + i] = c[i] / 8;
        }
        File.WriteAllBytes(file, MemoryMarshal.AsBytes<float>(Array.ConvertAll(cost, c => (float)c)).ToArray());
        SortedDictionary<ulong, string> all = [];
        foreach (string line in File.ReadLines(map))
        {
            string[] w = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
            if (w.Length >= 3 && w[0].Length == 13 && w[0][4] == ':' && w[2].Length == 16 && ulong.TryParse(w[2], NumberStyles.HexNumber, null, out ulong at) && (at -= *(ulong*)(Exe.opt + 24)) < Exe.size) all.TryAdd(at, w[1]);
        }
        ulong[] places = [.. all.Keys, Exe.size];
        var rows = all.Values.Select((name, i) => (name, size: places[i + 1] - places[i], packed: cost.AsSpan((int)places[i], (int)(places[i + 1] - places[i])).ToArray().Sum()));
        Console.WriteLine(" packed   plain");
        foreach (var r in rows.OrderByDescending(r => r.packed).Where(r => r.packed >= 1)) Console.WriteLine($"{r.packed,7:0} {r.size,7}  {r.name}");
        Console.WriteLine($"{cost.Sum(),7:0}  all");
        return 0;
    }
}
