# Sprint 1 report: harmonized H-2A case table and county-year target

**Sprint 1 done (2026-12-06), reworked after review: lifecycle notebooks added, the deck and web-sourced numbers removed. 5 sprints remain: Sprints 2–6.**
Branch `sprint-1-h2a-harmonize` (from `sprint-0-discovery`); task branches merged with `--no-ff`.

## Delivered

| Task | Branch | What | Output |
|---|---|---|---|
| S1-0 | — | Skipped: BT-03 (legacy notebook) is not staged, so the audit stays PROVISIONAL | — |
| S1-1 | `s1/ingest-h2a` | `ingest/h2a.py`: main, Addendum A, B Employment, B Housing from MANIFEST within `h2a.fiscal_years`; FY2025 Addendum A old + new form stacked with `SOURCE_FORM` | loaders + 3 tests |
| S1-2 | `s1/harmonize-cases` | `harmonize/h2a.py`: MI worksite → certified → one master row per case; dates, crop year, season weeks, offered worker-hours, hourly wage, contractor flag (NaN before FY2020), `h2a_year_truncated`. Field-map helpers moved to `harmonize/fields.py` | `data/interim/h2a/h2a_mi_cases.parquet`, `reports/harmonize/h2a_mi_cases_waterfall.csv` |
| S1-3 | `s1/geocode-cascade` | `geo/geocode.py`: county text → ZIP → unique city; precedence in config (`geo.precedence`); Census ZCTA→county border check when BT-07 is staged | `h2a_mi_cases_geo.parquet`, `geo_method_counts.csv`, `geo_conflicts.csv` |
| S1-4 | `s1/county-year` | `harmonize/county_year.py`: 83 counties × 2016–2025 with cases, certified workers (target), worker-hours, weighted wage, contractor share, conflict and multi-worksite counts | `h2a_county_year.parquet` (830 rows), `h2a_county_year_summary.csv` |
| S1-5 | `s1/housing-invariants` | Integration tests on the real tables: unique cases, FIPS format, FY2020–25 anchors, spine, worker conservation, truncation | `tests/integration/test_harmonized_anchors.py` |
| S1-6 | `s1/housing-invariants` | `harmonize/housing.py`: Addendum B Housing sites, units, occupancy by housing-site county; NaN before FY2020 | `h2a_housing_county_year.parquet`, `h2a_housing_profile.csv` |

## Results

- 3,515 Michigan certified cases, **110,670 certified workers**, FY2016–2025. Every FY matches the Sprint 0 funnel.
- Geocoding: 3,515 / 3,515 cases resolved (FY2016 has no county text: 82 cases by ZIP, 1 by city). There are 245 text-vs-ZIP conflicts; county text wins (PROVISIONAL, Q5) until the Census file (BT-07) separates border ZIPs.
- Certified workers by crop year: 3,932 · 6,402 · 8,696 · 8,820 · 9,960 · 11,577 · 15,266 · 15,236 · 15,076 · 15,705 (2025 truncated). Active counties: 34 → 57.
- Addendum B Housing: 47–52% of MI cases list extra housing sites; 453–1,055 sites a year; median occupancy 16–18.

## Rework after review (D34, D35)

- **Notebooks:** `notebooks/01`–`04` cover ingestion, preprocessing, geocoding, and the county-year target with the housing join. All four run top to bottom on the attached data, keep their outputs and assert the anchors.
- **Removed:**
  - the Dec 7 deck (artifact deleted);
  - `discovery/presentation_eda.py`, which used web-sourced wage shares and rates;
  - the scaffold's synthetic demo stages and their tests.
- **External lookup validated:** the `zipcodes` ZIP/city → county lookup is checked against the data's own county text every run (`geo_lookup_validation.csv`).
- **Backlog E10-3:** slides come last, only from reviewed notebook outputs, on a white background.

## Changes to earlier numbers

- **Crop year 2016:** 3,932 workers (was 3,902). The one case Sprint 0 left unresolved (30 workers) now resolves by city. 
- **Total certified workers:** 110,670 (notebook 02).

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src   # clean
uv run pytest -q                                                         # 75 passed (demo-stage tests removed)
uv run python notebooks/build_notebooks.py                               # 4 notebooks, 0 errors
```

## Decisions and questions

- D31 geocoding cascade (precedence PROVISIONAL, Q5), D32 housing features, D33 primary-row spelling.
- Still open: Q1b (report date), Q5 (text vs ZIP), Q9 (FSA "Blank"). Browser tasks waiting: **BT-07** (Census ZCTA→county file) and BT-08 (Census Geocoder for the leftover conflicts).

## Next: Sprint 2 (`sprint-2-panel`)

FSA crop-group acres and NASS Census features joined to the 830-row spine, Addendum A crop shares and the Addendum B worksite allocation (E2-5, E2-7), and the panel invariants.

## Push commands (not run)

```bash
git push -u origin sprint-0-discovery
git push -u origin sprint-1-h2a-harmonize
# optional task branches: s1/ingest-h2a s1/harmonize-cases s1/geocode-cascade s1/county-year s1/housing-invariants s1/report
```

PRs to open on GitHub: `sprint-0-discovery` → `main` first, then `sprint-1-h2a-harmonize` → `main`.
