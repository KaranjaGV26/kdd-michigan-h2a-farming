# features/

County × crop-year features from the other sources: FSA planted acres by crop group (one
snapshot per year, never stacked), NASS Census values mapped to crop years with suppression
flags, H-2A addenda features (only for fiscal years whose addenda are loaded; otherwise NaN),
and the FSA snapshot-timing check.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | County x crop-year features from FSA, NASS and the H-2A addenda (Sprint 2). | — |
| `addenda.py` | S2-5: FY2020+ addendum features per county x crop year (D27, D36). | `uv run python -m h2a_exposure.features.addenda` → data/interim/features/addenda_county_year.parquet, reports/features/ addenda_*.csv (waterfalls, keyword match rate, unmatched texts) |
| `fsa.py` | S2-1 / S2-2: FSA crop-group acres per Michigan county x crop year. | `uv run python -m h2a_exposure.features.fsa` → data/interim/features/fsa_county_year.parquet (+ .meta.json), reports/features/fsa_county_year_waterfall.csv, fsa_group_totals.csv |
| `fsa_timing.py` | D47: how much does an early-August FSA snapshot understate a crop year's planted acres? | `uv run python -m h2a_exposure.features.fsa_timing` → reports/features/fsa_snapshot_timing.csv |
| `nass.py` | S2-3: NASS Census of Agriculture county features, mapped to crop years. | `uv run python -m h2a_exposure.features.nass` → data/interim/features/nass_county_period.parquet (county x Census year), data/interim/features/nass_county_year.parquet (county x crop year), reports/features/nass_feature_coverage.csv |
<!-- END GENERATED -->
