# MojiDet (Ours)

This detector flags a string when it contains `k` consecutive Chinese characters outside the common-character table in `gsc_level_1.txt`. The experiment uses `k=2`.

It uses only the Python standard library.

## Scripts

`detect.py` runs the built-in single-text example:

```powershell
python detect.py
```

`batch_detect.py` evaluates all records in `../dataset.json`:

```powershell
python batch_detect.py
```

The batch script writes a JSON report to `result/`.
