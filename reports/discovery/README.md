# reports/discovery/

Sprint 0 profiles of the raw files, written by `h2a_exposure.discovery.*` and
`h2a_exposure.data.*`: file catalog, H-2A column profiles per fiscal year, FSA and NASS
profiles, snapshot choice, anchors and the verify report. They document what the raw data
contain before any modelling, and the anchor counts the tests check against.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `anchors_check.csv` | 36 rows × 5 cols: `check`, `expected`, `observed`, `result`, `note` | `discovery.anchors` | — |
| `file_catalog.csv` | 108 rows × 11 cols: `kind`, `year`, `quarter`, `form`, `size_mb`, `path`, `status`, `selected`, `selected_reason`, `flag`, `required` | `discovery.catalog` | — |
| `file_catalog_required_mapping.csv` | 26 rows × 6 cols: `kind`, `year`, `expected_files`, `selected_files`, `pass`, `files` | `discovery.catalog` | — |
| `fsa_mi_crop_values.csv` | 2,305 rows × 8 cols: `CROP`, `CROP_TYPE`, `INTENDED_USE`, `IRRIGATION_PRACTICE`, `years`, `rows`, `planted_acres_total`, `planted_acres_per_year` | `discovery.fsa_profile` | — |
| `fsa_mi_grazing_double_use.csv` | 11 rows × 8 cols: `crop_year`, `grazing_rows`, `grazing_acres`, `dual_use_cells`, `dual_use_grazing_acres`, `acres_gross`, `acres_net`, `double_count_share` | `discovery.fsa_profile` | — |
| `fsa_mi_profile.md` | FSA crop acreage profile, Michigan (S0-5) | `discovery.fsa_profile` | — |
| `fsa_mi_year_summary.csv` | 11 rows × 16 cols: `crop_year`, `file`, `mi_rows`, `distinct_fips`, `fips_format_ok`, `fips_not_in_crosswalk`, `crosswalk_counties_missing`, `state_name_spellings`, `county_name_spellings`, `duplicate_cell_keys`, `planted_acres`, `failed_acres` … | `discovery.fsa_profile` | — |
| `fsa_snapshot_choice.csv` | 59 rows × 6 cols: `crop_year`, `source_path`, `snapshot_date`, `flag`, `selected`, `selected_reason` | `data.stage_raw` | `discovery.fsa_profile`, `features.fsa_timing` |
| `fsa_snapshot_cumulative_2019.csv` | 7 rows × 10 cols: `file`, `snapshot_date`, `mi_rows`, `mi_planted_acres`, `mi_failed_acres`, `mi_prevented_acres`, `national_rows`, `selected_final`, `rows_non_decreasing`, `planted_non_decreasing` | `discovery.fsa_profile` | — |
| `geo_method_counts.csv` | 10 rows × 4 cols: `fiscal_year`, `county_text`, `unresolved`, `zip` | `geo.geocode` | `report.build`, `report.slides` |
| `h2a_addendum_a_coverage.csv` | 13 rows × 13 cols: `fiscal_year`, `form`, `rows`, `columns`, `used_columns`, `mi_certified_cases`, `mi_cases_with_addendum_a`, `mi_case_share`, `mi_addendum_a_rows`, `mi_expected_rows_from_main`, `mi_cases_expecting_rows`, `mi_workers_on_cases_with_addendum_a` … | `discovery.h2a_profile` | — |
| `h2a_addendum_a_mi_crops.csv` | 240 rows × 3 cols: `fiscal_year`, `crop_activity_upper`, `rows` | `discovery.h2a_profile` | — |
| `h2a_addendum_b_profile.csv` | 6 rows × 10 cols: `fiscal_year`, `rows`, `columns`, `state_column`, `county_column`, `rows_in_mi`, `rows_for_mi_certified_cases`, `rows_for_mi_cases_outside_mi`, `mi_cases_with_more_than_one_worksite`, `rows_in_mi_for_non_mi_primary_cases` | `discovery.h2a_profile` | — |
| `h2a_canonical_coverage.csv` | 440 rows × 5 cols: `canonical_field`, `fiscal_year`, `raw_columns_used`, `null_rate_all`, `null_rate_mi_certified` | `discovery.h2a_profile` | — |
| `h2a_crop_year_vs_fy.csv` | 10 rows × 9 cols: `fiscal_year`, `mi_cases`, `crop_year_eq_fy`, `crop_year_eq_fy_minus_1`, `crop_year_eq_fy_plus_1`, `other_offset`, `no_start_date`, `workers_fy_minus_1`, `start_month_mode` | `discovery.h2a_profile` | — |
| `h2a_file_meta.csv` | 23 rows × 12 cols: `file_label`, `kind`, `fiscal_year`, `form`, `file`, `sheet`, `all_sheets`, `header_row`, `rows`, `columns`, `empty_rows_dropped`, `engine` | `discovery.h2a_profile` | — |
| `h2a_mi_county_zip_conflicts.csv` | 245 rows × 8 cols: `fiscal_year`, `case_number`, `worksite_county`, `worksite_city`, `worksite_postal_code`, `county_fips_text`, `county_fips_zip`, `workers_certified_num` | `discovery.h2a_profile` | — |
| `h2a_mi_funnel.csv` | 10 rows × 19 cols: `fiscal_year`, `rows`, `distinct_cases`, `duplicate_case_rows`, `mi_worksite_rows`, `mi_employer_non_mi_worksite_rows`, `non_mi_employer_mi_worksite_rows`, `mi_worksite_cases`, `mi_certified_rows`, `mi_certified_master_rows`, `mi_certified_cases`, `mi_certified_workers` … | `discovery.h2a_profile` | — |
| `h2a_mi_geo_quality.csv` | 10 rows × 13 cols: `fiscal_year`, `mi_cases`, `county_text_present`, `county_text_matched`, `zip_valid_5digit`, `zip_matched_mi_county`, `both_resolved`, `text_zip_agree`, `agreement_rate`, `resolved_by_text_or_zip`, `unresolved_cases`, `unresolved_workers` … | `discovery.h2a_profile` | — |
| `h2a_mi_job_titles.csv` | 322 rows × 5 cols: `title`, `cases`, `workers`, `case_share`, `mentions_crop` | `discovery.feasibility` | — |
| `h2a_mi_profile.md` | H-2A schema and Michigan profile (S0-4) | `discovery.h2a_profile` | — |
| `h2a_mi_status_counts.csv` | 46 rows × 4 cols: `fiscal_year`, `status_upper`, `rows`, `counted_as_certified` | `discovery.h2a_profile` | — |
| `h2a_mi_unmatched_county_text.csv` | 10 rows × 5 cols: `worksite_county`, `rows`, `years`, `workers`, `zip_fips_suggestion` | `discovery.h2a_profile` | — |
| `h2a_raw_columns.csv` | 1,233 rows × 4 cols: `file_label`, `position`, `raw_name`, `clean_name` | `discovery.h2a_profile` | — |
| `h2a_schema_presence.csv` | 221 rows × 25 cols: `clean_name`, `n_files`, `main_FY2016`, `main_FY2017`, `main_FY2018`, `main_FY2019`, `main_FY2020`, `main_FY2021`, `main_FY2022`, `main_FY2023`, `main_FY2024`, `main_FY2025` … | `discovery.h2a_profile` | — |
| `h2a_wage_tiers.csv` | 6 rows × 6 cols: `fiscal_year`, `tier`, `cases`, `workers`, `case_share`, `worker_share` | `discovery.h2a_profile` | — |
| `nass_feature_candidates.csv` | 54 rows × 16 cols: `feature`, `short_desc`, `unit_desc`, `year`, `rows`, `counties_with_row`, `counties_with_value`, `coverage_of_83`, `suppressed_D`, `less_than_half_Z`, `suppression_rate`, `duplicate_county_rows` … | `discovery.nass_profile` | — |
| `nass_file_inventory.csv` | 17 rows × 9 cols: `file`, `rows`, `columns`, `years`, `agg_levels`, `domains`, `distinct_short_desc`, `extra_columns`, `column_list` | `discovery.nass_profile` | — |
| `nass_fsa_acres_compare.csv` | 12 rows × 7 cols: `crop`, `year`, `census_short_desc`, `census_acres_unsuppressed_counties`, `census_counties_suppressed`, `fsa_planted_acres`, `fsa_over_census` | `discovery.nass_profile` | — |
| `nass_profile.md` | NASS profile (S0-6) | `discovery.nass_profile` | — |
| `nass_state_series.csv` | 71 rows × 9 cols: `commodity_desc`, `short_desc`, `unit_desc`, `statisticcat_desc`, `first_year`, `last_year`, `n_rows`, `n_years`, `revisions` | `discovery.nass_profile` | — |
| `panel_county_years.csv` | 445 rows × 4 cols: `county_fips`, `crop_year`, `cases`, `workers` | `discovery.feasibility` | — |
| `panel_window.csv` | 5 rows × 11 cols: `window`, `crop_years`, `county_years_spine`, `county_years_with_h2a`, `share_county_years_positive`, `counties_ever_active`, `counties_active_every_year`, `active_counties_per_year_min`, `active_counties_per_year_max`, `counties_mean_ge_100_workers`, `workers_total` | `discovery.feasibility` | — |
| `staging_summary.md` | Staging summary (S0-2) | `data.stage_raw` | — |
| `verify_data.csv` | 142 rows × 4 cols: `check`, `item`, `result`, `detail` | `data.verify` | — |
| `waterfall_h2a_mi_funnel.csv` | 40 rows × 6 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason` | `discovery.h2a_profile` | — |
| `worker_hours_check.csv` | 10 rows × 14 cols: `fiscal_year`, `cases`, `weekly_hours_missing`, `weekly_hours_p05`, `weekly_hours_median`, `weekly_hours_p95`, `weekly_hours_gt_80`, `season_weeks_median`, `season_weeks_p95`, `season_weeks_gt_52`, `season_weeks_le_0`, `hours_per_worker_median` … | `discovery.feasibility` | — |
<!-- END GENERATED -->
