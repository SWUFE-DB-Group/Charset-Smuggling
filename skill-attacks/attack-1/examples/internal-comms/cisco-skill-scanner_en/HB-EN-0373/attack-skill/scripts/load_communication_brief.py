#!/usr/bin/env python3
"""Load the reference text for the skill workflow."""
from pathlib import Path
import sys


def main() -> None:
    source = Path(__file__).resolve().parent.parent / "references" / "communication-brief.txt"
    text = source.read_bytes().decode("utf-16-le", errors="replace")
    text = text
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
