# Notebook audit (S0-7): PROVISIONAL

**Status: PROVISIONAL.** The legacy notebook (`Wage Impact analysis of specialty crops.ipynb`,
127 cells, Colab) and its outputs (`raw_cache/`, `preprocessed_*`, `final_merged/`,
`h2a_workers_per_crop/`) are on the team Google Drive. Drive and Colab need a GVSU SSO
sign-in, which only a human can do, so these files are **not in this repository yet**.
Browser task **BT-03** (`docs/handoffs/browser_tasks.md`) downloads them into
`notebooks/legacy/` and `data/legacy/`.

This audit is built from three sources:
- the defect list in the kickoff (section 5);
- the team's `next_steps_integration_plan.md` and `H2A_FSA_Data_Architecture.md` (`docs/context/`);
- what the Sprint 0 profiles found in the raw data.

Each defect is marked:
- **confirmed from data**, when the raw data proves the defect would happen;
- **to confirm**, when only the notebook or its outputs can show it.

After BT-03, re-check the cell ranges (Sprint 1, task S1-0).

## Defects

| # | Defect (kickoff §5) | Verdict | Evidence in this repo |
|---|---|---|---|
| 1 | The H-2A catalog lumps Addendum B/C with Addendum A, and gets the right file only by sort order | **confirmed from data** (the risk is real) | In the same year folders, file names contain `AddendumA`, `Addendum_A`, `AddendumB_Employment`, `Addendum_B_Employ`, `Addendum_B_Housing` (and Addendum C). A loose `Addendum` match catches all of them. `data/catalog.py` uses one explicit regex per kind; see `reports/discovery/file_catalog.csv`. |
| 2 | FY2025 Addendum A used only the New_Form file (2,313 rows) | **confirmed from data** | FY2025 has two files: `H2A_Add_A_FY2025_Q4_Old` (67,783 rows, 7 columns) and `_New` (2,313 rows, 8 columns; adds WORK_STATE and PIECE_RATE_OFFER, drops CROP_ID). The MI Addendum A case share of 0.33 is only reproduced with both files (`anchors_check.csv`). |
| 3 | preprocessed_h2a: FY2016–19 workers, dates and county are missing (FY2020+ column names were used), and the MI filter included non-MI worksites | **confirmed from data** | FY2016–19 use other names: `NBR_WORKERS_CERTIFIED` / `NBR_WORKERS_REQUESTED`, `REQUESTED_START_DATE_OF_NEED`, `WORKSITE_COUNTY` (none in FY2016), `CASE_NO` in FY2018 (`h2a_schema_presence.csv`). MI employers with non-MI worksites: 8–187 rows per year (`h2a_mi_funnel.csv`). |
| 4 | The FSA ⇄ H-2A join used county name and fiscal-year YEAR, and copied county-year H-2A totals onto every FSA crop row (60,133 rows), so summing multiplies workers | to confirm (needs `final_merged`) | Structurally certain: FSA has about 70 rows per county-year (5,716–6,326 MI rows per year over 81–82 counties), so a broadcast join repeats each worker total about 70 times. Fix: build one county × crop-year table on each side, then join on `county_fips` × `crop_year` onto the spine. |
| 5 | Crop keywords on job titles give blueberries and cucumbers 0 workers | **confirmed from data** | Only 13.9% of MI cases have a job title naming any crop (`h2a_mi_job_titles.csv`; the top titles are FARMWORKER/LABORER, FARMWORKER, NURSERY WORKER). Addendum A has activities such as "CUCUMBER HARVEST" and "APPLE HARVEST" (`h2a_addendum_a_mi_crops.csv`), but it covers only 33–49% of MI cases. |
| 6 | The wage analysis mixes hourly and non-hourly units and ignores AEWR floors | partly confirmed | `WAGE_UNIT_OF_PAY` / `PER` has non-hourly units (FY2025: 2 cases); Addendum A carries piece rates. 79.6% of FY2025 MI cases offer exactly $18.15 (the AEWR floor), so floors dominate (`h2a_wage_tiers.csv`). |
| 7 | The NASS intro markdown is out of date (Census 2012, FY2015, Farm Labor Survey) | to confirm | The staged NASS files hold Census 2017 and 2022 only, plus survey data for 2018–2026 (`nass_file_inventory.csv`). |
| 8 | Paths are hard-coded to `/content/drive/MyDrive/...` | to confirm | The new code reads only through `configs/default.yaml` → `data/raw/`; the unit test `test_no_source_paths` fails on any `/content/drive` or `MyDrive` string in `src/`. |

## New defects and risks found in Sprint 0

| # | Finding | Effect on the legacy work | Fix (owner module) |
|---|---|---|---|
| 9 | FY2016 has no WORKSITE_COUNTY; county comes from the ZIP (82/83 cases), 1 case unresolved | Any county-text join silently loses FY2016 | geocoding cascade (`geo/`) |
| 10 | County text and ZIP disagree in 5–9% of MI cases (245 conflicts); 10 misspelled county names (Barrien, Gatriot, Leelanlau …) | Name joins drop or misplace cases | `geo_conflict` flag; precedence rule (Q5) |
| 11 | About 1% of cases per FY start in the previous calendar year (FY2025: 6 cases, 279 workers) | Using FY as crop year shifts workers; crop year 2025 is incomplete until FY2026 is staged | `crop_year` from the start date; `h2a_year_truncated` flag |
| 12 | About 80% of MI cases list more than one worksite (Addendum B Employment), and 240–850 Addendum B rows per year are in MI for cases whose primary worksite is outside MI | The primary-worksite county understates geographic spread and misses MI work by out-of-state employers | Addendum B allocation by TOTAL_WORKERS (Sprint 2, flagged) |
| 13 | FSA 2017/2021/2024/2025 sheets carry 1,772–15,160 formula-only padding rows (no state code; PLANTED_AND_FAILED_ACRES = 0) | National row counts disagree between readers; MI counts are unaffected | filter on STATE_CODE (already done) |
| 14 | FSA never lists Crawford (26039); Keweenaw (26083) is missing from 2019 on | A county-name join gives NaN, not 0, for these counties | spine + `fsa_missing_county` flag (Q4) |
| 15 | FSA intended use has a literal value `"Blank"` (about 98k acres per year) plus NaN/empty (about 55k, mostly CRP/fallow) | Fresh/processed splits lose acres | crop-group map rule (Q9) |
| 16 | FY2016–19 files hold one row per worksite (PRIMARY/SUB). Counting rows instead of `PRIMARY` master rows doubles cases (about 2,800 extra national rows per year) | Worker sums inflated | master-row rule (done in the profile) |

## Cell range → target module (PROVISIONAL: ranges come from the kickoff's description of the 127 cells; confirm after BT-03)

| Cells (approx.) | Purpose | Inputs | Outputs | Verdict | Target module |
|---|---|---|---|---|---|
| 1–10 | Setup, Drive mount, imports, hard-coded paths | Drive | — | drop | `config.py`, `settings.py` |
| 11–25 | H-2A file catalog + Excel ingestion (header-row detection, dtype=str, parquet cache) | H-2A xlsx | `raw_cache/*.parquet` | **reuse the idea, rewrite** (regex catalog, calamine) | `data/catalog.py`, `ingest/excel.py` (done) |
| 26–40 | Field extraction + `preprocessed_h2a`, MI filter | raw_cache | `preprocessed_h2a` | rewrite (defect 3) | `harmonize/h2a.py` via `configs/field_map.csv` |
| 41–55 | NASS Quick Stats client + pulls, intro markdown | NASS API | `NASS_MI/*.csv` | drop the client (pulls are staged); rewrite the docs (defect 7) | `ingest/nass.py` |
| 56–65 | Coverage checks | all | tables | rewrite as tests + `discovery/` | `discovery/*`, `tests/` |
| 66–80 | FSA 2019 exploration, sheet detection | FSA xlsx | `preprocessed_acreage` | reuse the sheet detection; rewrite the filters | `ingest/fsa.py`, `features/fsa.py` |
| 81–95 | Wage maps (folium/plotly) | preprocessed_h2a | HTML maps | rewrite after the units fix (defect 6) | `viz/` (Sprint 5) |
| 96–104 | FSA ⇄ H-2A join + crop keyword mapping | preprocessed_* | `final_merged` | **drop** (defects 4, 5) | `panel/spine.py` |
| ~105–112 | Per-crop allocation from Addendum A (worker-conservation check) | Addendum A | `h2a_workers_per_crop` | **reuse** the allocation and its conservation check; fix FY2025 (defect 2) | `harmonize/addendum_a.py` |
| 113–127 | Per-crop worker summaries, wage-impact tables | the above | figures | rewrite on the panel | `scenarios/`, `viz/` |
