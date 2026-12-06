# CLAUDE.md

Guidance for Claude Code in this repository. The full brief is
[`docs/context/kickoff_prompt_sprint0.md`](docs/context/kickoff_prompt_sprint0.md); the team's
design docs are in `docs/context/`.

## Business question (agreed; do not reopen)

Given what a Michigan county plants:
- how much H-2A guest-worker labor will it need next season?
- which counties use more H-2A labor than their crops explain (the **reliance gap**)?
- how much would their H-2A wage bill change under (A) the old FLS-based AEWR ($18.15), (B) the 2026 OEWS Skill I/II rule, or (C) Michigan's $15.00 minimum wage from Jan 2027?

Deliverables:
- a county forecast;
- the reliance-gap ranking;
- county archetypes;
- an exposure ranking and map.

Hypotheses: H1 fruit/veg acres drive demand; H2 a residual reliance gap exists; H3 (descriptive only) FY2026 is above forecast.
CIS-635 rubric: at least two datasets genuinely joined; KDD process; runnable code linked from the report.

## Decisions (fixed; flag conflicts, never change silently)

- **Time key:** `crop_year` = calendar year of the employment start date (FY2019 `REQUESTED_START_DATE_OF_NEED`; FY2020+ `REQUESTED_BEGIN_DATE` → `EMPLOYMENT_BEGIN_DATE`). Never the DOL fiscal year. Crop year y is complete only if FY y and FY y+1 are loaded (`h2a_year_truncated`).
- **Geography key:** 5-character string `county_fips` `^26\d{3}$`. County names never join.
- **Michigan:** filter on the worksite state only.
- **Certified:** status contains `CERTIFICATION` after upper-casing.
- **Master row:** one row per `CASE_NUMBER` (FY2016–19 `PRIMARY`/`PRMARY` row; FY2020+ the first row).
- **Addendum A:** never sum workers across Addendum A rows; crop weights sum to 1 per case.
- **No imputation:** a structural 0 ≠ unobserved NaN, with flags.
- **FY2026:** partial (Q3) and the only year under the new rule.
- Targets/scope **PROVISIONAL**: see `docs/agile/decisions_log.md` and `docs/agile/questions.md`.

## Rules

- Inspect before coding; never invent a column or category value (see `configs/field_map.csv` and `reports/discovery/`).
- Inputs come only from `data/raw/` (and `data/external/`) via `configs/default.yaml`. `data/raw/` is read-only. Never write into it; only `data/stage_raw.py` may add files there, via `--source`. Only `stage_raw`/`config` know `source_data_root`.
- Excel is read once (calamine, all cells as strings) and cached to `data/interim/raw_cache/` (`ingest/excel.py`, `ingest/raw.py`).
- Every filter, dedupe and join writes a row-count waterfall CSV (`utils/waterfall.py`).
- Each stage = pure functions + a thin `run(config)`/`main()`. Logging, not print, in `src/`. All params in `configs/*.yaml` (strict schema in `config.py`).
- Invariants as asserts + pytest:
  - unique keys;
  - FIPS format;
  - worker conservation;
  - panel rows = spine;
  - no snapshot stacking;
  - MANIFEST hashes.
- Time-based splits only; always report a persistence (naive) baseline.
- Never commit data, `*.parquet`, `*.xlsx`, `.env` or keys. **Never `git push`**: commit locally on the sprint branch and print the push commands.
- Web downloads → task cards in `docs/handoffs/browser_tasks.md`; domain questions → `docs/handoffs/ask_chat_<NN>.md`.
- Keep README → "Known issues and open work" current.

## Commands

`make` may be missing on this Windows machine; every target is `uv run python -m <module>`.
Always run Python through uv and set `PYTHONUTF8=1` (the cp1252 console breaks otherwise).

```
make stage-data   | uv run python -m h2a_exposure.data.stage_raw [--source DIR]
make verify-data  | uv run python -m h2a_exposure.data.verify
make discovery    | catalog, h2a_profile, anchors, fsa_profile, nass_profile, feasibility (h2a_exposure.discovery.*)
make check / test | uv run ruff check . ; uv run ruff format --check . ; uv run mypy src ; uv run pytest
```

Add dependencies with `uv add`.

## Layout

- `src/h2a_exposure/`:
  - `data/` (catalog, stage_raw, verify);
  - `ingest/` (excel, raw);
  - `geo/` (county);
  - `discovery/` (Sprint 0 profiles);
  - `utils/` (logs, hashing, waterfall);
  - planned: `harmonize/ features/ panel/ models/ cluster/ scenarios/ viz/`.
- `data/raw/` holds the Drive mirror **in place**: `H-2A DATA/<FY>/`, `USDA Crop Acreage Data/<yr>/`, `NASS_MI/`. Every file is in `data/MANIFEST.csv` with SHA-256.
- `data/interim/`, `data/processed/`, `data/legacy/` (reference only) and `data/external/{aewr,zip_county,qcew,boundaries}/` hold the rest.

## Agile workflow

Sprints are units of work (3–6 small tasks), each ending tested and committed with a stop report `docs/agile/sprint_<n>_report.md`.
Plan: `docs/agile/sprint_plan.md`. Backlog: `backlog.md`. Decisions: `decisions_log.md`. Risks: `risks.md`. Questions: `questions.md`.
Record a human decision as a question with a recommended default, continue with it marked PROVISIONAL, and batch it in the stop report.
