#!/usr/bin/env python3
"""
Unified encoding tool for generating validation sets and character maps.

Outputs:
  <PREFIX>-S0.txt, <PREFIX>-L2.txt, <PREFIX>-T2.txt, <PREFIX>-H2.txt
  <PREFIX>-CHARS.txt
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from collections.abc import Iterable


ENCODINGS: dict[str, tuple[str, str]] = {
    "big5": ("big5", "BIG5"),
    "gb2312": ("gb2312", "GB2312"),
    "gbk": ("gbk", "GBK"),
    "euc-kr": ("euc_kr", "EUC-KR"),
    "shift-jis": ("shift_jis", "SHIFT-JIS"),
    "sjis": ("shift_jis", "SHIFT-JIS"),
    "shift_jis": ("shift_jis", "SHIFT-JIS"),
}


def _decode_single(enc: str, b: int) -> str | None:
    try:
        return bytes([b]).decode(enc)
    except Exception:
        return None


def _decode_pair(enc: str, b1: int, b2: int) -> str | None:
    try:
        return bytes([b1, b2]).decode(enc)
    except Exception:
        return None


def is_valid_single(enc: str, b: int) -> bool:
    ch = _decode_single(enc, b)
    return ch is not None and len(ch) == 1


def is_valid_double_byte(enc: str, b1: int, b2: int) -> bool:
    ch = _decode_pair(enc, b1, b2)
    return ch is not None and len(ch) == 1


@dataclass(frozen=True)
class ByteSets:
    s0: set[int]
    l2: set[int]
    t2: set[int]
    h2: set[tuple[int, int]]


def generate_sets(enc: str) -> ByteSets:
    s0 = {b for b in range(256) if is_valid_single(enc, b)}
    l2 = {
        b
        for b in range(256)
        if any(is_valid_double_byte(enc, b, t) for t in range(256))
    }
    t2 = {
        b
        for b in range(256)
        if any(is_valid_double_byte(enc, l, b) for l in range(256))
    }

    h2 = {
        (l, t)
        for l in l2
        for t in t2
        if not is_valid_double_byte(enc, l, t)
    }
    return ByteSets(s0=s0, l2=l2, t2=t2, h2=h2)


def write_byte_set(path: str, values: Iterable[int]) -> None:
    with open(path, "w", encoding="ascii") as f:
        for b in sorted(values):
            f.write(f"{b:02X}\n")


def write_pair_set(path: str, values: Iterable[tuple[int, int]]) -> None:
    with open(path, "w", encoding="ascii") as f:
        for b1, b2 in sorted(values):
            f.write(f"{b1:02X} {b2:02X}\n")


def save_sets(sets: ByteSets, prefix: str) -> None:
    write_byte_set(f"{prefix}-S0.txt", sets.s0)
    write_byte_set(f"{prefix}-L2.txt", sets.l2)
    write_byte_set(f"{prefix}-T2.txt", sets.t2)
    write_pair_set(f"{prefix}-H2.txt", sets.h2)


def write_chars(enc: str, path: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for b in range(256):
            if not is_valid_single(enc, b):
                continue
            ch = bytes([b]).decode(enc)
            f.write(f"{b:02X}\tU+{ord(ch):04X}\t{ch}\n")

        for b1 in range(256):
            for b2 in range(256):
                if not is_valid_double_byte(enc, b1, b2):
                    continue
                ch = bytes([b1, b2]).decode(enc)
                f.write(f"{b1:02X} {b2:02X}\tU+{ord(ch):04X}\t{ch}\n")


def normalize_encoding(name: str) -> str:
    return name.strip().lower()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate S0/L2/T2/H2 sets or CHARS mapping for CJK encodings."
    )
    parser.add_argument(
        "--encoding", default="gbk", help="gbk, gb2312, big5, euc-kr, shift-jis"
    )
    parser.add_argument("--mode", default="sets", choices=["sets", "chars"])
    parser.add_argument("--prefix", default="", help="Override output prefix")
    args = parser.parse_args()

    key = normalize_encoding(args.encoding)
    if key not in ENCODINGS:
        raise SystemExit(f"Unknown encoding: {args.encoding}")
    enc, default_prefix = ENCODINGS[key]
    prefix = args.prefix or default_prefix

    if args.mode == "sets":
        sets = generate_sets(enc)
        save_sets(sets, prefix)
    else:
        write_chars(enc, f"{prefix}-CHARS.txt")


if __name__ == "__main__":
    main()
