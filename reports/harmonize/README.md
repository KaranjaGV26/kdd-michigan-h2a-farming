# reports/harmonize/

Pre-processing of the H-2A disclosures: row-count waterfalls (national rows → Michigan
worksite → certified → one row per case), geocoding method counts and lookup validation,
county/ZIP conflicts, the county × crop-year summary and the housing profile. Written by
`h2a_exposure.harmonize.*` and `h2a_exposure.geo.geocode`; shown in notebooks 02–04.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `geo_conflicts.csv` | 287 rows × 9 cols: `fiscal_year`, `case_number`, `worksite_county`, `worksite_city`, `zip5`, `county_fips_text`, `county_fips_zip`, `geo_border_zip`, `workers_certified` | `geo.geocode` | — |
| `geo_conflicts_for_geocoder.csv` | 259 rows; Census Geocoder batch input, no header row: id, street, city, state, ZIP | `geo.geocode` | — |
| `geo_lookup_validation.csv` | 2 rows × 6 cols: `lookup`, `cases_with_county_text`, `lookup_resolved`, `agree_with_text`, `agreement_rate`, `cases_resolved_by_this_lookup_only` | `geo.geocode` | `report.build` |
| `geo_method_counts.csv` | 16 rows × 6 cols: `fiscal_year`, `geo_method`, `cases`, `workers`, `geo_conflict`, `geo_border_zip` | `geo.geocode` | `report.build`, `report.slides` |
| `h2a_county_year_summary.csv` | 11 rows × 6 cols: `crop_year`, `active_counties`, `cases`, `workers_certified`, `worker_hours_m`, `truncated` | `harmonize.county_year` | `report.build`, `report.slides`, `viz.figures` |
| `h2a_county_year_waterfall.csv` | 3 rows × 6 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason` | `harmonize.county_year` | — |
| `h2a_housing_profile.csv` | 6 rows × 8 cols: `fiscal_year`, `sites`, `cases`, `occupancy`, `median_occupancy`, `unresolved`, `mi_cases`, `case_share_with_addb_housing` | `harmonize.housing` | — |
| `h2a_housing_waterfall.csv` | 13 rows × 7 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason`, `fiscal_year` | `harmonize.housing` | `report.build` |
| `h2a_mi_cases_geo_waterfall.csv` | 2 rows × 6 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason` | `geo.geocode` | — |
| `h2a_mi_cases_waterfall.csv` | 45 rows × 11 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason`, `fiscal_year`, `cases_without_primary_row`, `cases_with_multiple_primary_rows`, `duplicate_case_rows`, `cross_fy_repeat_cases` | `harmonize.h2a` | `report.build`, `report.slides` |
<!-- END GENERATED -->
