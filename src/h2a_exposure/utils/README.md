# utils/

Shared helpers: logging set-up, SHA-256 hashing, and the row-count waterfall every filter,
dedupe and join writes.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Small shared helpers: logging, hashing, row-count waterfalls. | — |
| `hashing.py` | File hashing. | — |
| `logs.py` | Logging setup shared by every CLI entry point (use logging, never print, in src/). | — |
| `waterfall.py` | Row-count waterfalls: every filter, dedupe or join records rows in, removed (why), rows out. | — |
<!-- END GENERATED -->
