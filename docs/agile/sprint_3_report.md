# Sprint 3 report: baselines, revealed intensity, exposure

**Sprint 3 is closed (2026-12-06).** BT-04 was done by code (D43): every wage rate is read from
saved official documents and the AEWR rows were checked against the wage offers in the data. The
exposure table is built.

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
uv run pytest -q                                   # 117 passed
uv run python notebooks/build_notebooks.py 08      # 0 errors
uv run python -m h2a_exposure.scenarios.rate_sources
uv run python -m h2a_exposure.scenarios.exposure
uv run python notebooks/build_notebooks.py 09      # 0 errors
```

## BT-04 and the exposure table (S3-3, S3-4 closed)

- `scenarios/rate_sources.py` (task branch `s3/rates-bt04`) reads 17 rates from 13 documents
  saved in `data/external/aewr/sources/`:
  - 10 annual Federal Register AEWR notices (2016–2025);
  - the Oct 2025 IFR table (90 FR 47914);
  - the DOL FLAG 2026–27 workbook (date from 91 FR 48946);
  - MCL 408.934.
- Config holds only file names and URLs.
- **Checks in the same run:**
  - the FLAG 2025–26 workbook agrees with the IFR table;
  - each of the 10 AEWR periods equals the modal wage offer of Michigan certified cases (62–93% of cases offer exactly that rate).
- **Base year 2024, every certified hour at the floor (D40):**

| Scenario | Skill I floor | Skill II floor | State wage bill | vs A |
|---|---|---|---|---|
| A (AEWR 2025) | 18.15 | 18.15 | $219.46 M | — |
| B (OEWS, 2026-08-03) | 14.45 | 17.64 | $202.27 M | −7.8% |
| C (B + MI $15.00 from 2027) | 15.00 | 17.64 | $204.17 M | −7.0% |

- Both new rules **lower** the floor-based bill, because the OEWS rates are below the FLS AEWR.
  - The fall is largest where Skill I hours dominate: Muskegon, Newaygo, Monroe and Van Buren see −13% to −17% under C.
  - Ranked by change as a share of NASS hired-labor expense: Charlevoix, Monroe, Oceana, Emmet and Van Buren lead (notebook 09 §5).

## Audit: is every number from the data? (2026-12-06)

| Check | Result |
|---|---|
| `uv run python -m h2a_exposure.data.verify` (MANIFEST hashes + required inputs) | 138 checks, 0 FAIL |
| `src/`: random / synthetic / simulated data | none |
| `src/`: hard-coded rates or results | none; the only typed rates are `h2a.wage_thresholds` (Sprint 0), and all 8 equal the official documents (D44) |
| Notebook markdown (`build_notebooks.py`): typed results | none; all figures are printed by code cells |
| Sprint 3 report figures vs `reports/` CSVs (backtest MAE, β, 51 counties / 15,076 workers / 12.09 M hours / 0.286 Skill I) | match |
| External inputs | the `zipcodes` package (validated against the data, D35) and the BT-04 documents (AEWR validated against the data; OEWS and minimum wage are official documents, hand check Q13) |

## Decisions and questions

- **New decisions:** D40 (wage bill at the floor, PROVISIONAL), D41 (rates only from the BT-04 file, checked against the data), D42 (backtest design).
- **Added at close:** D43 (BT-04 by code), D44 (config rates audited).
- **New questions:**
  - Q13: hand-check of the OEWS and minimum-wage rows.
  - Q14: base vs housing-adjusted OEWS rates for H-2A workers.
  - Q15: remove `h2a.wage_thresholds`.
  - Q11: which 2026 OEWS date is scenario B (default 2026-08-03).
  - Q12: wage-bill basis (default: every hour at the floor).
- **Flagged conflict:** `h2a.wage_thresholds` in `configs/default.yaml` still holds hand-typed rates from Sprint 0. Only notebook 02 uses one of them, and it is checked there against the data. I recommend removing the block once BT-04 is staged. It was not changed silently.
- **Still open:** Q1b, Q5, Q9.

## Next

- Sprint 4: hurdle model (lagged workers + acres + Census features) that must beat persistence on 2024, the leave-one-year-out reliance gap, and permutation importance.

## Push commands (not run)

```bash
git push -u origin sprint-2-panel
git push -u origin sprint-3-baselines-exposure
```
