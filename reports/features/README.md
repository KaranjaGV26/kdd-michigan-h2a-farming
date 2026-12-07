# reports/features/

Diagnostics of the feature tables: waterfalls of every filter and join, FSA crop-group totals,
the FSA snapshot-timing check (D47), NASS coverage and suppression, addenda allocation and
crop-text matching. Written by `h2a_exposure.features.*`; shown in notebooks 05–06.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `addenda_a_group_shares.csv` | 6 rows × 6 cols: `fiscal_year`, `FIELD`, `FRUIT`, `NURSERY_HORT`, `UNMATCHED`, `VEG` | `features.addenda` | — |
| `addenda_a_unmatched_top50.csv` | 50 rows × 2 cols: `activity_text`, `rows` | `features.addenda` | — |
| `addenda_b_allocation_summary.csv` | 6 rows × 4 cols: `fiscal_year`, `MI county`, `MI, county unresolved`, `outside Michigan` | `features.addenda` | — |
| `addenda_b_lookup_validation.csv` | 2 rows × 6 cols: `lookup`, `cases_with_county_text`, `lookup_resolved`, `agree_with_text`, `agreement_rate`, `cases_resolved_by_this_lookup_only` | `features.addenda` | — |
| `addenda_waterfall.csv` | 14 rows × 7 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason`, `fiscal_year` | `features.addenda` | `report.build` |
| `fsa_county_year_waterfall.csv` | 22 rows × 7 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason`, `crop_year` | `features.fsa` | `report.build`, `report.slides` |
| `fsa_group_totals.csv` | 11 rows × 10 cols: `crop_year`, `FIELD_CROP`, `FORAGE_PASTURE`, `FRESH_FRUIT`, `FRESH_VEG`, `NURSERY_HORT`, `OTHER`, `PROCESSED_FRUIT`, `PROCESSED_VEG`, `VEG_UNSPECIFIED` | `features.fsa` | `report.build` |
| `fsa_snapshot_timing.csv` | 90 rows × 7 cols: `crop_year`, `crop_group`, `august_snapshot`, `final_snapshot`, `august_acres`, `final_acres`, `august_over_final` | `features.fsa_timing` | `report.build`, `report.slides` |
| `nass_feature_coverage.csv` | 32 rows × 7 cols: `feature`, `census_year`, `short_desc`, `counties_with_row`, `counties_with_value`, `suppressed_D`, `less_than_half_Z` | `features.nass` | `report.build` |
<!-- END GENERATED -->
