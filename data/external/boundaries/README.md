# data/external/boundaries/

`cb_2023_us_county_500k.zip`: US Census Bureau cartographic boundary file, counties, 2023,
1:500k (URL in `configs/default.yaml` → `geo.boundaries_url`). Only the geometry of the 83
Michigan counties is used, for maps. `uv run python -m h2a_exposure.geo.boundaries` checks the
Michigan FIPS codes against the panel spine and writes the file's SHA-256 to
`reports/geo/boundaries_check.csv`.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| File | Description | Written by | Used by |
|---|---|---|---|
| `cb_2023_us_county_500k.zip` | 11.6 MB | — | `config` |
<!-- END GENERATED -->
