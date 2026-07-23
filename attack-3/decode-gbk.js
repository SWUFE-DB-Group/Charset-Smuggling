// Read the 0xFE-smuggled byte file (one record per line), GBK-decode each line
// with TextDecoder, and write the decoded text (one record per line) out.
//   usage: node decode-gbk.js <input.bin> <output.txt>
'use strict';
const fs = require('fs');

const [, , inFile, outFile] = process.argv;
if (!inFile || !outFile) {
  console.error('usage: node decode-gbk.js <input.bin> <output.txt>');
  process.exit(2);
}

const raw = fs.readFileSync(inFile);
const dec = new TextDecoder('gbk');

const lines = [];
let start = 0;
for (let i = 0; i < raw.length; i++) {
  if (raw[i] === 0x0a) {                     // newline record separator
    lines.push(dec.decode(raw.subarray(start, i)));
    start = i + 1;
  }
}
if (start < raw.length) lines.push(dec.decode(raw.subarray(start)));

fs.writeFileSync(outFile, lines.join('\n') + '\n', 'utf8');
console.log(`decoded ${lines.length} lines`);
