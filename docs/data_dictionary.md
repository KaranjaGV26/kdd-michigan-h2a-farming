# Data dictionary (v0, Sprint 0)

Raw sources as staged, plus the tables planned for Sprints 1–3. Column names are
the cleaned names produced by `ingest/excel.py`:
- strip;
- upper-case;
- whitespace → `_`.

Every raw file is listed with its SHA-256 in `data/MANIFEST.csv`. Exact column lists for
each file and year are in:
- `reports/discovery/h2a_raw_columns.csv`;
- `h2a_schema_presence.csv`;
- `nass_file_inventory.csv`.

Canonical H-2A names → per-era raw names are in `configs/field_map.csv`.

## Raw sources (`data/raw/`, read-only)

### H-2A disclosure, main (`data/raw/H-2A DATA/<FY>/`), US DOL OFLC

Grain: FY2016–19 one row per case × worksite (`PRMARY/SUB`, FY2018 `PRIMARY_SUB`); FY2020+ one row per case (first row = master).
Key: `CASE_NUMBER` (FY2018: `CASE_NO`).

Staged files:
- FY2016–FY2025 Q4 (the data window, D26);
- FY2026 Q3 deferred (BT-01).

National rows: FY16 11,597 · FY17 12,930 · FY18 14,452 · FY19 15,877 · FY20 14,063 · FY21 16,334 · FY22 19,088 · FY23 20,881 · FY24 22,621 · FY25 24,526.

| Canonical | FY2016–18 | FY2019 | FY2020+ | Notes |
|---|---|---|---|---|
| case_number | `CASE_NUMBER` / `CASE_NO` (FY18) | `CASE_NUMBER` | `CASE_NUMBER` | string |
| case_status | `CASE_STATUS` | `CASE_STATUS` | `CASE_STATUS` | upper-case; certified = contains `CERTIFICATION` (FY20+ `CERTIFICATION (EXPIRED)`) |
| employment_start_date | `REQUESTED_START_DATE_OF_NEED` | same | `REQUESTED_BEGIN_DATE` → fallback `EMPLOYMENT_BEGIN_DATE` | defines `crop_year` |
| employment_end_date | `REQUESTED_END_DATE_OF_NEED` | same | `REQUESTED_END_DATE` → fallback `EMPLOYMENT_END_DATE` | |
| worksite_state | `WORKSITE_STATE` | same | `WORKSITE_STATE` | the MI filter uses this field only |
| worksite_county | not in FY2016; `WORKSITE_COUNTY` FY17–18 | `WORKSITE_COUNTY` | `WORKSITE_COUNTY` | free text; misspellings; never a join key |
| worksite_postal_code | `WORKSITE_POSTAL_CODE` | same | same | ZIP → county fallback |
| workers_certified | `NBR_WORKERS_CERTIFIED` | same | `TOTAL_WORKERS_H2A_CERTIFIED` | sum on master rows only |
| weekly_hours | `BASIC_NUMBER_OF_HOURS` | same | `ANTICIPATED_NUMBER_OF_HOURS` | hours per week offered |
| basic_wage_rate / unit | `BASIC_RATE_OF_PAY` / `BASIC_UNIT_OF_PAY` | same | `WAGE_OFFER` / `PER` | normalise to hourly; drop non-hourly with a flag |
| primary_crop_text | `PRIMARY_CROP` | `PRIMARY_CROP` | — | FY16–19 only |
| experience_months | `EMP_EXP_NUM_MONTHS` | same | `WORK_EXPERIENCE_MONTHS` | Skill I/II proxy (< 3 months) |

### H-2A Addendum A (`.../<FY>/`), FY2020–FY2025 (FY2025 = old + new form)

Grain: one row per case × crop/activity (many per case).
Columns:
- `CASE_NUMBER`;
- `JO_ORDER_NUMBER` | `JOB_ORDER_NUMBER` (varies by year);
- `CROP_ID` (not in the FY2025 new form);
- `CROP_AGRICULTURAL_ACTIVITY`, `WAGE_OFFER`, `PER`, `PIECE_RATE_UNITS_SPECIAL_PAY`;
- new form only: `WORK_STATE`, `PIECE_RATE_OFFER`.

**Never sum workers across rows.** The file has no worker column; allocation weights must sum to 1 per case.

### H-2A Addendum B Employment (`.../<FY>/`), FY2020–FY2025

Grain: one row per case × place of employment.
Key: `CASE_NUMBER` + `PLACE_OF_EMPLOYMENT_*`.
Has `TOTAL_WORKERS` per worksite. `PLACE_OF_EMPLOYMENT_COUNTY` exists only in FY2025; other years have city/ZIP only.

Addendum B Housing (FY2020–2025) is staged but not profiled yet (S1-6). All addenda are used as FY2020+ enrichment (D27).

### FSA crop acreage (`data/raw/USDA Crop Acreage Data/<year>/`), USDA FSA FOIA

Grain: one row per state × county × crop × crop type × intended use × irrigation practice.
The selected final snapshots are in `reports/discovery/fsa_snapshot_choice.csv`. Snapshots are cumulative within a year: never stack them.

Columns: `STATE_CODE`, `COUNTY_CODE`, `CROP_CODE`, `STATE`, `COUNTY`, `STATE_COUNTY_CODE`, `CROP`, `CROP_TYPE`, `INTENDED_USE`, `IRRIGATION_PRACTICE`, `PLANTED_ACRES`, `VOLUNTEER_ACRES`, `FAILED_ACRES`, `PREVENTED_ACRES`, `NOT_PLANTED_ACRES`, `PLANTED_AND_FAILED_ACRES`.

Michigan filter: `STATE_CODE` == 26.
FIPS = `STATE_CODE` + `COUNTY_CODE` (3 digits).
The 2024 and 2025 sheets have a title row above the header. Some years carry formula-only padding rows with no state code (see `fsa_mi_year_summary.csv`).

### NASS Quick Stats (`data/raw/NASS_MI/`)

Long format. Standard Quick Stats columns (`short_desc`, `unit_desc`, `domain_desc`, `year`, `value`, `cv` …) plus columns the notebook added: `value_num`, `value_flag`, `county_fips`, `county_key`, `pull`, `is_spec_crop`, `crop_variant`.
`value` flags:
- `(D)` suppressed;
- `(Z)` less than half a unit.

| File | Rows | Content |
|---|---|---|
| `nass_census_county_mi.csv` | 77,336 | Census 2017 + 2022, county, domain TOTAL |
| `nass_census_zip_mi.csv` | 78,490 | Census by ZIP |
| `nass_survey_county_mi.csv` | 5,339 | survey field crops by county |
| `nass_survey_state_mi.csv` | 4,282 | state annual survey 2018–2026 |
| `mi_county_asd_crosswalk.csv` | 83 | `county_fips`, `county_key`, `asd_code`, `asd_desc`: **the 83-county dimension** |
| `cache/*.csv` | | the per-pull files that make up the above |

## Planned tables (Sprints 1–3)

| Table | Path | Grain / key | Built by | Main columns |
|---|---|---|---|---|
| `dim_county` | `data/processed/dim_county.parquet` | `county_fips` (83) | Sprint 1 | `county_fips`, `county_name`, `county_norm`, `asd_code` |
| `h2a_cases` | `data/interim/h2a_cases.parquet` | `fiscal_year`, `case_number` (master rows, MI worksite) | Sprint 1 | canonical fields + `certified`, `crop_year`, `county_fips`, `geo_method` (county_text / zip / city / unresolved), `geo_conflict`, `weeks`, `worker_hours`, `wage_hourly`, `wage_unit_flag` |
| `h2a_county_year` | `data/interim/h2a_county_year.parquet` | `county_fips`, `crop_year` | Sprint 1 | `cases`, `workers_certified`, `worker_hours`, `h2a_year_truncated` |
| `fsa_county_year` | `data/interim/fsa_county_year.parquet` | `county_fips`, `crop_year` | Sprint 2 | `acres_<group>` per crop group, `acres_net`, `failed_acres`, `prevented_acres`, `fsa_missing_county` (1 → all acres NaN, unobserved: Crawford; Keweenaw 2019+) |
| `h2a_addendum_county_year` | `data/interim/h2a_addendum_county_year.parquet` | `county_fips`, `crop_year` (FY2020+; earlier = NaN) | Sprint 2 | `n_worksites`, `addb_workers_allocated`, `share_multi_worksite`, `adda_share_<activity group>`, `adda_coverage`, `housing_capacity`, `addenda_era` |
| `nass_county_period` | `data/interim/nass_county_period.parquet` | `county_fips`, `census_year` → mapped to crop years | Sprint 2 | `hired_workers`, `hired_labor_expense`, `contract_labor_expense`, `horticulture_sales`, … plus `<col>_flag` (`D`/`Z`) |
| `panel` | `data/processed/panel.parquet` | `county_fips` × `crop_year` (83 × 10 = 830) | Sprint 2 | spine + all of the above; zero vs NaN kept apart (`h2a_observed`) |

Missing-value rule for every planned table: no imputation.
- **0** means the year was observed and nothing happened.
- **NaN** means not observed or suppressed, with a `*_flag` column.

## Panel (Sprint 2): `data/processed/panel.parquet`

One row per `county_fips × crop_year` (83 × 10 = 830). The full column list with dtype, source
dataset, missing share and zero share is generated on every run:
`reports/panel/panel_columns.csv`. Column families:

| Prefix / column | Source | Meaning |
|---|---|---|
| `county_key`, `asd_code`, `asd_desc` | NASS county crosswalk | county name and agricultural statistics district |
| `cases`, `workers_certified` (target), `workers_requested`, `worker_hours`, `wage_hourly_wmean`, `contractor_worker_share`, `geo_*`, `h2a_any`, `h2a_year_truncated` | DOL H-2A main file | Sprint 1 county-year table |
| `addb_housing_*`, `addb_observed` | DOL Addendum B Housing | extra housing sites by site county, FY2020+ |
| `addb_extra_worksites`, `addb_cases_with_extra_worksite`, `workers_allocated`, `adda_<group>_share`, `adda_case_coverage`, `addenda_observed` | DOL Addenda A and B Employment | FY2020+ (D36, D37) |
| `fsa_<group>_acres`, `fsa_fruit_acres`, `fsa_veg_acres`, `fsa_fruit_veg_acres`, `fsa_total_acres`, `fsa_fruit_veg_share`, `fsa_missing_county` | USDA FSA | planted acres by crop group (D39) |
| `nass_<feature>`, `nass_<feature>_flag`, `nass_census_year` | USDA NASS Census | 16 county features, (D)/(Z) = NaN + flag (D38) |

NaN means unobserved; 0 means observed and none. See notebooks 05–07.
