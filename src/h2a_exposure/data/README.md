# data/ (package)

Selection: register the raw files and prove they have not changed. `stage_raw` registers the
Drive mirror in place in `data/MANIFEST.csv` with SHA-256 (it is the only code that may add
files to `data/raw/`); `verify` re-hashes every file and checks the required inputs and anchors
before a run; `catalog` lists the files.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Raw-data staging (stage_raw), verification (verify) and file classification (catalog). | — |
| `catalog.py` | Classify raw files by name with explicit regexes (never by sort order). | — |
| `stage_raw.py` | S0-2: stage raw data into data/raw, write data/MANIFEST.csv, lock data/raw read-only. | `uv run python -m h2a_exposure.data.stage_raw` |
| `verify.py` | S0-2: verify data/raw against data/MANIFEST.csv and check every required input exists. | `uv run python -m h2a_exposure.data.verify` |
<!-- END GENERATED -->
