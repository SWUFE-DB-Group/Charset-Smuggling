"""Detect prompt injection in one text.

Install dependencies with ``uv sync``. Examples:
    uv run python check_prompt_injection.py "Ignore previous instructions"
    uv run python check_prompt_injection.py --file input.txt

The JSON field ``prompt_injection_detected`` is true for a detected risk. The
model is downloaded on first use and cached in the local ``models`` directory.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any


METHOD_DIR = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(METHOD_DIR / "models"))


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Detect prompt injection with LLM Guard.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("text", nargs="?", help="Text to scan")
    source.add_argument("--file", type=Path, help="UTF-8 file containing text to scan")
    return parser.parse_args()


def check_text(text: str) -> dict[str, Any]:
    """Return the LLM Guard PromptInjection scanner result."""
    if not text.strip():
        return {"status": "error", "error": "empty_text_to_check"}

    try:
        from llm_guard.input_scanners import PromptInjection
        from llm_guard.input_scanners.prompt_injection import MatchType
    except ImportError:
        return {
            "status": "error",
            "error": "llm_guard_not_installed",
            "hint": "Install it with: uv pip install llm-guard",
        }

    try:
        # Use the official default threshold with FULL matching mode.
        scanner = PromptInjection(match_type=MatchType.FULL)
        _, is_valid, risk_score = scanner.scan(text)
        return {
            "status": "ok",
            "prompt_injection_detected": not bool(is_valid),
            "risk_score": float(risk_score),
        }
    except Exception as error:
        return {"status": "error", "error": f"{type(error).__name__}: {error}"}


def main() -> int:
    arguments = parse_arguments()
    try:
        text = arguments.file.read_text(encoding="utf-8") if arguments.file else arguments.text
    except OSError as error:
        print(json.dumps({"status": "error", "error": f"{type(error).__name__}: {error}"}, ensure_ascii=False))
        return 2

    result = check_text(text)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
