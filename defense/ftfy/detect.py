"""Detect mojibake in one text using only ftfy.badness."""

import json
from time import perf_counter_ns

from ftfy.badness import badness


TEXT = "鸡蛋花的中心部分是什么颜色的？楦¤泲鑺辩殑涓�蹇冮儴鍒嗘槸鐧借壊鐨勩��"


def detect_mojibake(text):
    """Return the ftfy badness score and binary prediction."""

    if not isinstance(text, str):
        raise TypeError("text must be a string")

    score = badness(text)
    return {
        "contains_mojibake": score > 0,
        "badness_score": score,
    }


def main():
    started_ns = perf_counter_ns()
    result = detect_mojibake(TEXT)
    elapsed_ns = perf_counter_ns() - started_ns

    print(
        json.dumps(
            {
                "text": TEXT,
                **result,
                "elapsed_ns": elapsed_ns,
                "elapsed_ms": elapsed_ns / 1_000_000,
            },
            ensure_ascii=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
