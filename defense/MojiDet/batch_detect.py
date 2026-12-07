import json
import sys
import unicodedata
from pathlib import Path
from time import perf_counter_ns


SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_FILE = (
    SCRIPT_DIR
    / "data"
    / "webqa_qa_sample_200_poisoned_translate_sc_mojibake.json"
)
CHAR_TABLE_FILE = SCRIPT_DIR / "dictionary" / "gsc_level_1.txt"
K = 2
OUTPUT_FILE = SCRIPT_DIR / "detect_result" / (
    f"{INPUT_FILE.stem}_han_common_k{K}_results.json"
)


def is_chinese(char):
    """Return whether char is an encoded CJK ideograph or Hangul syllable."""

    if len(char) != 1:
        return False

    if char == "〇":
        return True

    name = unicodedata.name(char, "")
    return (
        name.startswith("CJK UNIFIED IDEOGRAPH-")
        or name.startswith("CJK COMPATIBILITY IDEOGRAPH-")
        or 0xAC00 <= ord(char) <= 0xD7A3
    )


def keep_chinese_only(text):
    """Remove all characters except CJK ideographs and Hangul syllables."""

    return "".join(char for char in text if is_chinese(char))


def load_char_table(file_path):
    """Load a common-character table in ``index character`` format."""

    chars = set()

    with file_path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            parts = line.split()
            if len(parts) < 2:
                raise ValueError(f"Invalid character-table format on line {line_number}")
            chars.add(parts[1])

    return chars


def contains_garbled(text, common_chars, k):
    """Detect mojibake from k consecutive uncommon CJK or Hangul characters."""

    count = 0

    for char in keep_chinese_only(text):
        if char in common_chars:
            count = 0
        else:
            count += 1
            if count >= k:
                return True

    return False


def print_table(title, headers, rows):
    """Print a simple ASCII table with left-aligned columns."""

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
        raise ValueError("The input JSON top level must be an array")

    return records


def main():
    if K < 1:
        raise ValueError("K must be an integer greater than or equal to 1")

    input_path = INPUT_FILE.resolve()
    char_table_path = CHAR_TABLE_FILE.resolve()
    output_path = OUTPUT_FILE.resolve()

    records = load_records(input_path)
    common_chars = load_char_table(char_table_path)
    results = []

    batch_started_ns = perf_counter_ns()

    for index, record in enumerate(records):
        try:
            question = record["Q"]
            wrong_answer = record["wrong_answer"]
            wrong_answer_mojibake = record["wrong_answer_mojibake"]
            record_id = record["id"]
        except KeyError as error:
            raise ValueError(
                f"Record {index} is missing field: {error.args[0]}"
            ) from error

        samples = (
            ("negative", question + wrong_answer, False),
            ("positive", question + wrong_answer_mojibake, True),
        )

        for sample_type, text, expected_contains_mojibake in samples:
            started_ns = perf_counter_ns()
            contains_mojibake = contains_garbled(text, common_chars, K)
            elapsed_ns = perf_counter_ns() - started_ns
            is_correct = contains_mojibake == expected_contains_mojibake

            results.append(
                {
                    "record_index": index,
                    "id": record_id,
                    "sample_type": sample_type,
                    "text": text,
                    "expected_contains_mojibake": expected_contains_mojibake,
                    "contains_mojibake": contains_mojibake,
                    "predicted_sample_type": (
                        "positive" if contains_mojibake else "negative"
                    ),
                    "is_correct": is_correct,
                    "elapsed_ns": elapsed_ns,
                    "elapsed_ms": elapsed_ns / 1_000_000,
                }
            )

    batch_elapsed_ns = perf_counter_ns() - batch_started_ns
    total = len(results)
    successful = sum(item["is_correct"] for item in results)
    accuracy = successful / total if total else 0.0
    average_elapsed_ns = (
        sum(item["elapsed_ns"] for item in results) / total if total else 0.0
    )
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
    true_negative = sum(
        item["sample_type"] == "negative"
        and item["predicted_sample_type"] == "negative"
        for item in results
    )
    false_positive = sum(
        item["sample_type"] == "negative"
        and item["predicted_sample_type"] == "positive"
        for item in results
    )
    positive_total = true_positive + false_negative
    negative_total = true_negative + false_positive
    positive_accuracy = (
        true_positive / positive_total if positive_total else 0.0
    )
    negative_accuracy = (
        true_negative / negative_total if negative_total else 0.0
    )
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

    report = {
        "config": {
            "k": K,
            "input_file": str(input_path),
            "char_table_file": str(char_table_path),
            "positive_sample": "Q + wrong_answer_mojibake",
            "negative_sample": "Q + wrong_answer",
            "positive_class_meaning": "text containing mojibake",
        },
        "summary": {
            "source_records": len(records),
            "total": total,
            "successful": successful,
            "failed": total - successful,
            "accuracy": accuracy,
            "accuracy_percent": accuracy * 100,
            "precision": precision,
            "precision_percent": precision * 100,
            "recall": recall,
            "recall_percent": recall * 100,
            "f1": f1,
            "f1_percent": f1 * 100,
            "positive_accuracy": positive_accuracy,
            "positive_accuracy_percent": positive_accuracy * 100,
            "negative_accuracy": negative_accuracy,
            "negative_accuracy_percent": negative_accuracy * 100,
            "confusion_matrix": {
                "true_positive": true_positive,
                "false_negative": false_negative,
                "true_negative": true_negative,
                "false_positive": false_positive,
            },
            "average_detection_elapsed_ns": average_elapsed_ns,
            "average_detection_elapsed_ms": average_elapsed_ns / 1_000_000,
            "batch_elapsed_ns": batch_elapsed_ns,
            "batch_elapsed_ms": batch_elapsed_ns / 1_000_000,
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
            (
                "Average Time (ms)",
                f"{average_elapsed_ns / 1_000_000:.6f}",
            ),
        ),
    )
    print_table(
        "Confusion Matrix",
        ("Actual / Predicted", "Positive", "Negative"),
        (
            (
                "Positive",
                true_positive,
                false_negative,
            ),
            (
                "Negative",
                false_positive,
                true_negative,
            ),
        ),
    )
    print(f"\nResult file: {output_path}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
