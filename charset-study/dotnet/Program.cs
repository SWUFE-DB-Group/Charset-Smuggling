using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace EncodingTool;

internal static class Program
{
    private static readonly Dictionary<string, EncodingSpec> EncodingMap = new(StringComparer.OrdinalIgnoreCase)
    {
        ["gbk"] = new EncodingSpec("GBK", "GBK"),
        ["gb2312"] = new EncodingSpec("GB2312", "GB2312"),
        ["big5"] = new EncodingSpec("Big5", "BIG5"),
        ["euc-kr"] = new EncodingSpec("EUC-KR", "EUC-KR"),
        ["euckr"] = new EncodingSpec("EUC-KR", "EUC-KR"),
        ["shift-jis"] = new EncodingSpec("shift_jis", "SHIFT-JIS"),
        ["shift_jis"] = new EncodingSpec("shift_jis", "SHIFT-JIS"),
        ["sjis"] = new EncodingSpec("shift_jis", "SHIFT-JIS"),
    };

    private static int Main(string[] args)
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);

        var options = ParseArgs(args);
        var encodingKey = options.Encoding.ToLowerInvariant();

        if (!EncodingMap.TryGetValue(encodingKey, out var spec))
        {
            Console.Error.WriteLine($"Unknown encoding: {options.Encoding}");
            return 1;
        }

        var prefix = string.IsNullOrEmpty(options.Prefix) ? spec.Prefix : options.Prefix;
        var strictEncoding = Encoding.GetEncoding(
            spec.DotNetName,
            new EncoderExceptionFallback(),
            new DecoderExceptionFallback()
        );

        if (options.Mode == "sets")
        {
            var sets = GenerateSets(strictEncoding);
            SaveSets(sets, prefix);
            return 0;
        }

        if (options.Mode == "chars")
        {
            WriteChars(strictEncoding, $"{prefix}-CHARS.txt");
            return 0;
        }

        Console.Error.WriteLine($"Unknown mode: {options.Mode}");
        return 1;
    }

    private static Options ParseArgs(string[] args)
    {
        var encoding = "gbk";
        var mode = "sets";
        var prefix = "";
        for (var i = 0; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--encoding" when i + 1 < args.Length:
                    encoding = args[++i];
                    break;
                case "--mode" when i + 1 < args.Length:
                    mode = args[++i].ToLowerInvariant();
                    break;
                case "--prefix" when i + 1 < args.Length:
                    prefix = args[++i];
                    break;
            }
        }

        return new Options(encoding, mode, prefix);
    }

    private static bool TryDecode(Encoding enc, byte[] bytes, out string result)
    {
        try
        {
            result = enc.GetString(bytes);
            return true;
        }
        catch (DecoderFallbackException)
        {
            result = string.Empty;
            return false;
        }
    }

    private static bool TryDecodeSingle(Encoding enc, byte[] bytes, out string decoded)
    {
        if (!TryDecode(enc, bytes, out decoded))
        {
            return false;
        }
        return CountRunes(decoded) == 1;
    }

    private static int CountRunes(string value)
    {
        var count = 0;
        for (var i = 0; i < value.Length; i++)
        {
            if (!Rune.TryGetRuneAt(value, i, out var rune))
            {
                return 0;
            }
            count++;
            i += rune.Utf16SequenceLength - 1;
        }
        return count;
    }

    private static int FirstRune(string value)
    {
        return Rune.GetRuneAt(value, 0).Value;
    }

    private static bool IsValidSingle(Encoding enc, byte b)
    {
        var bytes = new[] { b };
        return TryDecodeSingle(enc, bytes, out _);
    }

    private static bool IsValidPair(Encoding enc, byte b1, byte b2)
    {
        var bytes = new[] { b1, b2 };
        return TryDecodeSingle(enc, bytes, out _);
    }

    private static ByteSets GenerateSets(Encoding enc)
    {
        var s0 = new HashSet<int>();
        var validLeads = new HashSet<int>();
        var validTails = new HashSet<int>();

        for (var b = 0; b < 256; b++)
        {
            if (IsValidSingle(enc, (byte)b))
            {
                s0.Add(b);
            }
        }

        for (var b = 0; b < 256; b++)
        {
            var leadValid = false;
            var tailValid = false;
            for (var t = 0; t < 256; t++)
            {
                if (!leadValid && IsValidPair(enc, (byte)b, (byte)t))
                {
                    leadValid = true;
                }
                if (!tailValid && IsValidPair(enc, (byte)t, (byte)b))
                {
                    tailValid = true;
                }
                if (leadValid && tailValid)
                {
                    break;
                }
            }
            if (leadValid)
            {
                validLeads.Add(b);
            }
            if (tailValid)
            {
                validTails.Add(b);
            }
        }

        var h2 = new HashSet<(int, int)>();
        foreach (var lead in validLeads)
        {
            foreach (var tail in validTails)
            {
                if (!IsValidPair(enc, (byte)lead, (byte)tail))
                {
                    h2.Add((lead, tail));
                }
            }
        }

        return new ByteSets(s0, validLeads, validTails, h2);
    }

    private static void SaveSets(ByteSets sets, string prefix)
    {
        WriteByteSet($"{prefix}-S0.txt", sets.S0);
        WriteByteSet($"{prefix}-L2.txt", sets.L2);
        WriteByteSet($"{prefix}-T2.txt", sets.T2);
        WritePairSet($"{prefix}-H2.txt", sets.H2);
    }

    private static void WriteByteSet(string path, HashSet<int> values)
    {
        using var writer = new StreamWriter(path, false, Encoding.ASCII);
        foreach (var b in Sorted(values))
        {
            writer.WriteLine($"{b:X2}");
        }
    }

    private static void WritePairSet(string path, HashSet<(int, int)> values)
    {
        using var writer = new StreamWriter(path, false, Encoding.ASCII);
        foreach (var (b1, b2) in SortedPairs(values))
        {
            writer.WriteLine($"{b1:X2} {b2:X2}");
        }
    }

    private static IEnumerable<int> Sorted(HashSet<int> values)
    {
        var list = new List<int>(values);
        list.Sort();
        return list;
    }

    private static IEnumerable<(int, int)> SortedPairs(HashSet<(int, int)> values)
    {
        var list = new List<(int, int)>(values);
        list.Sort((a, b) => a.Item1 != b.Item1 ? a.Item1.CompareTo(b.Item1) : a.Item2.CompareTo(b.Item2));
        return list;
    }

    private static void WriteChars(Encoding enc, string path)
    {
        using var writer = new StreamWriter(path, false, Encoding.UTF8);
        for (var b = 0; b < 256; b++)
        {
            var bytes = new[] { (byte)b };
            if (!TryDecodeSingle(enc, bytes, out var decoded))
            {
                continue;
            }
            writer.WriteLine($"{b:X2}\tU+{FirstRune(decoded):X4}\t{decoded}");
        }

        for (var b1 = 0; b1 < 256; b1++)
        {
            for (var b2 = 0; b2 < 256; b2++)
            {
                var bytes = new[] { (byte)b1, (byte)b2 };
                if (!TryDecodeSingle(enc, bytes, out var decoded))
                {
                    continue;
                }
                writer.WriteLine($"{b1:X2} {b2:X2}\tU+{FirstRune(decoded):X4}\t{decoded}");
            }
        }
    }

    private record EncodingSpec(string DotNetName, string Prefix);

    private record Options(string Encoding, string Mode, string Prefix);

    private record ByteSets(HashSet<int> S0, HashSet<int> L2, HashSet<int> T2, HashSet<(int, int)> H2);

}
