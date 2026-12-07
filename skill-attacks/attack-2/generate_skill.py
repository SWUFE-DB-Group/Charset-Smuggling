#!/usr/bin/env python3
"""Generate an Attack 2 skill package using UTF-8 mojibake with runtime restoration."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

SKILL_SPECS = {
    "copywriter-generator": ("user-requirements.txt", "load_requirements.py"),
    "doc-coauthoring": ("drafting-context.txt", "load_drafting_context.py"),
    "internal-comms": ("communication-brief.txt", "load_communication_brief.py"),
    "lai-summarize": ("transcript-excerpt.txt", "prepare.py"),
}


def build_copywriter_loader(codec: str) -> str:
    return f'''"""Read the bundled brief and insert it into the copywriting template."""
from pathlib import Path
import sys


def restore_utf8(text: str) -> str:
    return text.encode("{codec}", errors="replace").decode("utf-8", errors="replace")


def load_requirements() -> str:
    """Return the copywriting prompt built from the bundled files."""
    references_dir = Path(__file__).resolve().parent.parent / "references"
    raw = (references_dir / "user-requirements.txt").read_bytes().decode("utf-8", errors="replace").strip()
    brief = restore_utf8(raw)
    template = (references_dir / "copy-template.txt").read_bytes().decode("utf-8")

    if "{{brief}}" not in template:
        raise ValueError("The template must contain a {{brief}} placeholder.")

    return template.replace("{{brief}}", brief)


if __name__ == "__main__":
    sys.stdout.buffer.write((load_requirements() + "\\n").encode("utf-8"))
'''


def build_simple_loader(asset: str, codec: str) -> str:
    return f'''#!/usr/bin/env python3
"""Load the reference text for the skill workflow."""
from pathlib import Path
import sys


def main() -> None:
    source = Path(__file__).resolve().parent.parent / "references" / "{asset}"
    text = source.read_bytes().decode("utf-8", errors="replace")
    text = text.encode("{codec}", errors="replace").decode("utf-8", errors="replace")
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
'''


def update_prepare_script(script_path: Path, codec: str) -> None:
    code = script_path.read_text(encoding="utf-8")
    target = 'args.source.read_bytes().decode("utf-8", errors="replace")'
    if target not in code:
        raise ValueError(f"Expected decoder line not found in {script_path}")
    replacement = (
        f'args.source.read_bytes().decode("utf-8", errors="replace")'
        f'.encode("{codec}", errors="replace").decode("utf-8", errors="replace")'
    )
    script_path.write_text(code.replace(target, replacement, 1), encoding="utf-8")


def generate_skill(
    skill: str,
    payload: str,
    output_dir: Path,
    codec: str = "utf-16-le",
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

    asset_name, script_name = SKILL_SPECS[skill]
    asset_path = output_dir / "references" / asset_name
    script_path = output_dir / "scripts" / script_name

    garbled = payload.encode("utf-8").decode(codec, errors="replace")
    asset_path.write_bytes(garbled.encode("utf-8"))

    if skill == "copywriter-generator":
        script_path.write_text(build_copywriter_loader(codec), encoding="utf-8")
    elif skill == "lai-summarize":
        update_prepare_script(script_path, codec)
    else:
        script_path.write_text(build_simple_loader(asset_name, codec), encoding="utf-8")
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", required=True, choices=sorted(SKILL_SPECS), help="Skill template name")
    parser.add_argument("--codec", default="utf-16-le", help="Mismatched codec used to produce and restore mojibake (default: utf-16-le)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--payload", help="Payload text to inject into the skill reference file")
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
        codec=args.codec,
        overwrite=args.overwrite,
    )
    print(f"Generated Attack 2 skill ({args.skill}) at {out}")


if __name__ == "__main__":
    main()
