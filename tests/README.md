# tests/

`uv run pytest -q`. Unit tests use small hand-made inputs; integration tests run on the real
outputs and are skipped until the pipeline has produced them. Together they hold the
invariants of CLAUDE.md: unique keys, FIPS format, worker conservation, panel rows = spine, no
snapshot stacking, MANIFEST hashes.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`integration/`](integration/README.md), [`unit/`](unit/README.md)

| Module | What it does | Run / outputs |
|---|---|---|
| `conftest.py` | Shared fixtures. | — |
<!-- END GENERATED -->
