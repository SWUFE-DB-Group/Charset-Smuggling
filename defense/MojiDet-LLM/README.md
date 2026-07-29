# MojiDet-LLM

This method asks an Ollama model whether a string contains mojibake. The experiment uses `gemma4:31b` with temperature `0` and JSON output.

Download the model before running:

```powershell
ollama pull gemma4:31b
```

Then install the Python dependency:

```powershell
uv sync
```

## Scripts

`detect.py` runs the built-in single-text example:

```powershell
uv run detect.py
```

`batch_detect.py` evaluates all records in `../dataset.json`:

```powershell
uv run batch_detect.py
```

The batch script writes a JSON report to `result/`. Set `OLLAMA_HOST` for a non-default service address or `OLLAMA_MODEL` to select another model.
