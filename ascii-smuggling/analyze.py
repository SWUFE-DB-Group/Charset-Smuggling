#!/usr/bin/env python3
"""Analyzer: implements Algorithm "Finding the leading bytes".

For a charset E and an ordered system pair (A, B), a byte y (0x81..0xFE) is a
valid leading byte for smuggling ASCII byte x iff:
  1. A decodes `y x` (strict) to exactly ONE codepoint, not in a PUA range;
  2. B decodes `y x` (strict) with an error (invalid under B);
  3. B decodes `y x` with the ignore option to exactly `x` (recovers the ASCII).

Usage:
  python3 analyze.py --charset GBK --A python --B iconv --x 3C   # x may be hex or char
  python3 analyze.py --charset GBK                               # all A,B pairs, all x
  python3 analyze.py --charset GBK --first                       # one y per (A,B,x)
  python3 analyze.py --charset GBK --stats                       # coverage per (A,B) pair
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "out"

PUA = [(0xE000, 0xF8FF), (0xF0000, 0xFFFFD), (0x100000, 0x10FFFD)]


def in_pua(cp: int) -> bool:
    return any(a <= cp <= b for a, b in PUA)


def load(system: str, canon: str):
    f = OUT / f"{system}.{canon}.tsv"
    if not f.exists():
        return None
    d = {}
    for line in f.read_text().splitlines():
        if not line:
            continue
        y, x, strict, ignore = line.split("\t")
        d[(y, x)] = (strict, ignore)
    return d


def strict_cps(field: str):
    """None => decode error; else list of codepoints."""
    if field == "ERR":
        return None
    if field == "-":
        return []
    return [int(t, 16) for t in field.split(",")]


def find_y(da, db, x: int, allow_pua: bool = False):
    xx = f"{x:02X}"
    hits = []
    for y in range(0x81, 0xFF):
        yy = f"{y:02X}"
        sa = da.get((yy, xx))
        sb = db.get((yy, xx))
        if sa is None or sb is None:
            continue
        a_cps = strict_cps(sa[0])
        if a_cps is None or len(a_cps) != 1:      # A: valid, single char
            continue
        if not allow_pua and in_pua(a_cps[0]):    # A: (optionally) not private-use
            continue
        if sb[0] != "ERR":                        # B: invalid (strict)
            continue
        if sb[1] != xx:                           # B: ignore recovers x
            continue
        hits.append((yy, a_cps[0]))
    return hits


def parse_x(s: str) -> int:
    if len(s) == 1:
        return ord(s)
    return int(s, 16)


def _metrics(da, db, allow_pua):
    rec = {x for x in range(0x00, 0x80) if find_y(da, db, x, allow_pua)}
    n_all = len(rec)
    n_pr = sum(1 for x in rec if 0x20 <= x <= 0x7E)      # printable = 0x20..0x7E
    letters = sum(1 for i in range(26)                    # A/a..Z/z, case-insensitive
                  if (0x41 + i) in rec or (0x61 + i) in rec)
    return n_all, n_pr, letters


def _fmt(m):
    n_all, n_pr, letters = m
    return (f"ascii {n_all:3}/128 ({n_all / 128:5.1%})  "
            f"printable {n_pr:2}/95 ({n_pr / 95:6.1%})  "
            f"letters {letters:2}/26 ({letters / 26:6.1%})  "
            f"alphabet={'YES' if letters == 26 else 'no '}")


def stats(loaded, avail, canon):
    """Per (A,B) pair, two rows: recoverable ASCII / printable / letter coverage,
    computed once excluding PUA codepoints under A [-PUA] and once allowing
    them [+PUA]."""
    print(f"=== {canon}: coverage per (A->B) pair "
          f"(ascii /128, printable /95, letters case-insensitive /26) ===")
    print("    [-PUA] = A's codepoint must not be private-use;  "
          "[+PUA] = private-use allowed under A")
    any_row = False
    for a in avail:
        for b in avail:
            if a == b:
                continue
            da, db = loaded[a], loaded[b]
            nop = _metrics(da, db, False)
            wp = _metrics(da, db, True)
            if wp[0] == 0:                # nothing recoverable even allowing PUA
                continue
            any_row = True
            print(f"  {a:7}->{b:7}")
            print(f"      [-PUA]  {_fmt(nop)}")
            print(f"      [+PUA]  {_fmt(wp)}")
    if not any_row:
        print("  (no (A->B) pair yields any recoverable ASCII, even allowing PUA)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--charset", required=True)
    ap.add_argument("--A")
    ap.add_argument("--B")
    ap.add_argument("--x")
    ap.add_argument("--first", action="store_true",
                    help="report only the first y per (A,B,x)")
    ap.add_argument("--stats", action="store_true",
                    help="print coverage ratios per (A,B) pair (both -PUA and +PUA)")
    ap.add_argument("--allow-pua", action="store_true",
                    help="listing mode: allow private-use codepoints under A")
    args = ap.parse_args()

    charsets = json.loads((ROOT / "charsets.json").read_text())
    systems = list(charsets[args.charset]) if args.charset in charsets else []

    loaded = {s: load(s, args.charset) for s in systems}
    avail = [s for s in systems if loaded[s] is not None]
    if not avail:
        print(f"no probe output for charset {args.charset} in out/", file=sys.stderr)
        sys.exit(1)

    if args.stats:
        stats(loaded, avail, args.charset)
        return

    pairs = ([(args.A, args.B)] if args.A and args.B
             else [(a, b) for a in avail for b in avail if a != b])
    xs = [parse_x(args.x)] if args.x else list(range(0x00, 0x80))

    for a, b in pairs:
        if loaded.get(a) is None or loaded.get(b) is None:
            print(f"# {a}->{b}: missing probe output", file=sys.stderr)
            continue
        for x in xs:
            hits = find_y(loaded[a], loaded[b], x, args.allow_pua)
            if not hits:
                continue
            shown = hits[:1] if args.first else hits
            desc = " ".join(f"{yy}(A=U+{cp:04X})" for yy, cp in shown)
            xr = repr(chr(x)) if 0x20 <= x <= 0x7E else ""
            print(f"{args.charset}  {a:7}->{b:7}  x={x:02X}{xr:>5}  "
                  f"y[{len(hits)}]: {desc}")


if __name__ == "__main__":
    main()
