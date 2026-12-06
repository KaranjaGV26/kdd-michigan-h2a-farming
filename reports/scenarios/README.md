# reports/scenarios/

Wage-bill exposure (Sprint 3, D43, D48): the rates read from the official documents, the
cross-checks between documents, the AEWR and OEWS checks against the wage offers in the data,
the scenario floors and the county exposure table. Written by `h2a_exposure.scenarios.*`;
notebook 09.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `aewr_vs_wage_offers.csv` | 10 rows × 8 cols: `effective_date`, `end_date`, `aewr_file`, `cases`, `modal_wage_offer`, `cases_at_aewr_share`, `tested`, `match` | `scenarios.exposure`, `scenarios.inputs` | `report.build`, `report.slides` |
| `exposure.csv` | 57 rows × 19 cols: `county_fips`, `hours_skill_i`, `hours_skill_ii`, `hours_skill_unknown`, `cases`, `workers_certified`, `bill_offered`, `cases_wage_missing`, `crop_year`, `bill_A`, `bill_B`, `bill_C` … | `scenarios.exposure` | `cluster.archetypes`, `report.build`, `report.slides`, `viz.figures` |
| `exposure_hours.csv` | 57 rows × 9 cols: `county_fips`, `hours_skill_i`, `hours_skill_ii`, `hours_skill_unknown`, `cases`, `workers_certified`, `bill_offered`, `cases_wage_missing`, `crop_year` | `scenarios.exposure` | — |
| `oews_vs_wage_offers.csv` | 4 rows × 11 cols: `effective_date`, `end_date`, `skill_level`, `oews_file`, `aca_adjusted`, `cases_filed`, `modal_wage_offer`, `cases_at_rate_share`, `cases_at_aca_adjusted_share`, `tested`, `match` | `scenarios.exposure` | `report.build`, `report.slides` |
| `rate_cross_checks.csv` | 1 rows × 5 cols: `workbook`, `federal_register`, `workbook_values`, `fr_values`, `match` | `scenarios.rate_sources` | `report.build` |
| `rate_sources.csv` | 17 rows × 11 cols: `effective_date`, `end_date`, `rate_type`, `skill_level`, `wage_usd`, `aca_adjustment_usd`, `source_url`, `checked_by`, `source_file`, `citation`, `source_sha256` | `scenarios.rate_sources` | `report.build`, `report.slides`, `viz.figures` |
| `scenario_rates.csv` | 6 rows × 5 cols: `scenario`, `skill_level`, `floor_usd`, `from`, `description` | `scenarios.exposure` | `report.build`, `report.slides` |
<!-- END GENERATED -->
