# tests/integration/

Tests on the real pipeline outputs: anchor counts, panel invariants, rate extraction from the
saved documents, archetypes and the report build. Each file skips itself if its inputs have
not been built yet.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Test file | What it checks | Tests |
|---|---|---|
| `test_archetypes_real.py` | Archetypes, boundaries and figures on the real outputs (skipped until they exist). | 3 |
| `test_harmonized_anchors.py` | S1-5: invariants and Sprint 0 anchors on the real harmonized tables. | 6 |
| `test_panel.py` | S2-6: invariants on the real panel (skipped until `panel.spine` has run). | 5 |
| `test_rate_sources_real.py` | BT-04 on the real saved documents (skipped until they are in data/external/aewr/sources). | 4 |
| `test_report_build.py` | The report builds from the real pipeline outputs (skipped until they exist). | 1 |
| `test_slides_real.py` | The generated deck (E10-3) and the folder READMEs (Sprint 7), on the real outputs. | 5 |
<!-- END GENERATED -->
