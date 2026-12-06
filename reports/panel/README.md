# reports/panel/

The join of the three datasets: the panel waterfall (every left join keeps the spine), join
diagnostics per source (rows matched on the key, rows dropped) and the column inventory with
source and missing share. Written by `uv run python -m h2a_exposure.panel.spine`; notebook 07.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `join_diagnostics.csv` | 5 rows × 5 cols: `table`, `rows`, `both`, `spine_only`, `table_only_dropped` | `panel.spine` | `report.build`, `report.slides` |
| `panel_columns.csv` | 82 rows × 5 cols: `column`, `dtype`, `source`, `missing_share`, `zero_share` | `panel.spine` | `report.build` |
| `panel_waterfall.csv` | 6 rows × 6 cols: `waterfall`, `step`, `rows_in`, `removed`, `rows_out`, `reason` | `panel.spine` | `report.build`, `report.slides` |
<!-- END GENERATED -->
