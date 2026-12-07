# Sprint 7 report: delivery (run-all, folder READMEs, slides)

**Sprint 7 is closed (2026-12-06). It is the last planned sprint.** The pipeline now runs end to
end with one command and reproduces every committed output. Every folder has a README. The slide
deck is generated from the outputs and published as a private deck.

Branch `sprint-7-delivery` (from `sprint-6-archetypes`). Task branches, merged with `--no-ff`:
- `s7/run-all`
- `s7/folder-readmes`
- `s7/slides`

## Delivered

| Task | What | Output |
|---|---|---|
| Run-all target | All 19 stages run in-process in README order, with `--from`, `--only`, `--notebooks` and `--list`. A full run takes 103 s. Rerunning reproduces every committed report CSV (the diff is empty apart from line endings). | D52; `src/h2a_exposure/run_all.py` |
| Review | Notebooks 01–12 re-executed (0 errors). The report was rebuilt and its text is unchanged. Two figure titles were made computed: the fig3 county count and the fig9 headline. | `notebooks/*.ipynb`; `reports/final/report.md` |
| README appendix | 48 folder READMEs: a hand-written intro, then a generated block listing each file, its rows × columns, the module that writes it and the modules that use it. The README → Pipeline section now documents `run_all`. | D53; `src/h2a_exposure/report/folder_docs.py` |
| Slide charts | fig8 (labour intensity β), fig9 (MAE per model vs persistence), fig10 (wage bills A/B/C), drawn under the dataviz rules and inspected | `viz/figures.py`; `reports/figures/fig8–10` |
| Slides (E10-3) | 22 slides, from the title slide to the Q&A slide, on a white background. Every number is read from the outputs and each slide's notes name its sources. The figures are uploaded assets, checked by SHA-256. Every slide was rendered and inspected. | D54; `src/h2a_exposure/report/slides.py`; `reports/final/slides/` |

## The deck

[Michigan H-2A Labor: Demand, Reliance and Wage-Rule Exposure](https://claude.ai/artifact/3QC6FJU6cEJnnJN6FDDFhR) (private until shared).

Retold after review (D55) as the story of a Michigan fruit grower, 15 slides, plain words; the
wage-rule exposure moved to the report only:

| # | Slide | # | Slide |
|---|---|---|---|
| 1 | Title and team (centered) | 9 | Predictive modeling: the task (regression, classification, clustering) |
| 2 | The problem: the grower and the numbers | 10 | Experiment: time split and scoring |
| 3 | The data: 4 sources (source, years, rows, use) | 11 | Results: no model beats "same as last year" |
| 4 | Preparing the data: cleaning and the left join | 12 | Forecast for 2026 vs certified so far |
| 5 | Where the workers are, crop year 2026 (map) | 13 | Back to the grower (findings and limits) |
| 6 | Hypotheses and assumptions | 14 | Learning and task assignments |
| 7 | EDA, H1: labor is higher in fresh fruit and vegetables | 15 | QA |
| 8 | EDA, H2: 5 counties rely on H-2A beyond their crops | | |

Team member 2's name and both task lists are placeholders in `configs/slides.yaml`.

To rebuild after the outputs change:

1. Run `uv run python -m h2a_exposure.report.slides`.
2. Republish the files in `reports/final/slides/project/`.
3. If a figure changed, re-upload it first and update `assets.json`; the build stops until you do.

## Validation

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src
uv run pytest -q                                          # 136 passed
uv run python -m h2a_exposure.run_all                     # 19 stages, exit 0
uv run python -m h2a_exposure.run_all --only report.build --notebooks   # notebooks 01-12, 0 errors
uv run python -m h2a_exposure.report.folder_docs          # 48 READMEs
uv run python -m h2a_exposure.report.slides               # 22 slides
```

New tests in `tests/integration/test_slides_real.py` check that:
- the deck starts with the cover and ends with Q&A, with at least 14 slides;
- the background is white and no font is under 24 px;
- each slide has one section, no script, no `data:` URI, at most 200 elements, and only uploaded images;
- two headline numbers match the CSVs;
- every folder listed in `INTROS` has its README.

## Decisions and questions

- **New:** D52 (run-all), D53 (folder READMEs), D54 (slides).
- **Still open (unchanged):** Q1b, Q5, Q9, Q11–Q17. The results that rest on these are marked PROVISIONAL in the report and the decisions log.

## Sprints remaining

None. Sprint 7 was the last sprint in `docs/agile/sprint_plan.md`.
