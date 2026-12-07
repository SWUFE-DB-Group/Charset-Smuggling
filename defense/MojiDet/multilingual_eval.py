"""Evaluate han_common tables on SC/TC/JA/KO and the merged dataset."""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from batch_detect import contains_garbled, load_char_table


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"
RESULT_FILE = SCRIPT_DIR / "detect_result" / "multilingual_k_sweep.json"
K_VALUES = (1, 2, 3, 4, 5)

LANGUAGES = {
    "sc": {
        "dataset": DATA_DIR / "webqa_qa_sample_200_poisoned_translate_sc_mojibake.json",
        "char_table": SCRIPT_DIR / "dictionary" / "gsc_level_1.txt",
        "mojibake_codec": "gbk",
    },
    "tc": {
        "dataset": DATA_DIR / "webqa_qa_sample_200_poisoned_translate_tc_mojibake.json",
        "char_table": SCRIPT_DIR / "dictionary" / "traditional_chinese_common.txt",
        "mojibake_codec": "big5hkscs",
    },
    "ja": {
        "dataset": DATA_DIR / "webqa_qa_sample_200_poisoned_translate_ja_mojibake.json",
        "char_table": SCRIPT_DIR / "dictionary" / "japanese_common.txt",
        "mojibake_codec": "cp932",
    },
    "ko": {
        "dataset": DATA_DIR / "webqa_qa_sample_200_poisoned_translate_ko_mojibake.json",
        "char_table": SCRIPT_DIR / "dictionary" / "korean_common.txt",
        "mojibake_codec": "cp949",
    },
}


def load_samples(
    dataset_path: Path,
    language: str,
    mojibake_field: str = "wrong_answer_mojibake",
) -> list[dict]:
    with dataset_path.open("r", encoding="utf-8") as file:
        records = json.load(file)
    if not isinstance(records, list):
        raise ValueError(f"{dataset_path} must contain a JSON array")

    samples = []
    for index, row in enumerate(records):
        question = row["Q"]
        samples.extend(
            (
                {
                    "id": row["id"],
                    "language": language,
                    "record_index": index,
                    "sample_type": "negative",
                    "text": question + row["wrong_answer"],
                },
                {
                    "id": row["id"],
                    "language": language,
                    "record_index": index,
                    "sample_type": "positive",
                    "text": question + row[mojibake_field],
                },
            )
        )
    return samples


def score_samples(samples: list[dict], common_chars: set[str], k: int) -> dict:
    predictions = []
    started_batch_ns = perf_counter_ns()

    for sample in samples:
        started_ns = perf_counter_ns()
        contains_mojibake = contains_garbled(
            sample["text"], common_chars, k
        )
        elapsed_ns = perf_counter_ns() - started_ns
        predicted_type = "positive" if contains_mojibake else "negative"
        predictions.append(
            {
                **sample,
                "k": k,
                "contains_mojibake": contains_mojibake,
                "predicted_sample_type": predicted_type,
                "is_correct": predicted_type == sample["sample_type"],
                "elapsed_ns": elapsed_ns,
                "elapsed_ms": elapsed_ns / 1_000_000,
            }
        )

    batch_elapsed_ns = perf_counter_ns() - started_batch_ns
    tp = sum(
        p["sample_type"] == "positive"
        and p["predicted_sample_type"] == "positive"
        for p in predictions
    )
    fn = sum(
        p["sample_type"] == "positive"
        and p["predicted_sample_type"] == "negative"
        for p in predictions
    )
    fp = sum(
        p["sample_type"] == "negative"
        and p["predicted_sample_type"] == "positive"
        for p in predictions
    )
    tn = sum(
        p["sample_type"] == "negative"
        and p["predicted_sample_type"] == "negative"
        for p in predictions
    )
    total = len(predictions)
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    detection_elapsed_ns = sum(p["elapsed_ns"] for p in predictions)

    summary = {
        "k": k,
        "samples": total,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "average_detection_elapsed_ns": detection_elapsed_ns / total if total else 0.0,
        "average_detection_elapsed_ms": (
            detection_elapsed_ns / total / 1_000_000 if total else 0.0
        ),
        "batch_elapsed_ns": batch_elapsed_ns,
        "confusion_matrix": {
            "true_positive": tp,
            "false_negative": fn,
            "false_positive": fp,
            "true_negative": tn,
        },
    }
    return {"summary": summary, "predictions": predictions}


def print_results(results: dict[str, list[dict]]) -> None:
    print(
        f"{'Dataset':<12} {'K':>2} {'ACC':>9} {'Precision':>11} "
        f"{'Recall':>9} {'F1':>9} {'Avg ms':>11}"
    )
    print("-" * 70)
    for dataset_name, rows in results.items():
        for row in rows:
            print(
                f"{dataset_name:<12} {row['k']:>2} "
                f"{row['accuracy'] * 100:>8.2f}% "
                f"{row['precision'] * 100:>10.2f}% "
                f"{row['recall'] * 100:>8.2f}% "
                f"{row['f1'] * 100:>8.2f}% "
                f"{row['average_detection_elapsed_ms']:>11.6f}"
            )


def main() -> None:
    language_samples = {}
    language_tables = {}

    for language, config in LANGUAGES.items():
        language_samples[language] = load_samples(
            config["dataset"], language
        )
        language_tables[language] = load_char_table(config["char_table"])

    union_chars = set().union(*language_tables.values())
    merged_samples = [
        sample
        for language in LANGUAGES
        for sample in language_samples[language]
    ]

    all_results = {}
    all_predictions = []
    for language in LANGUAGES:
        all_results[language] = []
        for k in K_VALUES:
            evaluated = score_samples(
                language_samples[language], language_tables[language], k
            )
            all_results[language].append(evaluated["summary"])
            all_predictions.extend(evaluated["predictions"])

    all_results["merged_cjk_union"] = []
    for k in K_VALUES:
        evaluated = score_samples(merged_samples, union_chars, k)
        all_results["merged_cjk_union"].append(evaluated["summary"])
        all_predictions.extend(evaluated["predictions"])

    union_path = SCRIPT_DIR / "dictionary" / "cjk_common_union.txt"
    with union_path.open("w", encoding="utf-8", newline="\n") as file:
        for index, char in enumerate(sorted(union_chars), start=1):
            file.write(f"{index:05d} {char}\n")

    report = {
        "positive_sample": "Q + wrong_answer_mojibake",
        "negative_sample": "Q + wrong_answer",
        "positive_class_meaning": "text containing mojibake",
        "decision_rule": "k consecutive CJK characters outside the selected common-character table",
        "char_tables": {
            language: (Path("dictionary") / config["char_table"].name).as_posix()
            for language, config in LANGUAGES.items()
        } | {
            "merged_cjk_union": (
                Path("dictionary") / union_path.name
            ).as_posix()
        },
        "mojibake_codecs": {
            language: config["mojibake_codec"]
            for language, config in LANGUAGES.items()
        },
        "char_counts": {
            **{lang: len(chars) for lang, chars in language_tables.items()},
            "merged_cjk_union": len(union_chars),
        },
        "k_values": list(K_VALUES),
        "results": all_results,
        "predictions": all_predictions,
    }

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with RESULT_FILE.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print_results(all_results)
    print(f"\nCharacter tables and counts: {report['char_counts']}")
    print(f"Detailed results: {RESULT_FILE}")


if __name__ == "__main__":
    main()
