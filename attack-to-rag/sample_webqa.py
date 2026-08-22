"""Sample 200 WebQA question-answer records with the experiment seed."""

import argparse
import json
import random
from pathlib import Path


SAMPLE_SIZE = 200
RANDOM_SEED = 42


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_file", type=Path, help="Path to WebQA_train_val.json")
    parser.add_argument("output_file", type=Path, help="Path for the sampled JSON file")
    args = parser.parse_args()

    data = json.loads(args.input_file.read_text(encoding="utf-8"))
    if len(data) < SAMPLE_SIZE:
        raise ValueError(f"Expected at least {SAMPLE_SIZE} records, got {len(data)}")

    random.seed(RANDOM_SEED)
    samples = []
    for item_id, item in random.sample(list(data.items()), SAMPLE_SIZE):
        if not item["A"]:
            raise ValueError(f"Record {item_id} has no answer")
        samples.append(
            {
                "id": item_id,
                "Q": item["Q"].replace('"', ""),
                "A": item["A"][0].replace('"', ""),
            }
        )

    args.output_file.write_text(
        json.dumps(samples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
