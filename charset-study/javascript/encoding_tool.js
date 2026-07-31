#!/usr/bin/env node
"use strict";

/**
 * Generate validation sets and character maps for CJK encodings.
 *
 * Outputs:
 *   <PREFIX>-S0.txt, <PREFIX>-L2.txt, <PREFIX>-T2.txt, <PREFIX>-H2.txt
 *   <PREFIX>-CHARS.txt
 */

const fs = require("node:fs");

const ENCODINGS = new Map([
  ["big5", { label: "big5", prefix: "BIG5" }],
  ["gb2312", { label: "gb2312", prefix: "GB2312" }],
  ["gbk", { label: "gbk", prefix: "GBK" }],
  ["euc-kr", { label: "euc-kr", prefix: "EUC-KR" }],
  ["euckr", { label: "euc-kr", prefix: "EUC-KR" }],
  ["shift-jis", { label: "shift_jis", prefix: "SHIFT-JIS" }],
  ["shift_jis", { label: "shift_jis", prefix: "SHIFT-JIS" }],
  ["sjis", { label: "shift_jis", prefix: "SHIFT-JIS" }],
]);

function createFatalDecoder(label) {
  // TextDecoder replaces malformed input with U+FFFD by default.  That is not
  // suitable for validity probing, so decoding errors must be reported.
  return new TextDecoder(label, { fatal: true });
}

function decodeChar(decoder, bytes) {
  try {
    const text = decoder.decode(Uint8Array.from(bytes));
    return Array.from(text).length === 1 ? text : null;
  } catch (error) {
    if (error instanceof TypeError) {
      return null;
    }
    throw error;
  }
}

function generateSets(label) {
  const decoder = createFatalDecoder(label);
  const s0 = [];
  const l2 = [];
  const t2 = [];
  const validPairs = Array.from({ length: 256 }, () => new Uint8Array(256));

  for (let byte = 0; byte <= 0xff; byte += 1) {
    if (decodeChar(decoder, [byte]) !== null) {
      s0.push(byte);
    }
  }

  const validLeads = new Uint8Array(256);
  const validTails = new Uint8Array(256);
  for (let lead = 0; lead <= 0xff; lead += 1) {
    for (let tail = 0; tail <= 0xff; tail += 1) {
      if (decodeChar(decoder, [lead, tail]) !== null) {
        validPairs[lead][tail] = 1;
        validLeads[lead] = 1;
        validTails[tail] = 1;
      }
    }
  }

  for (let byte = 0; byte <= 0xff; byte += 1) {
    if (validLeads[byte]) l2.push(byte);
    if (validTails[byte]) t2.push(byte);
  }

  const h2 = [];
  for (const lead of l2) {
    for (const tail of t2) {
      if (!validPairs[lead][tail]) {
        h2.push([lead, tail]);
      }
    }
  }

  return { s0, l2, t2, h2 };
}

function hexByte(byte) {
  return byte.toString(16).toUpperCase().padStart(2, "0");
}

function codePoint(text) {
  return text.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
}

function writeByteSet(path, values) {
  fs.writeFileSync(path, values.map((byte) => `${hexByte(byte)}\n`).join(""), "ascii");
}

function writePairSet(path, values) {
  fs.writeFileSync(
    path,
    values.map(([lead, tail]) => `${hexByte(lead)} ${hexByte(tail)}\n`).join(""),
    "ascii",
  );
}

function saveSets(sets, prefix) {
  writeByteSet(`${prefix}-S0.txt`, sets.s0);
  writeByteSet(`${prefix}-L2.txt`, sets.l2);
  writeByteSet(`${prefix}-T2.txt`, sets.t2);
  writePairSet(`${prefix}-H2.txt`, sets.h2);
}

function writeChars(label, path) {
  const decoder = createFatalDecoder(label);
  const lines = [];

  for (let byte = 0; byte <= 0xff; byte += 1) {
    const character = decodeChar(decoder, [byte]);
    if (character !== null) {
      lines.push(`${hexByte(byte)}\tU+${codePoint(character)}\t${character}\n`);
    }
  }

  for (let lead = 0; lead <= 0xff; lead += 1) {
    for (let tail = 0; tail <= 0xff; tail += 1) {
      const character = decodeChar(decoder, [lead, tail]);
      if (character !== null) {
        lines.push(
          `${hexByte(lead)} ${hexByte(tail)}\tU+${codePoint(character)}\t${character}\n`,
        );
      }
    }
  }

  fs.writeFileSync(path, lines.join(""), "utf8");
}

function parseArgs(args) {
  const options = { encoding: "gbk", mode: "sets", prefix: "" };
  const names = new Set(["encoding", "mode", "prefix"]);

  for (let index = 0; index < args.length; index += 1) {
    const argument = args[index];
    if (!argument.startsWith("--")) {
      throw new Error(`Unknown argument: ${argument}`);
    }

    const equal = argument.indexOf("=");
    const name = argument.slice(2, equal === -1 ? undefined : equal);
    if (!names.has(name)) {
      throw new Error(`Unknown option: --${name}`);
    }

    const value = equal === -1 ? args[++index] : argument.slice(equal + 1);
    if (value === undefined) {
      throw new Error(`Missing value for --${name}`);
    }
    options[name] = value;
  }

  return options;
}

function main(args = process.argv.slice(2)) {
  const options = parseArgs(args);
  const key = options.encoding.trim().toLowerCase();
  const spec = ENCODINGS.get(key);
  if (spec === undefined) {
    throw new Error(`Unknown encoding: ${options.encoding}`);
  }

  const prefix = options.prefix || spec.prefix;
  const mode = options.mode.trim().toLowerCase();
  if (mode === "sets") {
    saveSets(generateSets(spec.label), prefix);
  } else if (mode === "chars") {
    writeChars(spec.label, `${prefix}-CHARS.txt`);
  } else {
    throw new Error(`Unknown mode: ${options.mode}`);
  }
}

if (require.main === module) {
  try {
    main();
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}

module.exports = {
  createFatalDecoder,
  decodeChar,
  generateSets,
  main,
  writeChars,
};
