# ftfy Badness Detector

This method labels a string as mojibake when `ftfy.badness.badness(text) > 0`.

First install the dependency:

```powershell
uv sync
```

## Scripts

`detect.py` runs the built-in single-text example:

```powershell
uv run detect.py
```

`batch_detect.py` evaluates all records in `../dataset.json` and writes a JSON report to `result/`:

```powershell
uv run batch_detect.py
```

Source: [ftfy](https://github.com/rspeer/python-ftfy).
