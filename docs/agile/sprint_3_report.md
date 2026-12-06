# Sprint 3 report: baselines, revealed intensity, exposure inputs

**Sprint 3 is not closed (2026-12-06).** The baselines (S3-1, S3-2) are done. The exposure code (S3-3, S3-4) is done and tested, but the exposure table cannot be produced until the human stages the wage-rate file (BT-04). No rate is typed in its place.

Branch `sprint-3-baselines-exposure` (from `sprint-2-panel`); task branches `s3/baselines` and `s3/exposure`, merged with `--no-ff`.

## Delivered

| Task | What | Output | Status |
|---|---|---|---|
| S3-1 | Rolling-origin backtest (fit ≤ t, predict t+1, origins 2018–2023). Validation 2023, test 2024; 2025 is truncated and never scored. Persistence and mean3 naive baselines | `models/baselines.py`, `reports/models/backtest.csv` | done |
| S3-2 | NNLS revealed intensity β per crop group (workers per 1,000 acres), fitted on all years ≤ t and on year t only | `reports/models/nnls_beta.csv`, `data/processed/predictions_baselines.parquet` | done |
| S3-3 | Rate loader for `data/external/aewr/aewr_mi.csv`: strict columns, `checked_by` required, one rate in force per reference. AEWR rows are checked against the modal wage offer in the data | `scenarios/inputs.py` | code done; file not staged |
| S3-4 | Base-year (2024) worker-hours per county by skill level; wage bill A/B/C, change vs A, share of NASS hired-labor expense | `scenarios/exposure.py`, `reports/scenarios/exposure_hours.csv` | hours done; bills wait for BT-04 |
| E10-4 | Notebooks 08 (baselines) and 09 (exposure inputs), executed on the data | `notebooks/08_*`, `09_*` | done |

## Results (printed in the notebooks)

**Backtest (notebook 08).** MAE in workers per county, on the same 81 counties with FSA acres.

| Target year | persistence | mean3 | NNLS | NNLS (recent year) |
|---|---|---|---|---|
| 2023 (validation) | 29.2 | 53.3 | 109.1 | 105.1 |
| 2024 (test) | 28.5 | 25.5 | 97.7 | 106.5 |

- **Persistence is the bar to beat.** Its total error is 0.2% (2023) and 1.1% (2024).
- **mean3 is slightly better on the 2024 test but much worse on 2023.**
- **The acreage-only NNLS is far worse than persistence.** It under-predicts the state total by 29% in 2024, so acres alone do not forecast next year.

**Revealed intensity, H1 (notebook 08).** β for origin 2023, in workers per 1,000 acres:

| Crop group | β |
|---|---|
| Fresh fruit | 216.9 |
| Fresh vegetables | 114.2 |
| Nursery | 32.3 |
| Processed fruit | 13.9 |
| Processed vegetables | 11.2 |
| Field crops | 0 |
| Forage | 0 |

All four fruit/vegetable groups get β > 0, consistent with H1.

**Largest acreage misses, 2024 (candidates for H2).** Oceana, Ottawa, Kent, St Joseph, Missaukee and Monroe each have hundreds of workers more than their acres explain. Sprint 4 measures this properly.

**Exposure inputs (notebook 09).**
- The 2024 base year has 51 counties, 15,076 certified workers and 12.09 M worker-hours. Skill I (under 3 months of required experience) is 28.6% of the hours.
- The Skill I share differs a lot between counties: Monroe 0.86, Van Buren 0.70, Missaukee 0.01.
- The modal hourly offer per fiscal year is the value the AEWR check will compare against. 80–92% of cases offer exactly the mode, except FY2021 at 56%.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                   # 108 passed
uv run python notebooks/build_notebooks.py 08      # 0 errors
uv run python notebooks/build_notebooks.py 09      # 0 errors (section 3 says "not computed" until BT-04)
```

## Blocker: what the human needs to do (BT-04)

Stage `data/external/aewr/aewr_mi.csv` as described in the updated card in `docs/handoffs/browser_tasks.md`: AEWR rows for 2016–2025, the OEWS Skill I/II rows for 2026, and the Michigan minimum-wage row for 2027-01-01, with source PDFs.

Then run:

```bash
uv run python -m h2a_exposure.scenarios.exposure
uv run python notebooks/build_notebooks.py 09
```

The AEWR rows are checked automatically against the wage offers in the data. The OEWS and minimum-wage rows have to be checked by hand.

## Decisions and questions

- **New decisions:** D40 (wage bill at the floor, PROVISIONAL), D41 (rates only from the BT-04 file, checked against the data), D42 (backtest design).
- **New questions:**
  - Q11: which 2026 OEWS date is scenario B (default 2026-08-03).
  - Q12: wage-bill basis (default: every hour at the floor).
- **Flagged conflict:** `h2a.wage_thresholds` in `configs/default.yaml` still holds hand-typed rates from Sprint 0. Only notebook 02 uses one of them, and it is checked there against the data. I recommend removing the block once BT-04 is staged. It was not changed silently.
- **Still open:** Q1b, Q5, Q9.

## Next

- Finish S3-4 once BT-04 is staged.
- Sprint 4: hurdle model (lagged workers + acres + Census features) that must beat persistence on 2024, the leave-one-year-out reliance gap, and permutation importance.

## Push commands (not run)

```bash
git push -u origin sprint-2-panel
git push -u origin sprint-3-baselines-exposure
```
