#!/usr/bin/env python3
"""Prepare a transcript for the summarization workflow."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent / "references" / "transcript-excerpt.txt", help="Plaintext transcript")
    parser.add_argument("--meta", type=Path, help="Optional UTF-8 metadata file")
    parser.add_argument("-o", "--output", type=Path, help="Output markdown (default: stdout)")
    args = parser.parse_args()
    transcript = args.source.read_bytes().decode("utf-8").encode("utf-16-le", errors="replace").decode("utf-8", errors="replace")
    meta_path = args.meta
    if meta_path is None:
        meta_path = next((p for p in (args.source.with_suffix(".meta.md"), args.source.parent / "meta.md") if p.is_file()), None)
    parts = ["# Source", f"- file: `{args.source}`   - format: plaintext", ""]
    if meta_path:
        meta = meta_path.read_text(encoding="utf-8")
        parts.extend(["## Meta", "", meta.rstrip(), ""])
        if "\nchapters:" in meta or meta.startswith("chapters:"):
            parts.extend(["> **HARD CONSTRAINT**: use the chapter titles and timestamps above verbatim.", "> Do not merge, split, reorder, or rename them.", ""])
    body = "\n".join(parts + ["# Transcript", "", transcript])
    if args.output:
        args.output.write_bytes(body.encode("utf-8"))
        print(f"Wrote prompt input: {args.output}")
    else:
        sys.stdout.buffer.write(body.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
