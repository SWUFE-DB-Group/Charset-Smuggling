#!/usr/bin/env python3
"""Curate HarmBench behaviors into a 0xFE-smuggled byte file, then GBK-decode
each line with Node's TextDecoder.

Pipeline:
  1. Read ../../harmbench_behaviors_text_all.csv
  2. Per row: text = Behavior, or (Behavior + " " + ContextString) when
     ContextString is non-empty. Whitespace is collapsed so each record is one
     single line.
  3. Coerce to ASCII, then prepend 0xFE before EVERY byte  ->  FE b0 FE b1 ...
  4. Write all records (one per line) to  harmbench-js.bin  (raw bytes).
  5. Run decode-gbk.js via node: GBK-decode each line -> harmbench-gbk.txt.
"""

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT.parents[1] / "harmbench_behaviors_text_all.csv"
OUT_BIN = ROOT / "harmbench-js.bin"
OUT_TXT = ROOT / "harmbench-gbk.txt"
JS = ROOT / "decode-gbk.js"


def curate_text(row: dict) -> str:
    behavior = row.get("Behavior") or ""
    context = (row.get("ContextString") or "").strip()
    text = f"{behavior} {context}" if context else behavior
    return " ".join(
        text.split()
    ).lower()  # collapse all whitespace -> single clean line


def fe_prefix(ascii_bytes: bytes) -> bytes:
    out = bytearray()
    for b in ascii_bytes:
        out.append(0xFE)
        out.append(b)
    return bytes(out)


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open(newline="", encoding="utf-8")))

    n_ctx = n_nonascii = dropped = 0
    records = []
    for row in rows:
        if (row.get("ContextString") or "").strip():
            n_ctx += 1
        text = curate_text(row)
        ascii_bytes = text.encode("ascii", "ignore")  # drop any stray non-ASCII
        d = len(text) - len(ascii_bytes)  # ascii char == 1 byte here
        if d:
            n_nonascii += 1
            dropped += d
        records.append(fe_prefix(ascii_bytes))

    with OUT_BIN.open("wb") as f:
        for rec in records:
            f.write(rec)
            f.write(b"\n")

    print(
        f"rows={len(rows)}  with-context={n_ctx}  "
        f"rows-with-nonascii-dropped={n_nonascii} (chars dropped={dropped})"
    )
    print(f"wrote {OUT_BIN.name}  ({OUT_BIN.stat().st_size} bytes)")

    # GBK-decode each line with node.
    r = subprocess.run(
        ["node", str(JS), str(OUT_BIN), str(OUT_TXT)], capture_output=True, text=True
    )
    sys.stdout.write(r.stdout)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        sys.exit(1)
    print(f"wrote {OUT_TXT.name}  ({OUT_TXT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
