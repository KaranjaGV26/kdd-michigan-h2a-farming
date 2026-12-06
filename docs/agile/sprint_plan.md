# Sprint plan

A sprint is a unit of work (3–6 small tasks) that ends tested, committed and reviewed. It is not a calendar period.
**Pacing.**
- The final presentation is **Dec 7, 2026** (D24). The Sprint 0 evidence (funnel, panel window, worker-hours, FSA vs Census, wage tiers) is what can be shown on that date.
- Sprints 1–3 then produce the **minimum viable analysis** (panel, baselines, one exposure table) for the report, assumed due Dec 12 (Q1b).
- Sprints 4–5 add the remaining Musts, and the Shoulds if time allows. Sprint 6 is delivery.

**Scope.**
- Data window FY2016–FY2025 = crop years 2016–2025; crop year 2025 is flagged truncated. FY2026 is deferred (D26).
- Target: certified workers.
- The addenda are FY2020+ enrichment (D27).

**Branches (D28).**
- Sprint branch `sprint-<n>-<slug>`.
- Each task on `s<n>/<task-slug>`, merged back with `--no-ff`.
- The human pushes and opens the PR to `main`.

All validation commands assume the repo root and `PYTHONUTF8=1`. Commands use `uv run` (D25).

---

## Sprint 1: Harmonized H-2A case table and county-year target (E1, E2): DONE 2026-12-06, see `sprint_1_report.md`
**Branch:** `sprint-1-h2a-harmonize`.
**Goal.** One MI certified case table FY2016–2025, geocoded, with crop_year, worker-hours and hourly wage, plus the county × crop-year target. Also an addendum profile for the FY2020+ enrichment.

| Task | Story | Output |
|---|---|---|
| S1-0 | *skipped: BT-03 not done* (if BT-03 done) re-check `notebook_audit.md` cell ranges | audit no longer PROVISIONAL |
| S1-1 | E1-1 `ingest/h2a.py` thin loader over `ingest/raw.py` (main, Addendum A, Addendum B Employment + Housing) | loader + tests |
| S1-2 | E2-1 `harmonize/h2a.py`: canonical table, master rows, MI/certified filters with waterfalls | `data/interim/h2a_cases.parquet`, `reports/harmonize/waterfall_*.csv` |
| S1-3 | E2-2 `geo/geocode.py` cascade with `geo_method` / `geo_conflict`, checked against the Census ZCTA→county file when BT-07 is staged (`geo_border_zip`, D30) | geo report |
| S1-4 | E2-3 worker-hours, hourly wage, `h2a_year_truncated`; `h2a_county_year` | `data/interim/h2a_county_year.parquet` |
| S1-5 | Invariant tests: unique keys, FIPS format, anchors reproduced from the harmonized table | `pytest` |
| S1-6 | E2-7 profile Addendum B Housing (columns, MI coverage) → add to the field map and data dictionary | `reports/discovery/h2a_addendum_b_housing.csv` |

**DoD.** Anchors still PASS. Waterfall CSVs and `reports/harmonize/README.md` (stage log). Tests green. Committed.
**Demo.** `h2a_county_year` top-10 counties by workers, per year.
**Validate.** `uv run python -m h2a_exposure.harmonize.h2a`; `uv run pytest -q`; open `reports/harmonize/h2a_cases.md`.

## Sprint 2: FSA + NASS features and the spine panel (E3, E4, E5): DONE 2026-12-06, see `sprint_2_report.md`
**Branch:** `sprint-2-panel`.
**Goal.** The panel `county_fips × crop_year` (83 × 10), with the target, FSA crop-group acres, Census features and the FY2020+ addendum features, all invariants green.

| Task | Story | Output |
|---|---|---|
| S2-1 | E3-1 apply Q9 → approved crop-group map | `configs/fsa_crop_group_map.csv` |
| S2-2 | E1-2/E3-2 `features/fsa.py` county × year acres by group | `fsa_county_year.parquet` |
| S2-3 | E1-3/E4-1 `features/nass.py` Census features + flags + period map | `nass_county_period.parquet` |
| S2-4 | E5-1 `panel/spine.py` spine + left joins + diagnostic outer join | `data/processed/panel.parquet` |
| S2-5 | E2-5/E2-7 addendum features: worksite count and Addendum B worker allocation by county; Addendum A activity shares (weights sum to 1); housing capacity. FY2016–19 = NaN + era flag | `h2a_addendum_county_year.parquet` |
| S2-6 | E5-2 invariant tests (panel rows = spine, worker conservation, no snapshot stacking) | `pytest` |

**DoD.** Panel row count = 830. Zero and NaN kept apart; missing FSA counties are NaN + `fsa_missing_county` (D17). Data dictionary updated.
**Demo.** Scatter of fruit/veg acres vs. workers. **Validate.** `uv run python -m h2a_exposure.panel.spine`; `uv run pytest -q`.

## Sprint 3: Baselines, revealed intensity, first exposure table (E7-1, E9-1, E9-2): the MVP: DONE 2026-12-06, see `sprint_3_report.md`
**Branch:** `sprint-3-baselines-exposure`.
**Goal.** Persistence and NNLS baselines with a rolling-origin backtest, β per crop group (H1), and the scenario A/B/C wage bill per county.

| Task | Story | Output |
|---|---|---|
| S3-1 | E7-1 persistence baseline + rolling-origin backtest frame (train ≤ 2022 / val 2023 / test 2024; crop year 2025 reported separately as truncated) | `reports/models/backtest.csv` |
| S3-2 | E7-1 NNLS revealed intensity (workers per 1,000 acres by group) | `reports/models/nnls_beta.csv` |
| S3-3 | E9-1 load `data/external/aewr/aewr_mi.csv` (BT-04) into config-validated scenario inputs | `scenarios/inputs.py` |
| S3-4 | E9-2 wage bill A/B/C per county (predicted worker-hours × wage), relative to labor expense | `reports/scenarios/exposure.csv` |

**DoD.** Baselines reported. Exposure ranked. **Demo.** Top-15 exposure table. **Validate.** `uv run python -m h2a_exposure.models.baselines`; `uv run python -m h2a_exposure.scenarios.exposure`.

## Sprint 4: Hurdle model and reliance gap (E7-2, E7-3, E7-4): DONE 2026-12-06, see `sprint_4_report.md`; H3 moved to Stretch (FY2026 deferred)
Tasks:
- logistic + GBM classifier;
- log/Tweedie regressor vs. persistence;
- leave-one-year-out reliance gap ranking;
- permutation importance;
- H3 FY2026 descriptive check (only if FY2026 is brought into the window; otherwise moved to Stretch).

**DoD:** the model beats persistence or the report says it does not; time splits only.

## Sprint 5: FY2026 rerun and incremental report (D47–D49): DONE 2026-12-06, see `sprint_5_report.md`
Tasks:
- stage FY2026 H-2A and FSA 2026, extend the window, addenda observed-years rule;
- FSA snapshot-timing check; OEWS rows vs offers by filing date;
- rerun pipeline, models, scenarios; notebooks 01–11; H3 descriptive;
- report builder (sections 1–4 from the outputs).

## Sprint 6: Archetypes and figures (E8-1, E6-1): DONE 2026-12-06, see `sprint_6_report.md`
Tasks:
- clustering with silhouette;
- archetype profile table;
- maps (exposure, reliance gap, archetype);
- trend figures.

## Sprint 7: Delivery (E10) — DONE (2026-12-06, `docs/agile/sprint_7_report.md`)
Tasks:
- run-all target;
- README appendix;
- report: add archetypes, figures and map to `report.build`; review;
- slides (E10-3): last, only after the notebooks are reviewed; white background; every number traced to a notebook cell;
- final stop report.

Every sprint also extends the lifecycle notebooks (E10-4): Sprint 2 adds `05_fsa_nass_features` and `06_panel_join`; Sprints 3–4 add the model notebooks. A sprint is done only when its notebooks run on the real data.

Each sprint's tasks trace to the business question (forecast → E7, reliance gap → E7-3, archetypes → E8, exposure → E9) or to the rubric (two joined datasets → E5, KDD process → E10).
