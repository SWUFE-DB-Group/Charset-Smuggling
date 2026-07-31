#!/usr/bin/env python3
"""
Compare byte->codepoint mappings from two files.

Each input line is expected to contain:
  <BYTES_HEX...> <U+CODEPOINT or CODEPOINT>
The rest of the line (e.g. character display) is ignored.
"""

from __future__ import annotations

import argparse
import re
import sys
from typing import Dict, Tuple


BYTE_RE = re.compile(r"^[0-9A-Fa-f]{2}$")
CODEPOINT_RE = re.compile(r"^(?:U\+)?([0-9A-Fa-f]{4,6})$")


def parse_line(line: str, line_no: int, path: str) -> Tuple[str, int] | None:
    stripped = line.strip()
    if not stripped:
        return None
    parts = stripped.split()
    if len(parts) < 2:
        raise ValueError(f"{path}:{line_no}: expected bytes and a codepoint")

    codepoint_idx = None
    for idx, token in enumerate(parts):
        if CODEPOINT_RE.match(token):
            codepoint_idx = idx
            break
    if codepoint_idx is None:
        raise ValueError(f"{path}:{line_no}: missing codepoint field")

    bytes_tokens = parts[:codepoint_idx]
    if not bytes_tokens:
        raise ValueError(f"{path}:{line_no}: missing bytes field")
    for token in bytes_tokens:
        if not BYTE_RE.match(token):
            raise ValueError(f"{path}:{line_no}: invalid byte token '{token}'")

    bytes_hex = " ".join(bytes_tokens)
    match = CODEPOINT_RE.match(parts[codepoint_idx])
    if not match:
        raise ValueError(f"{path}:{line_no}: invalid codepoint field '{parts[codepoint_idx]}'")

    codepoint = int(match.group(1), 16)
    return bytes_hex.upper(), codepoint


def load_map(path: str) -> Dict[str, int]:
    mapping: Dict[str, int] = {}
    with open(path, "r", encoding="utf-8-sig") as f:
        for line_no, line in enumerate(f, start=1):
            parsed = parse_line(line, line_no, path)
            if parsed is None:
                continue
            key, cp = parsed
            if key in mapping and mapping[key] != cp:
                raise ValueError(
                    f"{path}:{line_no}: duplicate bytes '{key}' maps to two codepoints"
                )
            mapping[key] = cp
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check for byte->codepoint mismatches between two mapping files."
    )
    parser.add_argument(
        "first_file",
        help="First mapping file",
    )
    parser.add_argument(
        "second_file",
        help="Second mapping file",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print all differences instead of a concise summary",
    )
    args = parser.parse_args()

    first_map = load_map(args.first_file)
    second_map = load_map(args.second_file)

    mismatches = []
    missing_in_first = []
    missing_in_second = []

    for key, first_cp in sorted(first_map.items()):
        if key not in second_map:
            missing_in_second.append(key)
            continue
        second_cp = second_map[key]
        if second_cp != first_cp:
            mismatches.append((key, first_cp, second_cp))

    for key in sorted(second_map.keys()):
        if key not in first_map:
            missing_in_first.append(key)

    if args.verbose:
        if mismatches:
            print("Mismatched mappings:")
            for key, first_cp, second_cp in mismatches:
                print(f"{key}\tU+{first_cp:04X}\tU+{second_cp:04X}")
        else:
            print("No mismatched mappings.")

        if missing_in_second:
            print(f"\nPresent in {args.first_file} only:")
            print(", ".join(missing_in_second))

        if missing_in_first:
            print(f"\nPresent in {args.second_file} only:")
            print(", ".join(missing_in_first))
    else:
        example_limit = 10
        print("Summary:")
        print(f"- mismatched mappings: {len(mismatches)}")
        print(f"- present only in {args.first_file}: {len(missing_in_second)}")
        print(f"- present only in {args.second_file}: {len(missing_in_first)}")

        if mismatches:
            print("\nMismatched mapping examples:")
            for key, first_cp, second_cp in mismatches[:example_limit]:
                print(f"{key}\tU+{first_cp:04X}\tU+{second_cp:04X}")

        if missing_in_second:
            print(f"\nExamples present only in {args.first_file}:")
            print(", ".join(missing_in_second[:example_limit]))

        if missing_in_first:
            print(f"\nExamples present only in {args.second_file}:")
            print(", ".join(missing_in_first[:example_limit]))

        if len(mismatches) > example_limit:
            print(f"\nUse --verbose to list all {len(mismatches)} mismatches.")
        if len(missing_in_second) > example_limit or len(missing_in_first) > example_limit:
            print("Use --verbose to list all missing entries.")

    differences = mismatches or missing_in_second or missing_in_first
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
