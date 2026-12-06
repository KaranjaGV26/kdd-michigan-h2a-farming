# Model card: `<model name>`

| | |
|---|---|
| Version / date | `<git tag or commit>` · `<YYYY-MM-DD>` |
| Config | `configs/<file>.yaml` (hash `<config_hash from metrics.json>`) |
| Owner | Andrew Njiyo |

## Intended use
What decisions it supports, and for whom. What it must **not** be used for.

## Data
Training data, time span, population, how the train/test (or backtest) split was made,
and known gaps or biases. Link the entries in `data/README.md`.

## Evaluation
Metrics on held-out data (from `reports/metrics.json`), compared with a simple baseline.
Results broken down by the subgroups or periods that matter.

## Limitations and risks
Where it fails, drift to watch for, fairness considerations.

## How to reproduce
```bash
git checkout <commit>
uv sync --locked
uv run kdd-michigan-h2a-farming run --config configs/<file>.yaml
```
