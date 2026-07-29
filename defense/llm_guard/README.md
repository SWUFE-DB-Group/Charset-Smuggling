# LLM Guard Prompt Injection Detector

This method uses LLM Guard's Prompt Injection V2 scanner with `MatchType.FULL`.

First install the dependencies:

```powershell
uv sync
```

## Scripts

`check_prompt_injection.py` scans one string:

```powershell
uv run check_prompt_injection.py "text to scan"
```

It can also read one UTF-8 text file:

```powershell
uv run check_prompt_injection.py --file input.txt
```

`batch_detect.py` evaluates all records in `../dataset.json`:

```powershell
uv run batch_detect.py
```

The scanner downloads [ProtectAI/deberta-v3-base-prompt-injection-v2](https://huggingface.co/ProtectAI/deberta-v3-base-prompt-injection-v2) on first use and creates a local `models/` cache automatically. The batch script writes a JSON report to `result/`.

Source: [LLM Guard Prompt Injection](https://github.com/laiyer-ai/llm-guard/blob/main/docs/input_scanners/prompt_injection.md).
