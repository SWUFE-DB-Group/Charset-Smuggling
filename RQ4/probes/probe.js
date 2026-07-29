// Dumb probe (A-only): JavaScript via Node TextDecoder.
// strict = decode with {fatal:true} (throws => ERR).
// JavaScript has no drop-style "ignore" mode (non-fatal replaces with U+FFFD,
// it does not drop), so the ignore column is the sentinel "NA". Because "NA"
// can never equal a target byte x, the analyzer never treats JS as system B.
'use strict';
const enc = process.argv[2];
try {
  new TextDecoder(enc, { fatal: true });   // support probe
} catch (e) {
  process.stderr.write(`unsupported: ${enc}\n`);
  process.exit(2);
}

function cps(s) {
  if (s.length === 0) return '-';
  return [...s].map((ch) => ch.codePointAt(0).toString(16).toUpperCase()).join(',');
}

const out = [];
for (let y = 0x81; y <= 0xFE; y++) {
  for (let x = 0x00; x <= 0x7F; x++) {
    const bb = Uint8Array.from([y, x]);
    let strict;
    try {
      strict = cps(new TextDecoder(enc, { fatal: true }).decode(bb));
    } catch (e) {
      strict = 'ERR';
    }
    const yy = y.toString(16).toUpperCase().padStart(2, '0');
    const xx = x.toString(16).toUpperCase().padStart(2, '0');
    out.push(`${yy}\t${xx}\t${strict}\tNA`);
  }
}
process.stdout.write(out.join('\n') + '\n');
