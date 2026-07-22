#!/usr/bin/env python3
"""Dumb probe: Python codec. Emits `y x strict ignore` TSV for all y in
0x80..0xFE, x in 0x00..0x7F under the given codec name."""
import sys


def cps(s: str) -> str:
    return ",".join(f"{ord(c):X}" for c in s) if s else "-"


def main() -> None:
    enc = sys.argv[1]
    try:
        b"".decode(enc)
    except LookupError:
        sys.stderr.write(f"unsupported: {enc}\n")
        sys.exit(2)

    out = []
    for y in range(0x81, 0xFF):        # 0x81..0xFE
        for x in range(0x00, 0x80):    # ASCII
            bb = bytes((y, x))
            try:
                strict = cps(bb.decode(enc, errors="strict"))
            except UnicodeDecodeError:
                strict = "ERR"
            ignore = cps(bb.decode(enc, errors="ignore"))
            out.append(f"{y:02X}\t{x:02X}\t{strict}\t{ignore}")
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
