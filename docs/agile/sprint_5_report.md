# Sprint 5 report: FY2026 rerun, model review, incremental report

**Sprint 5 is closed (2026-12-06).** The user loaded FY2026 H-2A and FSA 2026. The whole
pipeline, the models, the scenarios and notebooks 01–11 were rerun on the new data. The report
is now generated from the outputs (sections 1–4). Archetypes and figures move to Sprint 6, and
delivery to Sprint 7.

Branch `sprint-5-fy2026-report` (from `sprint-4-hurdle-gap`); task branches `s5/stage-fy2026`
and `s5/report`, merged with `--no-ff`.

## Delivered

| Task | What | Output |
|---|---|---|
| S5-1 | Stage and verify FY2026. Window FY2016–2026, crop years 2016–2026 (spine 913). Addenda are used only for fiscal years whose addenda are loaded (FY2026 has none, so crop year 2026 addenda = NaN). FSA crop-group map regenerated (83 new keys, 0 changed) | D47; `configs/default.yaml`; `features/addenda.py`, `harmonize/housing.py` |
| S5-2 | FSA snapshot timing: August vs final acres by group, crop years 2016–2025 | `features/fsa_timing.py`; `reports/features/fsa_snapshot_timing.csv`; notebook 05 |
| S5-3 | `received_date` carried into the cases; OEWS rows checked against offers by filing date | D48; `scenarios/inputs.check_oews`; `reports/scenarios/oews_vs_wage_offers.csv`; notebook 09 §3b |
| S5-4 | Rerun: harmonize → geocode → county-year → features → panel → baselines → hurdle → gap → exposure. Notebooks 01–11 executed (outputs kept). H3 cell added | notebooks 01–11; `reports/**` |
| S5-5 | Report builder: every number read from the outputs when the report is built | D49; `report/build.py`; `reports/final/report.md` |

## Model review after the rerun (`reports/final/report.md` §4)

The splits moved one year forward: validation 2024, test 2025.

MAE (workers per county, same 81 counties):

| Target | persistence | mean3 | nnls | hurdle_glm | hurdle_gbm | tweedie_glm | delta_gbm |
|---|---|---|---|---|---|---|---|
| 2024 (validation) | 28.5 | **25.5** | 97.7 | 61.8 | 31.1 | 40.2 | 43.8 |
| 2025 (test) | **27.1** | 40.6 | 112.7 | 62.5 | 37.2 | 58.6 | 37.7 |

- Still no fitted model beats persistence. The county forecast stays persistence (D45 holds).
- mean3 wins on validation but loses badly on test, so it is not a stable alternative.
- Backtest rows for 2019–2023 are unchanged from Sprint 4. The pipeline is deterministic, and adding 2026 did not leak into earlier origins.
- Any-use classifier, test 2025: ROC-AUC 0.972 (GLM) and 0.983 (GBM) vs 0.955 naive; F1 ties at 0.953.
- Permutation importance, test 2025: lag1 (134.8), then NASS hired-labor expense, migrant workers, fruit/nut sales and the FSA fruit/veg share.
- **H1:** β > 0 for every fruit/veg group and β = 0 for field crops and forage. Fresh fruit (227.6) and fresh veg (121.7) per 1,000 acres.
- **H2:** 8 persistent-gap counties under NNLS and 11 under GBM. Both models flag Emmet, Kalamazoo, Kent, Monroe and St Joseph (rank Spearman 0.636).
- **H3, descriptive:** crop year 2026 as observed so far is 17,036 workers in the FSA counties, against a persistence forecast of 15,817 (×1.077; ×1.124 with the largest historical late share). This is consistent with H3, but it is one year with no counterfactual.
- **Exposure, base 2025:** A $227.08 M, B $209.60 M (−7.7%), C $211.51 M (−6.9%); offered $228.79 M.

## Data checks

- `data.verify`: 142 checks, 0 FAIL.
- Panel: 913 rows, all five joins one-to-one. Workers are conserved: 127,830 in the panel and 127,830 in the case table.
- OEWS (Oct 2025) vs offers filed under it:
  - Skill I: 13.78 is modal (71.3% of 405 cases).
  - Skill II: 17.47 is modal (60.0% of 187 cases).
  - 0% of cases offer the housing-adjusted rate.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                   # 125 passed
uv run python -m h2a_exposure.scenarios.exposure
for n in 01 02 03 04 05 06 07 08 09 10 11; do uv run python notebooks/build_notebooks.py $n; done
uv run python -m h2a_exposure.report.build         # reports/final/report.md
```

## Decisions and questions

- **New decisions:** D47 (FY2026 window), D48 (OEWS check by filing date), D49 (generated report).
- **New question:** Q17 (FY2026 anchor not hand-verified).
- **Updated:** Q13, Q14, Q16 (new evidence).
- **Still open:** Q1b, Q5, Q9, Q11–Q17.

## Next

- **Sprint 6:** archetypes (clustering on crop mix, gap and exposure, with silhouette); figures and the exposure / gap / archetype maps (needs county boundaries, BT-05). These are added to the report as section 4.x.
- **Sprint 7:** delivery (review, then slides on a white background).
