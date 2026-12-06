# Browser task cards

Run these with Claude in your browser (Brave/Chrome), signed in with **your** GVSU account where Drive is involved; the SSO sign-in is yours to do.
Save downloads into a staging folder **outside** the repo, e.g. `C:\dev\school\h2a_downloads\`. Then register them with the staging script, which copies, hashes and locks:

```bash
uv run python -m h2a_exposure.data.stage_raw --source "C:/dev/school/h2a_downloads"
uv run python -m h2a_exposure.data.verify
```

Never save directly into `data/raw/` (it is read-only).
Downloads for `data/external/` (BT-04 onward) go straight into that folder.

---

## BT-01: FY2026 Q3 H-2A files (deferred, Could: the data window ends FY2025, D26)
- **Source:** team Google Drive, folder `H-2A DATA/2026/` (owner of the team Drive).
  - `H-2A_Disclosure_Data_FY2026_Q3.xlsx`: 77.5 MB, Drive id `161poHZBg7iVeAU55cvs_FFrVh-NlrZdb`.
  - `H-2A_Addendum_A_FY2026_Q3.xlsx`: 3.6 MB, Drive id `1AnyZCp7HtPsSv5XWbWmGN4FsmbXDvbro`.
  - Fallback, if Drive fails: DOL OFLC Performance Data page (flag.dol.gov → Programs → Performance Data → H-2A FY2026 Q3).
- **Save to:** `C:\dev\school\h2a_downloads\` with the original file names.
- **Check:** add 2026 back to `data.required` / `h2a.fiscal_years` and the two anchors kept as a comment in `configs/default.yaml`. Then `verify` gives all PASS, and `uv run python -m h2a_exposure.discovery.anchors` gives 38 PASS (main 20,638 rows; Addendum A 65,232 rows).

## BT-02: DOL record layouts (Should)
- **Source:** team Drive `H-2A DATA/<FY>/` record layout PDFs (FY2016–FY2019 main, FY2020–FY2026 main and Addendum A). Skip the FY2015 docx.
- **Save to:** `C:\dev\school\h2a_downloads\layouts\`, original names (the catalog classifies `*Record_Layout*`).
- **Check:** `reports/discovery/file_catalog.csv` lists `h2a_record_layout` rows for each FY.

## BT-03: Legacy notebook + outputs (Should; finishes the S0-7 audit)
- **Source:** team Drive. Notebook `Wage Impact analysis of specialty crops.ipynb` (Drive id `1ReglgMlq9tBCezhnK9CKzL_UBVP8eo5o`, about 3 MB; *File → Download → .ipynb* from Colab). The teammate's `h2a_fsa_master_dataset.ipynb`. Folders `processed/raw_cache`, `preprocessed_h2a`, `preprocessed_acreage`, `final_merged`, `h2a_workers_per_crop`.
- **Save to:**
  - notebooks → `notebooks/legacy/` (unchanged; outputs stripped by pre-commit is fine);
  - output folders → `data/legacy/<same folder name>/`.
  - Check free disk first: these may be several hundred MB, and only about 6 GB is free.
- **Check:** `data/legacy/preprocessed_acreage/FSA_MI_2016_2025_Consolidated.csv` exists, so the S0-5 stacking check can run.

## BT-04: Michigan AEWR, OEWS tiers and minimum wage: **DONE 2026-12-06 (D43)**
- Done by code: the 13 source documents are saved in `data/external/aewr/sources/` and
  `uv run python -m h2a_exposure.scenarios.rate_sources` writes `aewr_mi.csv` from them. The only human step left is the hand check (Q13).
- Original card, kept for reference:
- **Sources:**
  - DOL OFLC, *Adverse Effect Wage Rates* page on flag.dol.gov: Michigan AEWR for each year 2016–2025; the 2026 OEWS-based Skill I / Skill II table and its 2026-08-03 update; the ACA adjustment.
  - Michigan LEO (Wage & Hour Division) page for the state minimum wage in force on 2027-01-01.
- **Save to:** `data/external/aewr/aewr_mi.csv`, one row per rate and period, hand-checked, with the columns
  `effective_date,end_date,rate_type,skill_level,wage_usd,aca_adjustment_usd,source_url,checked_by`
  (`rate_type` = `AEWR`, `OEWS` or `MI_MIN_WAGE`; `skill_level` = `I`/`II` on OEWS rows, empty otherwise; `end_date` empty if still in force; `checked_by` = your initials). Save each source page as PDF in the same folder.
- **Check (automatic):** `uv run python -m h2a_exposure.scenarios.exposure` compares every AEWR row with the most frequent wage offered by Michigan certified cases that start while it is in force, and stops if they differ. OEWS and minimum-wage rows cannot be checked against the H-2A data, so check them by hand against the PDFs.

## BT-05: County boundaries: **DONE 2026-12-06 (D51)**
- Downloaded from the URL in `configs/default.yaml` (`geo.boundaries_url`) to `data/external/boundaries/`; `uv run python -m h2a_exposure.geo.boundaries` checks it against the spine (83 = 83, none missing, none extra) and records its SHA-256 in `reports/geo/boundaries_check.csv`.
- Original card:
- **Source:** US Census cartographic boundary files, `cb_2023_us_county_500k.zip`.
- **Save to:** `data/external/boundaries/`.
- **Check:** 83 features with STATEFP 26.

## BT-06: Net cash farm income (Could)
- **Source:** USDA NASS Quick Stats web UI. Census, county level, Michigan, 2017 and 2022, short_desc `INCOME, NET CASH FARM, OF OPERATIONS - NET INCOME, MEASURED IN $`. Download as CSV.
- **Save to:** `data/external/nass_income/nass_net_cash_income_mi.csv`.
- **Check:** 2 years × up to 83 counties; suppression rate is reported by `discovery.nass_profile` after a config change.

## BT-07: ZIP → county validation file (Should, Sprint 1 geocoding, D30)
- **Source:** US Census Bureau, *2020 Census Relationship Files* page (census.gov → Geography → Reference Files → Relationship Files, 2020) → *ZIP Code Tabulation Areas* → **2020 ZCTA5 to 2020 County** national file `tab20_zcta520_county20_natl.txt` (pipe-delimited, UTF-8). Layout: the *2020 ZCTA record layout* page; explanation PDF `explanation_tab20_zcta520_county20_natl.pdf`. No account needed.
- **Save to:** `data/external/zip_county/tab20_zcta520_county20_natl.txt` (original name) + the explanation PDF beside it.
- **Check:** `GEOID_ZCTA5_20` and `GEOID_COUNTY_20` columns present; Michigan rows (`GEOID_COUNTY_20` starting `26`) cover 83 counties; most ZCTAs 48xxx–49xxx. Sprint 1 task S1-3 reads it via `configs/default.yaml`.
- **Fallback (optional):** HUD-USPS ZIP–County crosswalk (huduser.gov, *USPS ZIP Code Crosswalk Files*, latest quarter, ZIP-COUNTY with `RES_RATIO`/`TOT_RATIO`). It needs a free HUD account, which you create; save to the same folder.

## BT-08: Census Geocoder for the remaining conflicts (Could, after BT-07)
- **Source:** geocoding.geo.census.gov → *Address Batch* (benchmark Public_AR_Current, vintage Current_Current, “Find Geographies”).
- **Input:** the CSV Sprint 1 writes, `reports/harmonize/geo_conflicts_for_geocoder.csv` (id, street, city, state, ZIP; business worksite addresses only, at most 10,000 rows).
- **Save to:** `data/external/zip_county/census_geocoder_conflicts_result.csv`.
- **Check:** each row has a matched county FIPS or “No_Match”; Sprint 1 reports how many conflicts it settles.
