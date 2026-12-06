# Decisions log

Each entry has an ID, the decision, its evidence and its status:
- **FIXED**: from the kickoff §3; do not change;
- **TAKEN**: an engineering choice;
- **PROVISIONAL**: a default awaiting an answer in `questions.md`.

| ID | Decision | Evidence | Status |
|---|---|---|---|
| D01 | `crop_year` = calendar year of the employment start date (FY2020+ falls back to `EMPLOYMENT_BEGIN_DATE`); crop year y is complete only when FY y and FY y+1 are loaded | `h2a_crop_year_vs_fy.csv`: 0.6–2% of cases per FY start in the previous year; none start in FY+1 | FIXED; data agree |
| D02 | Key = 5-character string `county_fips` `^26\d{3}$`; names never join | 10 misspelled county texts (`h2a_mi_unmatched_county_text.csv`) | FIXED; data agree |
| D03 | MI = worksite state only | MI employers with non-MI worksites: 8–187 rows per year, excluded and counted (`h2a_mi_funnel.csv`) | FIXED |
| D04 | Certified = status contains `CERTIFICATION` (after upper-casing) | FY2020+ spells it `CERTIFICATION (EXPIRED)`, which the substring covers (`h2a_mi_status_counts.csv`) | FIXED; data agree |
| D05 | One master row per case: FY2016–19 first `PRIMARY`/`PRMARY` row, else the first row; FY2020+ the first row | National duplicates: about 2,800 per year in FY16–19 (SUB rows); 4 in FY2020, 2 in FY2021; MI 0 | FIXED; data agree |
| D06 | Never sum workers across Addendum A rows | Addendum A has no worker column; observed rows exceed `TOTAL_ADDENDUM_A_RECORDS` slightly | FIXED |
| D07 | FY2026 is partial (Q3) and not staged; **deferred** (see D26) | `verify_data.csv` passes with the window ending at FY2025 | FIXED; deferred |
| D08 | Stage `data/raw/` **in place**: register, hash (SHA-256) and lock read-only; never re-copy or duplicate | Free disk 5.5 GB; `data/raw` already holds the Drive mirror | TAKEN (human, Q8) |
| D09 | Config file is `configs/default.yaml` (the skill's naming) instead of `configs/config.yaml`; `python -m h2a_exposure.config` prints the paths (instead of `h2a_exposure.utils.config`) | The ds-project-scaffold convention takes precedence when the kickoff layout differs (kickoff §7: "adapted to the skill's naming") | TAKEN |
| D10 | Excel is read once with calamine (openpyxl fallback), all cells as strings, and cached to `data/interim/raw_cache/<kind>/*.parquet` with a `.meta.json` | All files read; header row detected (FSA 2024/2025: row 1) | TAKEN |
| D11 | FSA final snapshot = latest parsed date in the crop-year window Jul 1 y → Jun 30 y+1; 2019 snapshots kept for the cumulative proof | `fsa_snapshot_choice.csv`; 2019 MI rows 5,996 → 6,206 with acres increasing (anchors PASS) | TAKEN |
| D12 | FSA padding rows (no `STATE_CODE`) are ignored; the MI filter is on `STATE_CODE` == 26 | 2017/2021/2024/2025 have 1,772–15,160 formula-only rows; MI rows unaffected | TAKEN |
| D13 | County geocoding: county text → ZIP (offline `zipcodes` package) → city (single-county) → unresolved; `geo_method`, `geo_conflict` | FY2016 has no county text (ZIP resolves 82/83); text vs ZIP agree 91–95% | TAKEN; precedence **PROVISIONAL** (Q5) |
| D14 | Panel window = 10 crop years, 2016–2025; crop year 2025 carries `h2a_year_truncated = 1` (FY2026 not loaded) | 830 county-years, 62 active counties (`panel_window.csv`) | TAKEN (human, Q6) |
| D15 | Target: certified H-2A workers per `county_fips` × `crop_year`; worker-hours secondary (scenario input) | Kickoff §3; worker-hours units checked (`worker_hours_check.csv`) | TAKEN (human, Q7) |
| D16 | Training scope Michigan only | Kickoff §3 | **PROVISIONAL** (kickoff) |
| D17 | FSA counties with no rows (Crawford 26039 all years; Keweenaw 26083 from 2019) are **unobserved**: NaN acres + `fsa_missing_county = 1`, kept on the spine, excluded from fits that need acres | `fsa_mi_year_summary.csv` | TAKEN (human, Q4) |
| D18 | FSA "Blank" intended use for fruit/veg → `_UNSPECIFIED` group | `fsa_mi_profile.md`; human unsure → ask_chat_01 Q7 | **PROVISIONAL** (Q9) |
| D19 | Target uses the primary worksite (comparable 2016–2025). The FY2020+ Addendum B allocation by `TOTAL_WORKERS` is a sensitivity check and a feature (multi-worksite share, out-of-state employers' MI worksites) | About 80% of cases have more than one worksite (`h2a_addendum_b_profile.csv`) | TAKEN (human, Q10) |
| D20 | Net cash farm income is not in the NASS pull; the exposure denominator is hired + contract labor expense (Census) | `nass_feature_candidates.csv` (NOT FOUND) | TAKEN |
| D21 | NASS Census 2017 → crop years ≤ 2021; 2022 → ≥ 2022; `(D)` → NaN + flag; `(Z)` → 0 + flag | Suppression rates in `nass_feature_candidates.csv` | TAKEN |
| D22 | NASS state yield/price series (2018+) are context only, not panel features | The series start in 2018 and would cut the 2016 window | TAKEN |
| D23 | Crop labels on cases (job title / Addendum A) are not used for the main model; revealed intensity (NNLS of workers on acres by crop group) answers the per-crop question | Job titles name a crop in 13.9% of MI cases; Addendum A covers 33–49% | TAKEN (kickoff method) |
| D24 | Final presentation on **Dec 7, 2026**. The report date is assumed to be Dec 12 | Human; syllabus | TAKEN; report date **PROVISIONAL** (Q1b) |
| D25 | Commands are documented as `uv run python -m …` (the Makefile is kept but optional) | Human preference (Q2) | TAKEN |
| D26 | Data window ends **FY2025** for now: `h2a.fiscal_years` and `data.required` stop at 2025; the FY2026 anchors are kept as a comment in `configs/default.yaml`; BT-01 is no longer blocking | Human; verify all PASS, anchors 36/36 PASS | TAKEN |
| D27 | The addenda are H-2A sources in their own right (FY2020+), not just a crop label: Addendum A → crop/activity shares, wage and piece-rate offers per case (weights sum to 1; never sum workers); Addendum B Employment → worksite count, workers per worksite, county spread; Addendum B Housing → housing type/capacity (to profile in Sprint 1). FY2016–19 values are **unobserved** (NaN + era flag), never 0 | Human; `h2a_addendum_a_coverage.csv`, `h2a_addendum_b_profile.csv` | TAKEN |
| D28 | Git workflow: `main` ← PR ← sprint branch `sprint-<n>-<slug>` ← task branch `s<n>/<task-slug>`. Task branches are merged into the sprint branch with `--no-ff`. Only the human pushes and opens PRs. No AI co-author trailers in commit messages | Human | TAKEN |
| D29 | 2026 Skill I rate = **$13.78** (Skill II $17.47; Aug 2026 update $14.45 / $17.64), cited to US DOL OFLC AEWR table (flag.dol.gov/wage-data/adverse-effect-wage-rates), Federal Register 91(147) Aug 3 2026, MSU Extension “What the new AEWR rule means for Michigan’s H-2A employers”. $13.77 = MSU’s observed modal certified offer, not the rate | Statewide check: our scenario-B saving $43 M (19%) sits inside MSU’s published $24–53 M (11–24%) | TAKEN (human, Q3) |
| D30 | County text vs ZIP gets an external check: the **Census 2020 ZCTA5 → County relationship file** (public, pipe-delimited, land-area overlap per ZCTA × county; BT-07). A case whose county text is one of the counties its ZIP overlaps is *consistent* (`geo_border_zip = 1`), not a conflict; only a county text outside the ZIP’s counties is `geo_conflict = 1`. Fallbacks: the HUD-USPS ZIP–County crosswalk (address-weighted, free HUD account) and the Census Geocoder on `WORKSITE_ADDRESS` for the remaining conflicts | `h2a_mi_county_zip_conflicts.csv` (245 cases); the offline `zipcodes` package gives one county per ZIP, which over-counts conflicts on border ZIPs | TAKEN; precedence stays **PROVISIONAL** (Q5) |
| D31 | Worksite geocoding: cascade county text → ZIP → city (only cities inside one Michigan county); precedence is a config value `geo.precedence` (default `county_text`); nothing is dropped | 3,515 / 3,515 cases resolve; the one FY2016 case Sprint 0 left unresolved (30 workers) resolves by city, so crop year 2016 = 3,932 workers (was 3,902) | TAKEN; precedence PROVISIONAL (Q5) |
| D32 | Addendum B Housing = county × crop-year enrichment by **housing-site county** (sites, units, occupancy of extra sites); NaN before FY2020; the main-form housing site is not added yet | ~49% of MI cases list extra housing; 99%+ of their sites are in Michigan | TAKEN (S1-6) |
| D33 | Master row FY2016–19: the raw indicator is `PRI`/`SUB`; the rule accepts `PRI`, `PRIMARY` and `PRMARY` | `reports/harmonize/h2a_mi_cases_waterfall.csv` | TAKEN |
