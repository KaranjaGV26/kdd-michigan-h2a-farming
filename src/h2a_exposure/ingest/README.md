# ingest/

Reading raw files: Excel is read once with calamine, every cell as text, and cached to
`data/interim/raw_cache/` (`excel.py`, `raw.py`); `h2a.py` loads the disclosure files by era.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Loaders that read data/raw only (through the manifest) and cache to data/interim. | — |
| `excel.py` | Read an Excel sheet once with dtype=str and cache it to parquet (data/interim/raw_cache). | — |
| `h2a.py` | H-2A loaders (Sprint 1, S1-1): main file, Addendum A, Addendum B Employment and Housing. | — |
| `raw.py` | Find raw inputs through data/MANIFEST.csv (never by globbing Drive paths) and load them. | — |
<!-- END GENERATED -->
