#!/usr/bin/env python3
"""Driver: run each system's probe for each charset and save out/<system>.<charset>.tsv

Usage:
  python3 run.py                         # all systems, all charsets
  python3 run.py --systems python,iconv  # subset of systems
  python3 run.py --charsets GBK          # subset of charsets
"""
import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "out"

# command prefix per system; the per-system charset name is appended
SYSTEMS = {
    "python": ["python3", "probes/probe.py"],
    "ruby":   ["ruby", "probes/probe.rb"],
    "php":    ["php", "probes/probe.php"],
    "java":   ["java", "probes/Probe.java"],
    "iconv":  ["python3", "probes/probe_iconv.py"],
    "dotnet": ["dotnet", "run", "--project", "probes/dotnet", "-c", "Release",
               "-v", "quiet", "--"],
    "js":     ["node", "probes/probe.js"],   # A-only: no drop-ignore (ignore col = NA)
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default=",".join(SYSTEMS))
    ap.add_argument("--charsets", default="")
    args = ap.parse_args()

    charsets = json.loads((ROOT / "charsets.json").read_text())
    want_sys = [s for s in args.systems.split(",") if s]
    want_ch = [c for c in args.charsets.split(",") if c] or list(charsets)
    OUT.mkdir(exist_ok=True)

    for system in want_sys:
        if system not in SYSTEMS:
            print(f"[warn] unknown system {system}", file=sys.stderr)
            continue
        for canon in want_ch:
            name = charsets[canon][system]
            cmd = SYSTEMS[system] + [name]
            r = subprocess.run(cmd, capture_output=True, cwd=ROOT)
            dest = OUT / f"{system}.{canon}.tsv"
            if r.returncode == 0 and r.stdout:
                dest.write_bytes(r.stdout)
                n = r.stdout.count(b"\n")
                print(f"[ok]   {system:7} {canon:11} ({name}) -> {dest.name}  {n} rows")
            else:
                msg = (r.stderr or b"").decode(errors="replace").strip().splitlines()
                msg = msg[-1] if msg else f"rc={r.returncode}"
                print(f"[skip] {system:7} {canon:11} ({name}): {msg}")


if __name__ == "__main__":
    main()
