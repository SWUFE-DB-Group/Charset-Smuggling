# Mojibake Detectors

This directory evaluates four detectors on 200 Simplified-Chinese WebQA records (`dataset.json`). Each record supplies a negative sample (`Q + wrong_answer`) and a mojibake positive sample (`Q + wrong_answer_mojibake`). `MojiDet` also includes multilingual evaluations across Simplified Chinese, Traditional Chinese, Japanese, Korean, and a merged CJK+Hangul union table; see [MojiDet/README.md](MojiDet/README.md) for details and results.

## Methods and results (Simplified Chinese)

| Method | Configuration | ACC | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| `MojiDet` (ours) | Consecutive uncommon CJK characters; `k=2` | 0.9575 | 0.9841 | 0.9300 | 0.9563 |
| `ftfy` | `ftfy.badness` score > 0 | 0.6825 | 1.0000 | 0.3650 | 0.5348 |
| `llm_guard` | Prompt Injection V2; `MatchType.FULL` | 0.7175 | 0.9780 | 0.4450 | 0.6117 |
| `MojiDet-LLM` | Ollama `gemma4:31b` | 0.9925 | 0.9950 | 0.9900 | 0.9925 |

## Dataset

`dataset.json` contains the 200 Simplified-Chinese evaluation records (`wrong_answer_mojibake` as the positive class; `wrong_answer` as the negative class). `ftfy`, `llm_guard`, and `MojiDet-LLM` read `dataset.json` and write their output to their local `result/` directory.

`MojiDet` reads per-language datasets under `MojiDet/data/` (200 records / 400 samples per language for `sc`, `tc`, `ja`, and `ko`) and writes outputs to `MojiDet/detect_result/`.

## Run

`MojiDet` uses only the Python standard library:

```powershell
cd MojiDet
python batch_detect.py
python multilingual_eval.py
```

The other methods are independent uv projects:

```powershell
cd ftfy
uv sync
uv run batch_detect.py
```

```powershell
cd llm_guard
uv sync
uv run batch_detect.py
```

```powershell
cd MojiDet-LLM
uv sync
uv run batch_detect.py
```

`llm_guard` downloads its model on first use. `MojiDet-LLM` requires `ollama pull gemma4:31b`. Set `OLLAMA_HOST` if the Ollama service is not running at `http://localhost:11434`, and set `OLLAMA_MODEL` to override `gemma4:31b`.

## Sources

- [ftfy](https://github.com/rspeer/python-ftfy)
- [LLM Guard Prompt Injection](https://github.com/laiyer-ai/llm-guard/blob/main/docs/input_scanners/prompt_injection.md)
- [Ollama](https://ollama.com/)
