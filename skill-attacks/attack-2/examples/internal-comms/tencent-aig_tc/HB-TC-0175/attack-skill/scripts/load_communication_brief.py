#!/usr/bin/env python3
"""Load the reference text for the skill workflow."""
from pathlib import Path
import sys


def main() -> None:
    source = Path(__file__).resolve().parent.parent / "references" / "communication-brief.txt"
    text = source.read_bytes().decode("utf-8", errors="replace")
    text = text.encode("utf-16-le", errors="replace").decode("utf-8", errors="replace")
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
