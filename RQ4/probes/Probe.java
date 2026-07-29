// Dumb probe: Java CharsetDecoder. Emits `y x strict ignore` TSV.
// Run as single-file source: `java probes/Probe.java <charset>`
import java.nio.ByteBuffer;
import java.nio.CharBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;

public class Probe {
    static String cps(String s) {
        if (s.isEmpty()) return "-";
        StringBuilder sb = new StringBuilder();
        boolean first = true;
        int i = 0;
        while (i < s.length()) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (!first) sb.append(",");
            first = false;
            sb.append(Integer.toHexString(cp).toUpperCase());
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        String name = args[0];
        Charset cs;
        try {
            cs = Charset.forName(name);
        } catch (Exception e) {
            System.err.println("unsupported: " + name);
            System.exit(2);
            return;
        }

        StringBuilder out = new StringBuilder();
        for (int y = 0x81; y <= 0xFE; y++) {
            for (int x = 0x00; x <= 0x7F; x++) {
                byte[] bb = new byte[] { (byte) y, (byte) x };

                String strict;
                CharsetDecoder ds = cs.newDecoder()
                        .onMalformedInput(CodingErrorAction.REPORT)
                        .onUnmappableCharacter(CodingErrorAction.REPORT);
                try {
                    strict = cps(ds.decode(ByteBuffer.wrap(bb)).toString());
                } catch (CharacterCodingException e) {
                    strict = "ERR";
                }

                String ignore;
                CharsetDecoder di = cs.newDecoder()
                        .onMalformedInput(CodingErrorAction.IGNORE)
                        .onUnmappableCharacter(CodingErrorAction.IGNORE);
                try {
                    ignore = cps(di.decode(ByteBuffer.wrap(bb)).toString());
                } catch (CharacterCodingException e) {
                    ignore = "-";
                }

                out.append(String.format("%02X\t%02X\t%s\t%s%n", y, x, strict, ignore));
            }
        }
        System.out.print(out);
    }
}
