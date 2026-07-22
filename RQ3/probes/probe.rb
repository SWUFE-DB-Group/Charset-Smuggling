# Dumb probe: Ruby String#encode. Emits `y x strict ignore` TSV.
enc = ARGV[0]
begin
  Encoding.find(enc)
rescue ArgumentError
  STDERR.puts "unsupported: #{enc}"
  exit 2
end

def cps(s)
  s.empty? ? "-" : s.codepoints.map { |c| c.to_s(16).upcase }.join(",")
end

out = []
(0x81..0xFE).each do |y|
  (0x00..0x7F).each do |x|
    bb = [y, x].pack("C*").force_encoding(enc)
    strict =
      begin
        cps(bb.encode("UTF-8"))
      rescue Encoding::InvalidByteSequenceError, Encoding::UndefinedConversionError
        "ERR"
      end
    ignore = cps(bb.encode("UTF-8", invalid: :replace, undef: :replace, replace: ""))
    out << format("%02X\t%02X\t%s\t%s", y, x, strict, ignore)
  end
end
puts out.join("\n")
