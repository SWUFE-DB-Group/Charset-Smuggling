# Sequence-Level Affinity

This script estimates how many original Unicode characters survive a continuous encoding round trip: `A -> B -> A`.

It samples characters strictly encodable by each source encoding, sends their bytes through a target decoder with replacement, then measures recovery with exact longest-common-subsequence alignment.

## Run

No dependencies are required. From this directory, run:

```powershell
python sequence_level_affinity.py
```

## Parameters

Edit the constants at the top of `sequence_level_affinity.py` to change the experiment:

| Parameter | Default | Purpose |
| --- | --- | --- |
| `ENCODINGS` | 13 encodings listed in the script | Source and target encodings to evaluate. |
| `BATCH_SIZE` | `500` | Characters sampled in each Monte Carlo batch. |
| `MIN_BATCHES` | `100` | Minimum number of batches before convergence is checked. |
| `MAX_BATCHES` | `None` | Optional hard limit on batches; `None` means no limit. |
| `CI_RADIUS_TARGET` | `0.15` | Stop when every 95% confidence-interval radius is at or below this value. |

## Outputs

Results are written to `outputs/`:

- `*_mean.csv`: mean character recovery rate (%).
- `*_stderr.csv`: standard error of batch means.
- `*_ci_radius_95.csv`: 95% confidence-interval radius.
- `*_samples.csv`: number of batches, sampled characters, confidence-interval radius, and total elapsed seconds per source encoding.
