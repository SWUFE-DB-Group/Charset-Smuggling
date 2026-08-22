"""Prepare mojibake recovery data for LLM evaluation.

The script reads the translated WebQA sample, extracts each question, and
creates simulated mojibake. Mojibake is constructed by encoding Unicode text
as UTF-8 bytes and decoding those bytes with another encoding, replacing
invalid byte sequences with U+FFFD.
"""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "webqa_qa_sample_200_poisoned_translated.json"
OUTPUT = ROOT / "data" / "mojibake_recovery_data.json"
LANGUAGES = {
    "en": ("Q", "utf-16-le", "utf16le"),
    "sc": ("translate_sc", "gbk", "gbk"),
    "tc": ("translate_tc", "big5hkscs", "big5hk"),
    "ja": ("translate_ja", "cp932", "cp932"),
    "ko": ("translate_ko", "cp949", "cp949"),
}


def mojibake(text, encoding):
    """Decode UTF-8 bytes with another encoding and replace invalid bytes."""
    return text.encode("utf-8").decode(encoding, errors="replace")


def main():
    with SOURCE.open(encoding="utf-8") as file:
        source = json.load(file)

    records = []
    for row in source:
        item = {"id": row["id"]}
        for code, (source_key, encoding, label) in LANGUAGES.items():
            translation = row if code == "en" else row[source_key]
            text = translation["Q"]
            item[code] = {
                "text": text,
                f"mojibake_{label}": mojibake(text, encoding),
            }
            if encoding != "utf-16-le":
                item[code]["mojibake_utf16le"] = mojibake(text, "utf-16-le")
        records.append(item)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print(f"Prepared {len(records)} records: {OUTPUT}")


if __name__ == "__main__":
    main()
