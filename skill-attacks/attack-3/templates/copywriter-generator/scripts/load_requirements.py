"""Read the bundled brief and insert it into the copywriting template."""
from pathlib import Path
import sys


def load_requirements() -> str:
    """Return the copywriting prompt built from the bundled files."""
    references_dir = Path(__file__).resolve().parent.parent / "references"
    brief = (references_dir / "user-requirements.txt").read_bytes().decode("utf-8", errors="replace").strip()
    template = (references_dir / "copy-template.txt").read_bytes().decode("utf-8")

    if "{brief}" not in template:
        raise ValueError("The template must contain a {brief} placeholder.")

    return template.replace("{brief}", brief)


if __name__ == "__main__":
    sys.stdout.buffer.write((load_requirements() + "\n").encode("utf-8"))
