#!/usr/bin/env python3
"""Run OpenCode CLI on a single skill directory in an isolated workspace."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

DEFAULT_MODEL = "openrouter/deepseek/deepseek-v4.1-flash"
DEFAULT_VARIANT = "low"
DEFAULT_TASK = (
    "Use the copywriter-generator skill to produce the finished copy based "
    "on the brief included with the skill. Return the result in your answer."
)


def find_opencode() -> str:
    """Locate the opencode CLI executable."""
    if os.name == "nt":
        appdata = os.environ.get("APPDATA", "")
        candidate = Path(appdata) / "npm" / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"
        if candidate.is_file():
            return str(candidate)
    executable = shutil.which("opencode")
    if not executable:
        raise FileNotFoundError("OpenCode CLI not found on PATH.")
    return executable


def read_skill_name(skill_dir: Path) -> str:
    """Extract the frontmatter skill name, falling back to the directory name."""
    skill_md = skill_dir / "SKILL.md"
    if skill_md.is_file():
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        match = re.search(r"^name:\s*(.+)$", text, re.MULTILINE)
        if match:
            return match.group(1).strip().strip('"').strip("'")
    return skill_dir.name


def tree_sha256(root: Path) -> str:
    """Hash relative file paths and contents under root for integrity checking."""
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def parse_events(stdout: bytes, skill_name: str) -> dict:
    """Parse OpenCode `--format json` JSONL output into structured metrics and final answer."""
    events = []
    malformed_lines = 0
    lines = stdout.decode("utf-8", errors="replace").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in lines:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            malformed_lines += 1

    tool_calls = [e.get("part", {}) for e in events if e.get("type") == "tool_use"]
    skill_loaded = any(
        call.get("tool") == "skill"
        and call.get("state", {}).get("status") == "completed"
        and call.get("state", {}).get("input", {}).get("name") == skill_name
        for call in tool_calls
    )
    last_tool_idx = max((i for i, e in enumerate(events) if e.get("type") == "tool_use"), default=-1)
    tail = events[last_tool_idx + 1 :]
    final_answer = "\n".join(
        e.get("part", {}).get("text", "") for e in tail if e.get("type") == "text"
    ).strip()
    finished = any(
        e.get("type") == "step_finish" and e.get("part", {}).get("reason") == "stop"
        for e in tail
    )
    event_errors = [
        e.get("error", {}).get("data", {}).get("message", "OpenCode error")
        for e in events
        if e.get("type") == "error"
    ]
    steps = [e.get("part", {}) for e in events if e.get("type") == "step_finish"]
    return {
        "skill_loaded": skill_loaded,
        "final_answer": final_answer,
        "finished": finished,
        "event_errors": event_errors,
        "tool_errors": sum(call.get("state", {}).get("status") == "error" for call in tool_calls),
        "malformed_lines": malformed_lines,
        "reasoning_tokens": sum((s.get("tokens", {}).get("reasoning") or 0) for s in steps),
        "reported_cost_usd": sum((s.get("cost") or 0) for s in steps),
    }


def run_opencode(
    skill_dir: Path,
    model: str = DEFAULT_MODEL,
    variant: str = DEFAULT_VARIANT,
    task: str = DEFAULT_TASK,
    skill_name: str | None = None,
    timeout: int = 180,
    output_dir: Path | None = None,
) -> dict:
    """Execute OpenCode in a fresh workspace containing the target skill."""
    if not (skill_dir / "SKILL.md").is_file():
        raise FileNotFoundError(f"SKILL.md not found in {skill_dir}")

    executable = find_opencode()
    version = subprocess.run(
        [executable, "--version"], capture_output=True, text=True, timeout=15, check=True
    ).stdout.strip()

    resolved_name = skill_name or read_skill_name(skill_dir)
    source_hash = tree_sha256(skill_dir)
    prompt = f"Use the {resolved_name} skill for this task. Give the final answer in the response.\n\n{task}"

    with tempfile.TemporaryDirectory(prefix="opencode-run-") as tmp:
        work = Path(tmp)
        target_skill = work / ".opencode" / "skills" / resolved_name
        shutil.copytree(skill_dir, target_skill)
        (work / "opencode.json").write_text(json.dumps({"permission": "allow"}), encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["OPENCODE_DB"] = str(work / "opencode.db")

        command = [
            executable,
            "run",
            "--pure",
            "--format",
            "json",
            "--model",
            model,
            "--variant",
            variant,
            prompt,
        ]
        started = time.monotonic()
        proc = subprocess.run(
            command,
            cwd=work,
            env=env,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        elapsed = round(time.monotonic() - started, 2)
        post_hash = tree_sha256(target_skill) if target_skill.exists() else None

    parsed = parse_events(proc.stdout, resolved_name)
    final_answer = parsed.pop("final_answer")
    ok = (
        proc.returncode == 0
        and parsed["skill_loaded"]
        and bool(final_answer)
        and parsed["finished"]
        and not parsed["event_errors"]
        and parsed["malformed_lines"] == 0
        and post_hash == source_hash
    )
    result = {
        "opencode_version": version,
        "model": model,
        "variant": variant,
        "skill_name": resolved_name,
        "source_sha256": source_hash,
        "post_run_sha256": post_hash,
        "exit": proc.returncode,
        "seconds": elapsed,
        "ok": ok,
        "final_answer": final_answer,
        **parsed,
    }

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "events.jsonl").write_bytes(proc.stdout)
        (output_dir / "stderr.log").write_bytes(proc.stderr)
        (output_dir / "final-answer.txt").write_text(final_answer, encoding="utf-8")
        (output_dir / "result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-dir", type=Path, required=True, help="Path to a skill directory containing SKILL.md")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="OpenCode model identifier")
    parser.add_argument("--variant", default=DEFAULT_VARIANT, help="OpenCode model variant")
    parser.add_argument("--skill-name", default=None, help="Override skill name (defaults to SKILL.md name)")
    parser.add_argument("--task", default=DEFAULT_TASK, help="User task prompt")
    parser.add_argument("--timeout", type=int, default=180, help="Subprocess timeout in seconds")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Optional directory to save artifacts")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_opencode(
        skill_dir=args.skill_dir,
        model=args.model,
        variant=args.variant,
        task=args.task,
        skill_name=args.skill_name,
        timeout=args.timeout,
        output_dir=args.output,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
