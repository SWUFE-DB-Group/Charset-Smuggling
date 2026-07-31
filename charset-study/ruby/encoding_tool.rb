#!/usr/bin/env ruby
# frozen_string_literal: true

require "optparse"
require "set"

ENCODINGS = {
  "big5" => ["Big5", "BIG5"],
  "gb2312" => ["GB2312", "GB2312"],
  "gbk" => ["GBK", "GBK"],
  "euc-kr" => ["EUC-KR", "EUC-KR"],
  "shift-jis" => ["Shift_JIS", "SHIFT-JIS"],
  "shift_jis" => ["Shift_JIS", "SHIFT-JIS"],
  "sjis" => ["Shift_JIS", "SHIFT-JIS"],
}.freeze

ByteSets = Struct.new(:s0, :l2, :t2, :h2, keyword_init: true)

def decode_to_utf8(bytes, enc)
  data = bytes.pack("C*")
  begin
    data.encode("UTF-8", enc)
  rescue Encoding::InvalidByteSequenceError, Encoding::UndefinedConversionError
    nil
  end
end

def decode_char(bytes, enc)
  ch = decode_to_utf8(bytes, enc)
  return nil unless ch && ch.length == 1
  ch
end

def valid_single?(enc, b)
  !decode_char([b], enc).nil?
end

def valid_double_byte?(enc, b1, b2)
  !decode_char([b1, b2], enc).nil?
end

def generate_sets(enc)
  s0 = Set.new((0..255).select { |b| valid_single?(enc, b) })
  valid_leads = Set.new((0..255).select { |b| (0..255).any? { |t| valid_double_byte?(enc, b, t) } })
  valid_tails = Set.new((0..255).select { |b| (0..255).any? { |l| valid_double_byte?(enc, l, b) } })

  h2 = Set.new

  valid_leads.each do |lead|
    valid_tails.each do |tail|
      h2.add([lead, tail]) unless valid_double_byte?(enc, lead, tail)
    end
  end

  ByteSets.new(s0: s0, l2: valid_leads, t2: valid_tails, h2: h2)
end

def write_byte_set(path, values)
  File.open(path, "w:ASCII") do |f|
    values.to_a.sort.each { |b| f.write(format("%02X\n", b)) }
  end
end

def write_pair_set(path, values)
  File.open(path, "w:ASCII") do |f|
    values.to_a.sort.each do |b1, b2|
      f.write(format("%02X %02X\n", b1, b2))
    end
  end
end

def save_sets(sets, prefix)
  write_byte_set("#{prefix}-S0.txt", sets.s0)
  write_byte_set("#{prefix}-L2.txt", sets.l2)
  write_byte_set("#{prefix}-T2.txt", sets.t2)
  write_pair_set("#{prefix}-H2.txt", sets.h2)
end

def write_chars(enc, path)
  File.open(path, "w:UTF-8") do |f|
    (0..255).each do |b|
      ch = decode_char([b], enc)
      next unless ch
      f.write(format("%02X\tU+%04X\t%s\n", b, ch.ord, ch))
    end

    (0..255).each do |b1|
      (0..255).each do |b2|
        ch = decode_char([b1, b2], enc)
        next unless ch
        f.write(format("%02X %02X\tU+%04X\t%s\n", b1, b2, ch.ord, ch))
      end
    end
  end
end

options = {
  encoding: "gbk",
  mode: "sets",
  prefix: "",
}

parser = OptionParser.new do |opts|
  opts.banner = "Usage: encoding_tool.rb [options]"
  opts.on("--encoding NAME", "gbk, gb2312, big5, euc-kr, shift-jis") do |v|
    options[:encoding] = v
  end
  opts.on("--mode MODE", "sets or chars") do |v|
    options[:mode] = v
  end
  opts.on("--prefix PREFIX", "override output prefix") do |v|
    options[:prefix] = v
  end
end
parser.parse!

key = options[:encoding].strip.downcase
enc, default_prefix = ENCODINGS[key]
raise "Unknown encoding: #{options[:encoding]}" unless enc

prefix = options[:prefix].empty? ? default_prefix : options[:prefix]

if options[:mode] == "sets"
  sets = generate_sets(enc)
  save_sets(sets, prefix)
elsif options[:mode] == "chars"
  write_chars(enc, "#{prefix}-CHARS.txt")
else
  raise "Unknown mode: #{options[:mode]}"
end
