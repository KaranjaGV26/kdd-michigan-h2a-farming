# report/

Generated deliverables: the report (`build.py`), the slide deck (`slides.py`) and these folder
READMEs (`folder_docs.py`). Every number is read from the pipeline outputs when they are built.

<!-- BEGIN GENERATED (uv run python -m h2a_exposure.report.folder_docs) -->
## Contents (generated)

| Module | What it does | Run / outputs |
|---|---|---|
| `__init__.py` | Report generation: every number in the report is read from pipeline outputs at build time. | — |
| `build.py` | Project report, built section by section from the pipeline outputs (E10, incremental report). | `uv run python -m h2a_exposure.report.build [--sections 1,2,3,4]` → reports/final/report.md |
| `folder_docs.py` | Folder READMEs (Sprint 7): one README.md per project folder, written by code. | `uv run python -m h2a_exposure.report.folder_docs` |
| `slides.py` | E10-3: the presentation deck, generated from the pipeline outputs (the last deliverable). | `uv run python -m h2a_exposure.report.slides [--preview]` → reports/final/slides/project/{deck.json, deck.css, slides/*.html} |
<!-- END GENERATED -->
