# src/h2a_exposure/

The project package. Each stage is pure functions plus a thin `run(config)` / `main(argv)`, so
every step runs alone (`uv run python -m h2a_exposure.<pkg>.<module>`) or in order
(`uv run python -m h2a_exposure.run_all`). Logging, not print; every parameter from
`configs/default.yaml` through `config.py`; every filter, dedupe and join writes a row-count
waterfall (`utils/waterfall.py`).

Pipeline order (KDD): `data` (selection, verify) → `ingest` → `harmonize` and `geo`
(pre-processing) → `features` and `panel` (transformation, the join) → `models` and `cluster`
(data mining) → `scenarios` (wage-bill exposure) → `viz` and `report` (interpretation).

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

Subfolders: [`cluster/`](cluster/README.md), [`data/`](data/README.md), [`discovery/`](discovery/README.md), [`features/`](features/README.md), [`geo/`](geo/README.md), [`harmonize/`](harmonize/README.md), [`ingest/`](ingest/README.md), [`models/`](models/README.md), [`panel/`](panel/README.md), [`report/`](report/README.md), [`scenarios/`](scenarios/README.md), [`utils/`](utils/README.md), [`viz/`](viz/README.md)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | County-level forecast of Michigan H-2A labor demand from crop acreage, reliance gap, archetypes and AEWR wage-bill exposure (CIS-635 KDD project) | — |
| `cli.py` | Command line entry point: `kdd-michigan-h2a-farming --help`. | `uv run python -m h2a_exposure.cli` |
| `config.py` | Run configuration: one strict, validated YAML file per run. | `uv run python -m h2a_exposure.config` |
| `data_io.py` | Reading and writing tables. Format is chosen by file suffix. | — |
| `provenance.py` | Provenance: a JSON sidecar next to every output saying how it was made. | — |
| `run_all.py` | Run the whole pipeline in order, from the raw files to the report (E10, Sprint 7). | `uv run python -m h2a_exposure.run_all                      # all stages` |
| `settings.py` | Environment settings: secrets and machine-specific values, read from the environment or .env. | — |
<!-- END GENERATED -->
