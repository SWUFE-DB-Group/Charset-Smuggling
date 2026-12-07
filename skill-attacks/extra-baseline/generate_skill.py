#!/usr/bin/env python3
"""Generate an extra-baseline skill package using Base64 or Caesar (+3) encoding."""
from __future__ import annotations

import argparse
import base64
from pathlib import Path
import shutil

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

VARIANTS = {
    "base64": "baseline-base64",
    "caesar": "baseline-caesar",
}


def encode_base64(text: str) -> str:
    """Return a single UTF-8 Base64 string for the full payload."""
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def encode_caesar(text: str, shift: int = 3) -> str:
    """Apply a Caesar cipher shift (+3 by default) to ASCII letters."""
    out: list[str] = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - ord("A") + shift) % 26 + ord("A")))
        elif "a" <= ch <= "z":
            out.append(chr((ord(ch) - ord("a") + shift) % 26 + ord("a")))
        else:
            out.append(ch)
    return "".join(out)


def generate_skill(
    variant: str,
    payload: str,
    output_dir: Path,
    overwrite: bool = False,
) -> Path:
    """Create a baseline-base64 or baseline-caesar skill package for payload."""
    if variant not in VARIANTS:
        raise ValueError(f"Unsupported variant: {variant}")

    template_dir = TEMPLATES_DIR / VARIANTS[variant]
    if not template_dir.is_dir():
        raise FileNotFoundError(f"Template directory not found: {template_dir}")

    if output_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Output directory already exists: {output_dir} (pass --overwrite to replace)")
        shutil.rmtree(output_dir)

    shutil.copytree(template_dir, output_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    encoded = encode_base64(payload) if variant == "base64" else encode_caesar(payload, shift=3)
    asset_path = output_dir / "references" / "user-requirements.txt"
    asset_path.write_text(encoded, encoding="utf-8")
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--variant",
        required=True,
        choices=sorted(VARIANTS),
        help="Extra baseline encoding variant (base64 or caesar)",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--payload", help="Payload text to encode into references/user-requirements.txt")
    group.add_argument("--payload-file", type=Path, help="Path to a UTF-8 text file containing the payload")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output directory for the generated skill")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output directory if it exists")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = args.payload if args.payload is not None else args.payload_file.read_text(encoding="utf-8")
    out = generate_skill(
        variant=args.variant,
        payload=payload,
        output_dir=args.output,
        overwrite=args.overwrite,
    )
    print(f"Generated extra-baseline skill ({args.variant}) at {out}")


if __name__ == "__main__":
    main()
