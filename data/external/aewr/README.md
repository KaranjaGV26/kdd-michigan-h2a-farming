# data/external/aewr/

`aewr_mi.csv` is **written by code** (`uv run python -m h2a_exposure.scenarios.rate_sources`)
from the official documents saved in `sources/` (Federal Register AEWR notices, the October
2025 interim final rule, DOL FLAG workbooks, MCL 408.934 and the LEO minimum-wage page). Each
row carries its source file, citation and SHA-256. Do not edit it by hand.

Columns: `effective_date`, `end_date`, `rate_type` (AEWR / OEWS / MI_MIN_WAGE), `skill_level`,
`wage_usd`, `aca_adjustment_usd`, `source_url`, `checked_by`, `source_file`, `citation`,
`source_sha256`. `checked_by = auto:rate_sources` until a person ticks the rows (Q13).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `aewr_mi.csv` | 17 rows × 11 cols: `effective_date`, `end_date`, `rate_type`, `skill_level`, `wage_usd`, `aca_adjustment_usd`, `source_url`, `checked_by`, `source_file`, `citation`, `source_sha256` | — | `config`, `scenarios.rate_sources` |
<!-- END GENERATED -->
