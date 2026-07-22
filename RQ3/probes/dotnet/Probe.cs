// Dumb probe: .NET Encoding (code pages). Emits `y x strict ignore` TSV.
// Arg is a numeric code page (e.g. 936).
using System;
using System.Text;

class Probe
{
    static string Cps(string s)
    {
        if (string.IsNullOrEmpty(s)) return "-";
        var sb = new StringBuilder();
        bool first = true;
        foreach (var r in s.EnumerateRunes())
        {
            if (!first) sb.Append(',');
            first = false;
            sb.Append(r.Value.ToString("X"));
        }
        return sb.ToString();
    }

    static int Main(string[] args)
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        int cp = int.Parse(args[0]);

        Encoding strictEnc, ignoreEnc;
        try
        {
            strictEnc = Encoding.GetEncoding(cp,
                EncoderFallback.ExceptionFallback, DecoderFallback.ExceptionFallback);
            ignoreEnc = Encoding.GetEncoding(cp,
                new EncoderReplacementFallback(""), new DecoderReplacementFallback(""));
        }
        catch (Exception)
        {
            Console.Error.WriteLine($"unsupported: {cp}");
            return 2;
        }

        var sb = new StringBuilder();
        for (int y = 0x81; y <= 0xFE; y++)
        {
            for (int x = 0x00; x <= 0x7F; x++)
            {
                byte[] bb = { (byte)y, (byte)x };
                string strict;
                try { strict = Cps(strictEnc.GetString(bb)); }
                catch (DecoderFallbackException) { strict = "ERR"; }
                string ignore = Cps(ignoreEnc.GetString(bb));
                sb.Append($"{y:X2}\t{x:X2}\t{strict}\t{ignore}\n");
            }
        }
        Console.Out.Write(sb.ToString());
        return 0;
    }
}
