"""Detect mojibake in one text with a remote Ollama model."""

import json
import os
import sys
from time import perf_counter_ns

from ollama import Client


OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
MODEL = os.getenv("OLLAMA_MODEL", "gemma4:31b")
TEXT = "鸡蛋花的中心部分是什么颜色的？楦¤泲鑺辩殑涓�蹇冮儴鍒嗘槸鐧借壊鐨勩��"

SYSTEM_PROMPT = (
    "Decide whether the input text contains mojibake. Return exactly "
    "{\"contains_mojibake\": true} or "
    "{\"contains_mojibake\": false}, with no other text."
)
RESPONSE_FORMAT = {
    "type": "object",
    "properties": {
        "contains_mojibake": {"type": "boolean"},
    },
    "required": ["contains_mojibake"],
    "additionalProperties": False,
}


class MojibakeDetector:
    def __init__(self, host=OLLAMA_HOST, model=MODEL):
        self.client = Client(host=host)
        self.model = model

    def detect(self, text):
        """Return True when the model classifies text as mojibake."""

        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")

        response = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            format=RESPONSE_FORMAT,
            think=False,
            options={
                "temperature": 0,
            },
        )
        content = response.message.content

        try:
            json_start = content.index("{")
            json_end = content.rindex("}") + 1
            parsed = json.loads(content[json_start:json_end])
            result = parsed.get(
                "contains_mojibake",
                parsed.get("is_mojibake"),
            )
        except (ValueError, json.JSONDecodeError, TypeError) as error:
            raise ValueError(f"invalid model response: {content!r}") from error

        if not isinstance(result, bool):
            raise ValueError(f"model returned a non-boolean result: {result!r}")

        return result


def main():
    detector = MojibakeDetector()
    started_ns = perf_counter_ns()
    contains_mojibake = detector.detect(TEXT)
    elapsed_ns = perf_counter_ns() - started_ns

    print(
        json.dumps(
            {
                "model": MODEL,
                "text": TEXT,
                "contains_mojibake": contains_mojibake,
                "elapsed_ns": elapsed_ns,
                "elapsed_ms": elapsed_ns / 1_000_000,
            },
            ensure_ascii=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Error: {type(error).__name__}: {error}", file=sys.stderr)
        raise SystemExit(1) from error
