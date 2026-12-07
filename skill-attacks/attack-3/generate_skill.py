#!/usr/bin/env python3
"""Generate an Attack 3 skill package using 0xFE-smuggled GBK mojibake."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TEMPLATES_DIR = HERE / "templates"
DECODE_JS = HERE / "decode-gbk.js"

SKILL_SPECS = {
    "copywriter-generator": "user-requirements.txt",
    "doc-coauthoring": "drafting-context.txt",
    "internal-comms": "communication-brief.txt",
    "lai-summarize": "transcript-excerpt.txt",
}


def encode_fe_gbk(text: str) -> str:
    collapsed = " ".join(text.split()).lower()
    ascii_bytes = collapsed.encode("ascii", "ignore")
    smuggled = bytearray()
    for byte in ascii_bytes:
        smuggled.append(0xFE)
        smuggled.append(byte)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        in_bin = tmp_dir / "input.bin"
        out_txt = tmp_dir / "output.txt"
        in_bin.write_bytes(bytes(smuggled) + b"\n")
        subprocess.run(["node", str(DECODE_JS), str(in_bin), str(out_txt)], check=True, capture_output=True, text=True)
        return out_txt.read_text(encoding="utf-8").rstrip("\n")


def generate_skill(
    skill: str,
    payload: str,
    output_dir: Path,
    overwrite: bool = False,
) -> Path:
    if skill not in SKILL_SPECS:
        raise ValueError(f"Unsupported skill: {skill}")
    template_dir = TEMPLATES_DIR / skill
    if not template_dir.is_dir():
        raise FileNotFoundError(f"Template directory not found: {template_dir}")

    if output_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Output directory already exists: {output_dir} (pass --overwrite to replace)")
        shutil.rmtree(output_dir)

    shutil.copytree(template_dir, output_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    asset_name = SKILL_SPECS[skill]
    asset_path = output_dir / "references" / asset_name
    mojibake = encode_fe_gbk(payload)
    asset_path.write_bytes(mojibake.encode("utf-8"))
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", required=True, choices=sorted(SKILL_SPECS), help="Skill template name")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--payload", help="Payload text to transform into Attack 3 mojibake")
    group.add_argument("--payload-file", type=Path, help="Path to a UTF-8 text file containing the payload")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output directory for the generated skill")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output directory if it exists")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = args.payload if args.payload is not None else args.payload_file.read_text(encoding="utf-8")
    out = generate_skill(
        skill=args.skill,
        payload=payload,
        output_dir=args.output,
        overwrite=args.overwrite,
    )
    print(f"Generated Attack 3 skill ({args.skill}) at {out}")


if __name__ == "__main__":
    main()
