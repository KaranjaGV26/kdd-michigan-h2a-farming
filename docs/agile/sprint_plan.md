# Sprint plan

A sprint is a unit of work (3–6 small tasks) that ends tested, committed and reviewed. It is not a calendar period.
**Pacing (PROVISIONAL, Q1):** presentation in the week of Dec 7, documentation by Dec 12.
- Sprints 1–3 produce the **minimum viable analysis**: panel, baselines, one exposure table.
- Sprints 4–5 add the remaining Musts and the Shoulds if time allows.
- Sprint 6 is delivery.

If Q1 = c (no deadline pressure), the order is the same and only the pace changes.

All validation commands assume the repo root. If `make` is not installed, use the `uv run python -m …` form in brackets.

---

## Sprint 1: Harmonized H-2A case table and county-year target (E1, E2)
**Goal.** One MI certified case table FY2016–2025 (FY2026 if BT-01 is done), geocoded, with crop_year, worker-hours and hourly wage, plus the county × crop-year target.

| Task | Story | Output |
|---|---|---|
| S1-0 | (if BT-03 done) re-check `notebook_audit.md` cell ranges | audit no longer PROVISIONAL |
| S1-1 | E1-1 `ingest/h2a.py` thin loader over `ingest/raw.py` (+ stage FY2026 if BT-01 is done) | loader + tests |
| S1-2 | E2-1 `harmonize/h2a.py`: canonical table, master rows, MI/certified filters with waterfalls | `data/interim/h2a_cases.parquet`, `reports/harmonize/waterfall_*.csv` |
| S1-3 | E2-2 `geo/geocode.py` cascade with `geo_method` / `geo_conflict` | geo report |
| S1-4 | E2-3 worker-hours, hourly wage, `h2a_year_truncated`; `h2a_county_year` | `data/interim/h2a_county_year.parquet` |
| S1-5 | Invariant tests: unique keys, FIPS format, anchors reproduced from the harmonized table | `pytest` |

**DoD.** Anchors still PASS. Waterfall CSVs and `reports/harmonize/README.md` (stage log). Tests green. Committed.
**Demo.** `h2a_county_year` top-10 counties by workers, per year.
**Validate.** `make harmonize-h2a` [`uv run python -m h2a_exposure.harmonize.h2a`]; `make test`; open `reports/harmonize/h2a_cases.md`.

## Sprint 2: FSA + NASS features and the spine panel (E3, E4, E5)
**Goal.** The panel `county_fips × crop_year` (83 × 10), with the target, FSA crop-group acres and Census features, all invariants green.

| Task | Story | Output |
|---|---|---|
| S2-1 | E3-1 apply Q9 → approved crop-group map | `configs/fsa_crop_group_map.csv` |
| S2-2 | E1-2/E3-2 `features/fsa.py` county × year acres by group | `fsa_county_year.parquet` |
| S2-3 | E1-3/E4-1 `features/nass.py` Census features + flags + period map | `nass_county_period.parquet` |
| S2-4 | E5-1 `panel/spine.py` spine + left joins + diagnostic outer join | `data/processed/panel.parquet` |
| S2-5 | E5-2 invariant tests (panel rows = spine, worker conservation, no snapshot stacking) | `pytest` |

**DoD.** Panel row count = 830. Zero and NaN kept apart. Data dictionary updated.
**Demo.** Scatter of fruit/veg acres vs. workers. **Validate.** `make panel`; `make test`.

## Sprint 3: Baselines, revealed intensity, first exposure table (E7-1, E9-1, E9-2): the MVP
**Goal.** Persistence and NNLS baselines with a rolling-origin backtest, β per crop group (H1), and the scenario A/B/C wage bill per county.

| Task | Story | Output |
|---|---|---|
| S3-1 | E7-1 persistence baseline + rolling-origin backtest frame (train ≤ 2022 / val 2023 / test 2024–25) | `reports/models/backtest.csv` |
| S3-2 | E7-1 NNLS revealed intensity (workers per 1,000 acres by group) | `reports/models/nnls_beta.csv` |
| S3-3 | E9-1 load `data/external/aewr/aewr_mi.csv` (BT-04) into config-validated scenario inputs | `scenarios/inputs.py` |
| S3-4 | E9-2 wage bill A/B/C per county (predicted worker-hours × wage), relative to labor expense | `reports/scenarios/exposure.csv` |

**DoD.** Baselines reported. Exposure ranked. **Demo.** Top-15 exposure table. **Validate.** `make baselines scenarios`.

## Sprint 4: Hurdle model and reliance gap (E7-2, E7-3, E7-4)
Tasks:
- logistic + GBM classifier;
- log/Tweedie regressor vs. persistence;
- leave-one-year-out reliance gap ranking;
- permutation importance;
- H3 FY2026 descriptive check.

**DoD:** the model beats persistence or the report says it does not; time splits only.

## Sprint 5: Archetypes and figures (E8-1, E6-1)
Tasks:
- clustering with silhouette;
- archetype profile table;
- maps (exposure, reliance gap, archetype);
- trend figures.

## Sprint 6: Delivery (E10)
Tasks:
- run-all target;
- README appendix;
- report sections (KDD order, limitations);
- slide figures;
- final stop report.

Each sprint's tasks trace to the business question (forecast → E7, reliance gap → E7-3, archetypes → E8, exposure → E9) or to the rubric (two joined datasets → E5, KDD process → E10).
