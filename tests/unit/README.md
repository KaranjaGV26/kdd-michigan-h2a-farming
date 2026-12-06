# tests/unit/

Fast tests of pure functions on small hand-made inputs (no project data): parsers, filters,
joins, models, rate extraction, report formatting.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Test file | What it checks | Tests |
|---|---|---|
| `test_archetypes.py` | Archetype helpers on small hand-made inputs (unit tests; no project data). | 4 |
| `test_baselines.py` | S3-1/S3-2: time-only training windows, naive baselines, NNLS non-negativity, metrics. | 4 |
| `test_cli.py` | — | 2 |
| `test_config.py` | — | 4 |
| `test_county_year.py` | S1-4: spine, structural zeros, NaN for unreported fields, conservation, truncation. | 2 |
| `test_data_io.py` | — | 3 |
| `test_features_addenda.py` | S2-5: crop words, Addendum A weights, Addendum B allocation conservation, FY2020+ window. | 7 |
| `test_features_fsa.py` | S2-1/S2-2: crop-group map (Q9 rule, duplicates), unmapped rows, NaN vs 0 acres. | 5 |
| `test_features_nass.py` | S2-3: NASS value parsing, suppression flags, period mapping, one definition per feature. | 4 |
| `test_geocode.py` | S1-3: geocoding cascade, precedence and the ZCTA border-ZIP check (synthetic lookups). | 6 |
| `test_harmonize_h2a.py` | S1-2: master-row choice, Michigan/certified selection, derived columns, window flags. | 6 |
| `test_housing.py` | S1-6: housing features are NaN before FY2020 and 0 only where the addendum exists. | 1 |
| `test_hurdle_gap.py` | S4-1 / S4-2: lag features, hurdle and delta models, year scaling and the county gap table. | 4 |
| `test_ingest_h2a.py` | S1-1: H-2A loader selection logic on a fake manifest (no real data). | 3 |
| `test_panel_spine.py` | S2-4/S2-6: spine joins keep rows, refuse duplicate keys and column clashes; invariants. | 3 |
| `test_provenance.py` | — | 2 |
| `test_rate_sources.py` | BT-04 extractor: parsers on short text snippets shaped like the source documents. | 5 |
| `test_report_table.py` | Report formatting: years without separators, counts with them, flags as text. | 1 |
| `test_scenarios.py` | S3-3/S3-4: rate-file validation, AEWR check against wage offers, scenario floors, wage bill. | 7 |
| `test_sprint0.py` | Sprint 0 unit tests: file classification, snapshot dates, field map, county keys, waterfalls, crop-group proposals, and the rule that nothing in src/ reads the source root. | 16 |
| `test_staging.py` | Staging + verify on a tiny synthetic tree (no real data, no network). | 1 |
<!-- END GENERATED -->
