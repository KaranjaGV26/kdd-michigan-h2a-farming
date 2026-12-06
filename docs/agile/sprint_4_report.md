# Sprint 4 report: hurdle models, any-use classifier, reliance gap

**Sprint 4 is closed (2026-12-06).** The hurdle models were fitted and scored, and they do **not**
beat persistence; the report says so (DoD). The reliance gap is ranked and H2 is supported. H3
moves to Stretch because FY2026 stays deferred (D26).

Branch `sprint-4-hurdle-gap` (from `sprint-3-baselines-exposure`); task branches `s4/hurdle`,
`s4/gap`, `s4/notebooks`, merged with `--no-ff`.

## Delivered

| Task | What | Output | Status |
|---|---|---|---|
| S4-1 (E7-2) | hurdle_glm (logistic × log-linear), hurdle_gbm (GBM classifier × Poisson GBM), tweedie_glm, delta_gbm (persistence + learned change), all on the rolling origin of D42. Any-use stage scored with ROC-AUC, PR-AUC and F1 | `models/hurdle.py`, `reports/models/hurdle_backtest.csv`, `hurdle_classifier.csv`, `data/processed/predictions_hurdle.parquet` | done |
| S4-2 (E7-3) | Reliance gap from crop-only models: nnls_loyo (leave one year out) and gbm_loco (leave one county out), scaled to each year's state total | `models/gap.py`, `reports/models/reliance_gap.csv`, `gap_residuals.csv` | done (headline model: Q16) |
| S4-3 (E7-4) | Permutation importance of hurdle_gbm on the 2024 test year, 20 repeats | `reports/models/hurdle_importance.csv` | done |
| S4-4 | County forecast for crop year 2025 (origin 2024; 2025 is truncated, so not scored) | notebook 10 §4 | done |
| E10-4 | Notebooks 10 and 11, executed on the data | `notebooks/10_*`, `11_*` | done |
| H3 | FY2026 above forecast | — | moved to Stretch (FY2026 deferred) |

## Results (printed in the notebooks)

**Forecast (notebook 10).** MAE in workers per county, same 81 counties:

| Target year | persistence | hurdle_glm | hurdle_gbm | tweedie_glm | delta_gbm |
|---|---|---|---|---|---|
| 2023 (validation) | **29.2** | 62.5 | 50.3 | 58.0 | 47.5 |
| 2024 (test) | **28.5** | 61.8 | 31.1 | 40.2 | 43.8 |

- **No model beats persistence on the validation or test year.** The model picked on validation (delta_gbm) scores 43.8 on test, against 28.5 for persistence.
- **The county forecast deliverable is therefore persistence.** The models are reported next to it.
- **The models do beat persistence in two boom backtest years:** 2021 (delta_gbm) and 2022 (hurdle_glm, tweedie_glm). The state total rose from 11,577 to 15,266 between those years. So the features carry signal about growth, but not reliably.
- **Any-use stage:** both classifiers rank counties better than "used H-2A last year" (2024 ROC-AUC 0.989 GLM, 0.974 GBM, 0.964 naive). At p ≥ 0.5 the F1 only ties the naive classifier (0.970).
- **Permutation importance (hurdle_gbm, 2024):**
  - Last year's workers dominate: MAE rises by 124 when they are shuffled.
  - Next come NASS migrant workers (18), the fruit/veg share of planted acres (14), NASS hired-labor expense (14) and workers two years back (13).
  - Several Census sales columns have importance ≤ 0, so they add nothing on the test year.

**Reliance gap, H2 (notebook 11).**
- **A residual gap exists and persists.**
  - nnls_loyo flags 8 counties with a persistent positive gap, gbm_loco 12.
  - Both flag **Emmet, Kalamazoo, Lapeer, Monroe and St Joseph**.
  - The rankings agree at Spearman 0.655.
- **Headline ranking (nnls_loyo, mean workers/year above the crop-implied share):** Ottawa 792, Oceana 542, Kent 413, St Joseph 278, Monroe 245.
- **Ottawa is flagged only by NNLS.** Census crop sales explain it in the GBM.
- **Kent and Oceana are persistent only in the GBM.** They lead its ranking (1,155 and 843 workers/year).
- **Caveat:** the sign test treats years as independent, so `persistent_gap` is a screen, not a formal test.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                   # 121 passed
uv run python -m h2a_exposure.models.hurdle
uv run python -m h2a_exposure.models.gap
uv run python notebooks/build_notebooks.py 10      # 0 errors
uv run python notebooks/build_notebooks.py 11      # 0 errors
```

## Decisions and questions

- **New decisions:** D45 (hurdle design; persistence is the forecast), D46 (reliance-gap design, PROVISIONAL).
- **New question:** Q16, the headline gap model (default nnls_loyo, with gbm_loco as the check).
- **Still open:** Q1b, Q5, Q9, Q11–Q15.

## Next

Sprint 5: county archetypes (k-means / hierarchical on crop mix, gap and exposure, silhouette) and the figures and map (E8-1, E6-1). It needs county boundaries (BT-05). After that, Sprint 6 (delivery: report, then slides on a white background).

## Push commands (not run)

```bash
git push -u origin sprint-3-baselines-exposure
git push -u origin sprint-4-hurdle-gap
```

PR to open: `sprint-4-hurdle-gap` → `main` (after the Sprint 2 and 3 PRs, or as one stacked PR).
