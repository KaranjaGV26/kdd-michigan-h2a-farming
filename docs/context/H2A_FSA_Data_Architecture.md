# Data Architecture: Linking H-2A Labor Demand to FSA Land Base (Michigan, 2016–2025)

## 1. Why the previous join returned ~0 matches

The earlier join treated H-2A and FSA as two tables of the same entity. They are not. They measure different things about the same place and season:

| | H-2A disclosure (DOL OFLC) | FSA crop acreage (USDA) |
|---|---|---|
| What a row is | One labor-certification *case* (an employer's request for workers) | One *county × crop × type × intended-use × irrigation* acreage cell |
| Role | Labor **demand** (a flow, with a season) | Land **base** (a stock, a year-end snapshot) |
| Natural key | `CASE_NUMBER` | `(year, county, crop_code, crop_type, intended_use, irrigation)` |
| Geography | Free text: county, city, ZIP (as filed by the employer) | Clean FIPS (`STATE_COUNTY_CODE`) |
| Time | Fiscal year (Oct–Sep), plus start/end dates | Crop year; the file is the latest cumulative snapshot |
| Crop | **None** in FY2020+ main files (only via Addendum A) | Explicit |

There is no foreign key, so any row-level join is invalid. The two tables share only a place and a season. The architecture therefore joins them as two fact tables at the same grain, `county_fips × crop_year`, and treats crop as an optional analytic layer rather than a key.

## 2. Verified format findings (from the Drive folders and the notebook outputs)

* **Folders.** `H-2A DATA` (year subfolders; each holds the main file plus Addendum A/B files), `USDA Crop Acreage Data` (year subfolders of monthly snapshots plus `Data_Source.txt` pointing to the FSA FOIA reading room), `preprocessed_h2a` (`H2A_MI_2016…2025.csv`), `preprocessed_acreage` (`FSA_MI_2016…2025.csv` plus `FSA_MI_2016_2025_Consolidated.csv`), `final_merged` (the failed merges).
* **Saved H-2A files carry only 16 columns for FY2016 (checked directly).** The notebook log says 37 of the 51 target columns were missing for FY2016–FY2019 and only 2–3 for FY2020+. The target list used new-era names, so the FY2016–19 files lost `NBR_WORKERS_CERTIFIED`, `REQUESTED_START_DATE_OF_NEED` and `WORKSITE_COUNTY`.
**FY2019 is inside the team window, so it currently has no worker counts, start dates or county.** This is not a join problem; it is an extraction gap. `reextract_h2a_year()` in the pipeline repairs it from `field_map_approved.csv`.
* **`YEAR` in the saved H-2A files is the DOL fiscal-year folder**, not the crop year. Example: FY2016 rows contain Jan 2016 decisions of cases filed in Dec 2015.
* **The H-2A filter was `WORKSITE_STATE == MI` OR `EMPLOYER_STATE == MI`.** The 2016 file contains Michigan employers whose worksites are in NE, GA, SC, CO and IN, and FL contractors working in MI. The first group must be dropped, because the worksite determines the county.
* **FSA columns** (16, verified on the 2019 file): `State Code, County Code, Crop Code, State, County, State County Code, Crop, Crop Type, Intended Use, Irrigation Practice, Planted Acres, Volunteer Acres, Failed Acres, Prevented Acres, Not Planted Acres, Planted and Failed Acres`. `State County Code` is already a 5-character FIPS (`26005`).
* **FSA monthly files are cumulative.** For 2019 the latest file is `2019_fsa_acres_web_010220.xlsx` (Michigan: 6,206 rows). Stacking snapshots multiplies acreage.
* **ZIP is a usable second key.** `WORKSITE_POSTAL_CODE` is present for FY2016 onward, with a few malformed values (e.g. `4844`). ZIP → county can therefore recover the county where the county text is blank, misspelled (`Iona`) or a township (`Whitewater Township`).

## 3. Architecture: a conformed-dimension constellation, not a table-to-table join

```
RAW (immutable) STAGING (typed, harmonised) DIMENSIONS (conformed) FACTS (same grain) INTEGRATION MART
H-2A xlsx ───► h2a_raw ─► master-case, certified, ─┐
FY2019-26 (csv) MI-worksite, dates, $ │ dim_county (83 FIPS,
├──► geocode cascade ─► dim_county ──► fact_h2a_county_year ─┐
│ county_text → ZIP → city (cases, workers, │
FSA xlsx ───► fsa_raw ─► 1 snapshot/yr, FIPS, │ worker-days, wage) ├─► panel (83 × years spine)
2016-25 (csv) net acres, crop group ───┘ dim_time (crop_year) ──────────► fact_fsa_county_year ──┘ + flags, intensity,
dim_crop_group (editable map) (acres by group/crop) reliance index
```

### 3.1 Conformed dimension 1: `dim_county` (the join key)
* Built from the 83-row NASS crosswalk (embedded fallback: Michigan FIPS are alphabetical odd numbers 26001…26165).
* A single `norm_name()` is applied to every county or city string on both sides: uppercase, strip punctuation and "County/Township", and map ST / ST. / SAINT to SAINT.
* County names are never a key. They are only a route to the FIPS.

### 3.2 Geocoding cascade for H-2A (with provenance)
Rows are resolved in this order, and each resolved row records `geo_method` and `geo_conflict`:
1. `WORKSITE_COUNTY` text matched to `dim_county` (or to `county_aliases.csv`).
2. `WORKSITE_POSTAL_CODE` (5 digits) → county, via the `zipcodes` package (offline, 1,171 Michigan ZIPs).
3. `WORKSITE_CITY` → county, **only for cities that lie entirely in one county**.
4. Otherwise unresolved. The row is reported by worker weight and never guessed.

The county-text vs ZIP **agreement rate** (rows where both exist) is the validation metric for this stage. Disagreements are written to `county_name_vs_zip_conflicts.csv`.

### 3.3 Conformed dimension 2: `crop_year` (temporal alignment)
* Primary rule (team decision): `crop_year` = calendar year of the employment start date (`REQUESTED_BEGIN_DATE`; FY2019 uses `REQUESTED_START_DATE_OF_NEED`). If the start date is missing, the decision year is used and the row is flagged.
* Sensitivity: **worker-days** are allocated to calendar years by overlap of the [start, end] season, so a case running Oct–Mar is split across two crop years.
* Completeness: crop year *y* is fully observed only if FY *y* and FY *y+1* are available (October–December starts sit in the next fiscal-year file). The panel carries `h2a_year_observed` and `h2a_year_truncated`.

### 3.4 Fact tables, same grain: `(county_fips, crop_year)`

| `fact_h2a` | `fact_fsa` |
|---|---|
| certified cases only (all statuses containing CERTIFICATION, incl. PARTIAL/EXPIRED) | one snapshot per year, key uniqueness asserted (raises on stacked snapshots) |
| one master row per `CASE_NUMBER` (never sum duplicate or worksite rows) | `acres_net`: GRAZING rows are dropped from a cell that also reports another use, so dual-use acres are counted once (`acres_gross` also kept) |
| `workers_cert`, `workers_req`, `n_cases`, `worker_days`, `avg_hourly_wage` (hourly units only) | `acres_FRUIT / VEGETABLE / FIELD_CROP / OTHER`, plus per-crop acres for apples, blueberries, cucumbers, squash, asparagus, tomatoes, `acres_failed`, `acres_prevented` |

Crop groups come from an editable `fsa_crop_group_map.csv` written on the first run.

### 3.5 The integration step has two parts
1. **Diagnostic join.** FULL OUTER on `(county_fips, crop_year)` with `validate="one_to_one"` and an indicator. The row count must equal the union of keys. It prints `both / h2a_only / fsa_only` in keys, workers and acres.
2. **Analytic product: the spine panel.** 83 counties × all crop years, with both facts left-joined on. This is the better design because:
* It never loses a county-year, so no county silently drops out of the model.
* It separates a **structural zero** (the year was observed and the county had no record, so 0) from **unobserved** (the year's file lacks workers, so `NaN`). Nothing is imputed.
* `h2a_present`, `fsa_present`, `h2a_year_observed` and `fsa_year_observed` travel with every row.

### 3.6 Crop is a bridge, not a key
Crop only enters through the optional Addendum A layer (FY2020+, after a reviewed crosswalk), with each case's workers split equally over its distinct crops (weights sum to 1). Workers are never summed across joined crop rows.

## 4. The analytic idea: revealed labour intensity

The two tables are unrelated row by row, but **acres should explain workers**. A non-negative least-squares fit on the observed panel estimates the H-2A workers that one thousand acres of each crop group attracts:

> workers(c,t) = Σ_g β_g · acres_g(c,t) + ε, β_g ≥ 0

* β is **revealed** labour intensity. It needs no external labour-hours-per-acre figures.
* A leave-one-year-out prediction gives `expected_workers`, so no county-year is predicted by a model that saw it.
* `h2a_reliance_gap = observed − expected` and `h2a_reliance_ratio = observed / expected` rank counties by how much more (or less) H-2A labour they use than their crop mix predicts. That is a defensible operational definition of "dependency".
* On the synthetic test data this recovered the planted structure (R² 0.78 in-sample, 0.77 leave-one-year-out; fruit/vegetable β large, field crops ≈ 0). **This is a code test, not a result on your data.**

## 5. Validation battery (all print and save CSVs)
* Row-count waterfalls for each source, and the join waterfall in keys, workers and acres.
* dtype, whitespace and leading-zero checks on both keys (`^26\d{3}$`), plus an assertion on the FIPS format.
* Year-offset test (−1, +1) and a fiscal-year-key test, always printed.
* Discrepancy files: workers with no or tiny acreage, acreage with no workers, H-2A-only keys, share of workers in county-years with acreage, year-over-year swings above 30%, FSA county-name vs FIPS disagreements, and unresolved county values with fuzzy suggestions.

## 6. Threats to validity (for the paper)
1. **Worker undercount.** Only the primary worksite is in the main file. Additional worksites (Addendum B) and labor contractors who move crews across counties are undercounted.
2. **Certified is not employed.** Certified workers are an upper bound on employed H-2A workers.
3. **Workers cannot be tied to crops** in FY2020+ main files. Crop-level results rest on Addendum A, which is incomplete for FY2025 (2,313 rows).
4. **FSA covers only programme-reported acres.** Acreage is a proxy for land base, and the crop-group map is a judgement.
5. **FY2026 is partial** and is the first year under the new AEWR rule. It has no FSA counterpart yet.
6. **Small panel.** Roughly 15–25 H-2A-heavy counties × 6–7 years limits model complexity; use leave-one-year-out or grouped CV, never random splits.

## 7. Open items before running on real data
* Re-extract FY2019 (and FY2016–18 only if they are ever needed) with the field map.
* Review `fsa_crop_group_map.csv` and `county_aliases.csv` after the first run.
* Confirm the saved `FSA_MI_{year}.csv` files hold one snapshot per year (the pipeline stops if not).
