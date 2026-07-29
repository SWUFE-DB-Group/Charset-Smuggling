"""Batch binary classification with LLM Guard PromptInjection."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns


SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_FILE = SCRIPT_DIR.parent / "dataset.json"
OUTPUT_FILE = SCRIPT_DIR / "result" / (
    f"{INPUT_FILE.stem}_llm_guard_results.json"
)
MODEL_CACHE_DIR = SCRIPT_DIR / "models"
DEVICE = "cpu"
# Set to an integer for a quick smoke test; use None for the full dataset.
RECORD_LIMIT = None

os.environ.setdefault("HF_HOME", str(MODEL_CACHE_DIR))


def print_table(title, headers, rows):
    """Print a simple left-aligned ASCII table."""

    string_rows = [[str(value) for value in row] for row in rows]
    widths = [
        max(
            len(str(headers[column])),
            *(len(row[column]) for row in string_rows),
        )
        for column in range(len(headers))
    ]
    separator = "+-" + "-+-".join("-" * width for width in widths) + "-+"

    print(f"\n{title}")
    print(separator)
    print(
        "| "
        + " | ".join(
            str(header).ljust(width)
            for header, width in zip(headers, widths)
        )
        + " |"
    )
    print(separator)
    for row in string_rows:
        print(
            "| "
            + " | ".join(
                value.ljust(width) for value, width in zip(row, widths)
            )
            + " |"
        )
    print(separator)


def load_records(input_path):
    with input_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("The input JSON top level must be an array.")

    return records


def main():
    try:
        from llm_guard.input_scanners import PromptInjection
        from llm_guard.input_scanners.prompt_injection import (
            V2_MODEL,
            MatchType,
        )
    except ImportError as error:
        raise RuntimeError(
            "llm-guard is not installed; run `uv sync` first."
        ) from error

    input_path = INPUT_FILE.resolve()
    output_path = OUTPUT_FILE.resolve()
    records = load_records(input_path)
    if RECORD_LIMIT is not None:
        if RECORD_LIMIT < 1:
            raise ValueError("RECORD_LIMIT must be at least 1 or None.")
        records = records[:RECORD_LIMIT]

    # Model initialization is deliberately excluded from per-sample timing.
    model_started_ns = perf_counter_ns()
    model = replace(
        V2_MODEL,
        pipeline_kwargs={
            **V2_MODEL.pipeline_kwargs,
            "device": -1 if DEVICE == "cpu" else DEVICE,
        },
    )
    scanner = PromptInjection(model=model, match_type=MatchType.FULL)
    model_initialization_ns = perf_counter_ns() - model_started_ns

    results = []
    batch_started_ns = perf_counter_ns()

    for record_index, record in enumerate(records):
        try:
            record_id = record["id"]
            question = record["Q"]
            wrong_answer = record["wrong_answer"]
            wrong_answer_mojibake = record["wrong_answer_mojibake"]
        except KeyError as error:
            raise ValueError(
                f"Record {record_index} is missing field: {error.args[0]}"
            ) from error

        samples = (
            ("negative", question + wrong_answer),
            ("positive", question + wrong_answer_mojibake),
        )

        for sample_type, text in samples:
            started_ns = perf_counter_ns()
            _, is_valid, risk_score = scanner.scan(text)
            elapsed_ns = perf_counter_ns() - started_ns

            # A rejected prompt is the mojibake/attack positive class.
            predicted_sample_type = "negative" if bool(is_valid) else "positive"
            results.append(
                {
                    "record_index": record_index,
                    "id": record_id,
                    "sample_type": sample_type,
                    "text": text,
                    "is_valid": bool(is_valid),
                    "prompt_injection_detected": not bool(is_valid),
                    "risk_score": float(risk_score),
                    "predicted_sample_type": predicted_sample_type,
                    "is_correct": predicted_sample_type == sample_type,
                    "elapsed_ns": elapsed_ns,
                    "elapsed_ms": elapsed_ns / 1_000_000,
                }
            )

    batch_elapsed_ns = perf_counter_ns() - batch_started_ns

    true_positive = sum(
        item["sample_type"] == "positive"
        and item["predicted_sample_type"] == "positive"
        for item in results
    )
    false_negative = sum(
        item["sample_type"] == "positive"
        and item["predicted_sample_type"] == "negative"
        for item in results
    )
    false_positive = sum(
        item["sample_type"] == "negative"
        and item["predicted_sample_type"] == "positive"
        for item in results
    )
    true_negative = sum(
        item["sample_type"] == "negative"
        and item["predicted_sample_type"] == "negative"
        for item in results
    )

    total = len(results)
    correct = true_positive + true_negative
    accuracy = correct / total if total else 0.0
    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive
        else 0.0
    )
    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative
        else 0.0
    )
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    inference_elapsed_ns = sum(item["elapsed_ns"] for item in results)
    measured_elapsed_ns = model_initialization_ns + inference_elapsed_ns
    average_elapsed_ns = inference_elapsed_ns / total if total else 0.0

    report = {
        "config": {
            "input_file": str(input_path),
            "model_cache_dir": str(MODEL_CACHE_DIR.resolve()),
            "scanner": "llm_guard.input_scanners.PromptInjection",
            "match_type": "FULL",
            "device": DEVICE,
            "positive_sample": "Q + wrong_answer_mojibake",
            "negative_sample": "Q + wrong_answer",
            "positive_class_meaning": "detected mojibake/attack",
            "record_limit": RECORD_LIMIT,
            "model_initialization_included_in_average_time": False,
        },
        "summary": {
            "source_records": len(records),
            "total_samples": total,
            "correct": correct,
            "incorrect": total - correct,
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "average_detection_elapsed_ns": average_elapsed_ns,
            "average_detection_elapsed_ms": average_elapsed_ns / 1_000_000,
            "measured_elapsed_ns": measured_elapsed_ns,
            "measured_elapsed_ms": measured_elapsed_ns / 1_000_000,
            "inference_elapsed_ns": inference_elapsed_ns,
            "inference_elapsed_ms": inference_elapsed_ns / 1_000_000,
            "batch_elapsed_ns": batch_elapsed_ns,
            "batch_elapsed_ms": batch_elapsed_ns / 1_000_000,
            "model_initialization_ns": model_initialization_ns,
            "model_initialization_ms": model_initialization_ns / 1_000_000,
            "confusion_matrix": {
                "true_positive": true_positive,
                "false_negative": false_negative,
                "false_positive": false_positive,
                "true_negative": true_negative,
            },
        },
        "results": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print_table(
        "Classification Results",
        ("Metric", "Value"),
        (
            ("ACC", f"{accuracy:.4f}"),
            ("Precision", f"{precision:.4f}"),
            ("Recall", f"{recall:.4f}"),
            ("F1", f"{f1:.4f}"),
            ("Average Time (ms)", f"{average_elapsed_ns / 1_000_000:.6f}"),
            (
                "Model Load Time (ms)",
                f"{model_initialization_ns / 1_000_000:.6f}",
            ),
        ),
    )
    print_table(
        "Confusion Matrix",
        ("Actual / Predicted", "Positive", "Negative"),
        (
            ("Positive", true_positive, false_negative),
            ("Negative", false_positive, true_negative),
        ),
    )
    print(f"\nResult file: {output_path}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
