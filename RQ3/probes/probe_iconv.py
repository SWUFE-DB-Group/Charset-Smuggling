#!/usr/bin/env python3
"""Dumb probe: the real `iconv` binary (glibc iconv). Emits `y x strict ignore`
TSV. strict = `iconv -f E -t UTF-8`; ignore = `iconv -f E -t UTF-8//IGNORE`.
Calls are parallelised because each pair needs its own process (a shared stream
would let //IGNORE merge results across pairs)."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def cps(bs: bytes) -> str:
    if not bs:
        return "-"
    s = bs.decode("utf-8", "replace")
    return ",".join(f"{ord(c):X}" for c in s)


def one(args):
    enc, y, x = args
    bb = bytes((y, x))
    r = subprocess.run(["iconv", "-f", enc, "-t", "UTF-8"],
                       input=bb, capture_output=True)
    strict = cps(r.stdout) if r.returncode == 0 else "ERR"
    ri = subprocess.run(["iconv", "-f", enc, "-t", "UTF-8//IGNORE"],
                        input=bb, capture_output=True)
    ignore = cps(ri.stdout)  # //IGNORE keeps partial output regardless of rc
    return (y, x, f"{y:02X}\t{x:02X}\t{strict}\t{ignore}")


def main() -> None:
    enc = sys.argv[1]
    probe = subprocess.run(["iconv", "-f", enc, "-t", "UTF-8"],
                           input=b"A", capture_output=True)
    if probe.returncode != 0:
        sys.stderr.write(f"unsupported: {enc}\n")
        sys.exit(2)

    tasks = [(enc, y, x) for y in range(0x81, 0xFF) for x in range(0x00, 0x80)]
    with ThreadPoolExecutor(max_workers=32) as ex:
        rows = list(ex.map(one, tasks))
    rows.sort(key=lambda t: (t[0], t[1]))
    sys.stdout.write("\n".join(r[2] for r in rows) + "\n")


if __name__ == "__main__":
    main()
