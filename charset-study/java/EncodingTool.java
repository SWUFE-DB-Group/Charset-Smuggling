import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

public final class EncodingTool {
    private static final Map<String, EncodingSpec> ENCODINGS = new HashMap<>();

    static {
        ENCODINGS.put("big5", new EncodingSpec("Big5", "BIG5"));
        ENCODINGS.put("gb2312", new EncodingSpec("GB2312", "GB2312"));
        ENCODINGS.put("gbk", new EncodingSpec("GBK", "GBK"));
        ENCODINGS.put("euc-kr", new EncodingSpec("EUC-KR", "EUC-KR"));
        ENCODINGS.put("shift-jis", new EncodingSpec("Shift_JIS", "SHIFT-JIS"));
        ENCODINGS.put("shift_jis", new EncodingSpec("Shift_JIS", "SHIFT-JIS"));
        ENCODINGS.put("sjis", new EncodingSpec("Shift_JIS", "SHIFT-JIS"));
    }

    private EncodingTool() {
    }

    private static final class EncodingSpec {
        private final String charset;
        private final String prefix;

        private EncodingSpec(String charset, String prefix) {
            this.charset = charset;
            this.prefix = prefix;
        }
    }

    private static CharsetDecoder newDecoder(Charset encoding) {
        return encoding.newDecoder()
                .onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT);
    }

    private static String decodeSingle(Charset encoding, int b) {
        try {
            CharsetDecoder decoder = newDecoder(encoding);
            ByteBuffer buf = ByteBuffer.wrap(new byte[] {(byte) b});
            return decoder.decode(buf).toString();
        } catch (CharacterCodingException e) {
            return null;
        }
    }

    private static String decodePair(Charset encoding, int b1, int b2) {
        try {
            CharsetDecoder decoder = newDecoder(encoding);
            ByteBuffer buf = ByteBuffer.wrap(new byte[] {(byte) b1, (byte) b2});
            return decoder.decode(buf).toString();
        } catch (CharacterCodingException e) {
            return null;
        }
    }

    private static boolean isValidSingle(Charset encoding, int b) {
        String ch = decodeSingle(encoding, b);
        return ch != null && ch.codePointCount(0, ch.length()) == 1;
    }

    private static boolean isValidDoubleByte(Charset encoding, int b1, int b2) {
        String ch = decodePair(encoding, b1, b2);
        return ch != null && ch.codePointCount(0, ch.length()) == 1;
    }

    private static final class ByteSets {
        private final Set<Integer> s0;
        private final Set<Integer> l2;
        private final Set<Integer> t2;
        private final Set<Integer> h2;

        private ByteSets(Set<Integer> s0, Set<Integer> l2, Set<Integer> t2, Set<Integer> h2) {
            this.s0 = s0;
            this.l2 = l2;
            this.t2 = t2;
            this.h2 = h2;
        }
    }

    private static ByteSets generateSets(Charset encoding) {
        Set<Integer> s0 = new HashSet<>();
        Set<Integer> validLeads = new HashSet<>();
        Set<Integer> validTails = new HashSet<>();
        for (int b = 0; b < 256; b++) {
            if (isValidSingle(encoding, b)) {
                s0.add(b);
            }
        }
        for (int b = 0; b < 256; b++) {
            boolean leadValid = false;
            boolean tailValid = false;
            for (int t = 0; t < 256; t++) {
                if (!leadValid && isValidDoubleByte(encoding, b, t)) {
                    leadValid = true;
                }
                if (!tailValid && isValidDoubleByte(encoding, t, b)) {
                    tailValid = true;
                }
                if (leadValid && tailValid) {
                    break;
                }
            }
            if (leadValid) {
                validLeads.add(b);
            }
            if (tailValid) {
                validTails.add(b);
            }
        }

        Set<Integer> h2 = new HashSet<>();
        for (int l : validLeads) {
            for (int t : validTails) {
                if (!isValidDoubleByte(encoding, l, t)) {
                    h2.add(packPair(l, t));
                }
            }
        }

        return new ByteSets(s0, validLeads, validTails, h2);
    }

    private static int packPair(int b1, int b2) {
        return ((b1 & 0xFF) << 8) | (b2 & 0xFF);
    }

    private static void writeByteSet(Path path, Set<Integer> values) throws IOException {
        int[] sorted = values.stream().mapToInt(Integer::intValue).sorted().toArray();
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.US_ASCII)) {
            for (int b : sorted) {
                writer.write(String.format("%02X%n", b));
            }
        }
    }

    private static void writePairSet(Path path, Set<Integer> values) throws IOException {
        int[] sorted = values.stream().mapToInt(Integer::intValue).sorted().toArray();
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.US_ASCII)) {
            for (int packed : sorted) {
                int b1 = (packed >> 8) & 0xFF;
                int b2 = packed & 0xFF;
                writer.write(String.format("%02X %02X%n", b1, b2));
            }
        }
    }

    private static void saveSets(ByteSets sets, String prefix) throws IOException {
        writeByteSet(Path.of(prefix + "-S0.txt"), sets.s0);
        writeByteSet(Path.of(prefix + "-L2.txt"), sets.l2);
        writeByteSet(Path.of(prefix + "-T2.txt"), sets.t2);
        writePairSet(Path.of(prefix + "-H2.txt"), sets.h2);
    }

    private static void writeChars(Charset encoding, String path) throws IOException {
        try (BufferedWriter writer = Files.newBufferedWriter(Path.of(path), StandardCharsets.UTF_8)) {
            for (int b = 0; b < 256; b++) {
                if (!isValidSingle(encoding, b)) {
                    continue;
                }
                String ch = decodeSingle(encoding, b);
                writer.write(String.format("%02X\tU+%04X\t%s%n", b, ch.codePointAt(0), ch));
            }

            for (int b1 = 0; b1 < 256; b1++) {
                for (int b2 = 0; b2 < 256; b2++) {
                    if (!isValidDoubleByte(encoding, b1, b2)) {
                        continue;
                    }
                    String ch = decodePair(encoding, b1, b2);
                    writer.write(String.format("%02X %02X\tU+%04X\t%s%n",
                            b1, b2, ch.codePointAt(0), ch));
                }
            }
        }
    }

    private static String argValue(String[] args, String name, String defaultValue) {
        for (int i = 0; i < args.length - 1; i++) {
            if (args[i].equals(name)) {
                return args[i + 1];
            }
        }
        return defaultValue;
    }

    public static void main(String[] args) throws IOException {
        String encodingName = argValue(args, "--encoding", "gbk").toLowerCase();
        String mode = argValue(args, "--mode", "sets").toLowerCase();
        String prefix = argValue(args, "--prefix", "");

        EncodingSpec spec = ENCODINGS.get(encodingName);
        if (spec == null) {
            throw new IllegalArgumentException("Unknown encoding: " + encodingName);
        }
        Charset encoding = Charset.forName(spec.charset);
        String outPrefix = prefix.isEmpty() ? spec.prefix : prefix;

        if ("sets".equals(mode)) {
            ByteSets sets = generateSets(encoding);
            saveSets(sets, outPrefix);
        } else if ("chars".equals(mode)) {
            writeChars(encoding, outPrefix + "-CHARS.txt");
        } else {
            throw new IllegalArgumentException("Unknown mode: " + mode);
        }
    }
}
