# Sprint 0 stop report: setup, discovery, planning

**Business question.** From what a Michigan county plants:
- forecast its H-2A labor need;
- rank counties whose H-2A use exceeds what their crops explain (the reliance gap);
- price the county wage-bill change under the 2025 AEWR, a court reversal, and the 2027 MI minimum wage.

**Sprint 0 goal.** Stage the data locally and reproducibly, and answer from the data everything later sprints need. Then plan. No modelling code.

## 0. Review outcomes (2026-12-06, applied on branch `s0/apply-review-decisions`)

| Item | Outcome |
|---|---|
| Commit trailer | The Claude co-author line was removed from the Sprint 0 commit (message reworded; it had not been pushed). Commits carry no AI co-author trailers from now on (D28). |
| Deadline | Presentation **Dec 7, 2026** (D24). Report date still open (Q1b; assumed Dec 12). |
| Commands | **`uv run`** everywhere (D25); `make` stays optional. |
| Missing FSA counties | **Unobserved**: NaN + `fsa_missing_county` (D17). |
| Panel window | **10 crop years, 2016–2025** (D14). |
| Data window | **Up to FY2025 for now** (D26). FY2026 is removed from `data.required`/`h2a.fiscal_years`, and its anchors are kept as a comment. **verify now passes everything; anchors 36/36 PASS.** BT-01 is no longer blocking. |
| Target | **Certified workers** per county × crop year (D15). |
| Raw data | **Kept in place**, no duplicate copy (D08). |
| FSA "Blank" | Undecided. The provisional `_UNSPECIFIED` default stays, and the question went to `ask_chat_01.md` Q7 (Q9). |
| Addenda | Used as additional H-2A information (FY2020+): Addendum A activity shares and offers; Addendum B worksites, worker allocation and housing (D27; backlog E2-7; tasks S1-6, S2-5). |
| Git | Branch per sprint and per task, merged with `--no-ff`; `main` only through PRs (D28; `CLAUDE.md`). |

## 1. Summary

| Task | Status | Notes |
|---|---|---|
| S0-1 Bootstrap | **done** | ds-project-scaffold (tabular + geospatial + forecasting, MIT); branch `sprint-0-discovery`; strict config `configs/default.yaml`; `CLAUDE.md`, `data/README.md`, `docs/context/` (kickoff + 4 team docs); folder tree with `.gitkeep`. `make` is not installed (Q2), so every target has a `uv run` equivalent. |
| S0-2 Stage + verify | **done, 2 inputs missing** | 108 files registered **in place** (D08), hashed and locked read-only; a second run copies 0. `verify`: 108/108 hashes PASS, 30/32 required inputs PASS. **FAIL: FY2026 Q3 main + Addendum A are not on disk** (BT-01). |
| S0-3 Catalog | **done** | `file_catalog.csv`; each required input maps to exactly one selected file (FY2025 Addendum A: two by design), except FY2026. |
| S0-4 H-2A profile | **done** | Schema presence FY2016–2025; field map extended to FY2016–18 + 14 new proposed rows; MI funnel; geo quality; crop-year offsets; Addendum A/B; FY2025 wage tiers (FY2026 pending). |
| S0-5 FSA profile | **done** | 2019 snapshots proven cumulative; MI profile per year; crop-group map proposed. Consolidated legacy CSV not checked (BT-03). |
| S0-6 NASS profile | **done** | Exact short_desc strings, 2017/2022 coverage and (D) rates for 28 candidates; state series for the 5 spec crops; FSA vs Census acres check. **Net cash farm income is not in the pull.** |
| S0-7 Notebook audit | **PROVISIONAL** | The notebook is on Drive behind GVSU SSO. The audit uses the kickoff defects + data evidence: 5 of 8 confirmed from data, plus 8 new findings; cell map provisional (BT-03 → S1-0). |
| S0-8 Feasibility + dictionary | **done** | Matrix for targets, features and scenario inputs; worker-hours units check; panel-window comparison. |
| S0-9 Planning | **done** | backlog, sprint plan (6 sprints), decisions log (23), risks (13), questions (10), browser tasks (6), ask_chat_01. |

**Key findings that change the plan:**
1. **FY2017–18 *do* have `WORKSITE_COUNTY`.** Only FY2016 needs the ZIP (82/83 resolved). This favours the 2016–2025 window: 830 county-years against 581.
2. **About 80% of MI cases list more than one worksite.** Addendum B has `TOTAL_WORKERS` for each worksite (FY2020+), so the primary-worksite target undercounts the geographic spread. Allocation is planned as a sensitivity.
3. **Crop labels on cases are weak.** Job titles name a crop in 13.9% of cases, and Addendum A covers 33–49% of cases. So NNLS revealed intensity is the right H1 tool.
4. **FSA under-reports orchards and berries** compared with the Census: blueberries 0.12–0.22×, apples 0.44–0.54×, while cucumbers and tart cherries are about 1×. Use acres as a relative signal.
5. **FY2025 wages:** 79.6% of MI cases (87.7% of workers) offer exactly the AEWR of $18.15, and 28.3% need under 3 months' experience.
6. **Deadline:** the syllabus puts final presentations in the week of **Dec 7** (tomorrow), with instruction ending Dec 12 (Q1).

## 2. Files changed (code and docs; no data)

```
CLAUDE.md  README.md  Makefile  pyproject.toml  uv.lock  .gitignore  .env.example  .pre-commit-config.yaml  LICENSE ...
configs/   default.yaml  field_map.csv (extended)  fsa_crop_group_map.csv (proposed)
src/h2a_exposure/
  config.py (+DataConfig, H2AConfig, FSAConfig, NASSConfig, DiscoveryConfig)
  data/       catalog.py  stage_raw.py  verify.py
  ingest/     excel.py (calamine→parquet cache)  raw.py
  geo/        county.py
  utils/      logs.py  hashing.py  waterfall.py
  discovery/  catalog.py  h2a_fields.py  h2a_profile.py  anchors.py  fsa_profile.py  nass_profile.py  feasibility.py
  (scaffold demos: tabular.py geospatial.py forecasting.py pipeline.py cli.py: replaced from Sprint 1)
tests/unit/   test_sprint0.py  test_staging.py  (+ scaffold tests)
docs/         notebook_audit.md  feasibility_matrix.md  data_dictionary.md
docs/agile/   backlog.md  sprint_plan.md  decisions_log.md  risks.md  questions.md  sprint_0_report.md
docs/handoffs/ browser_tasks.md  ask_chat_01.md
docs/context/ README.md  kickoff_prompt_sprint0.md  field_map_approved.csv  H2A_FSA_Data_Architecture.md  next_steps_integration_plan.md  Michigan_H2A_Labor_Analysis.md
reports/discovery/  37 CSV/MD files (489 KB)
data/         README.md  MANIFEST.csv  .gitkeep (raw/ interim/ processed/ legacy/ external/{aewr,zip_county,qcew,boundaries}/)
```

## 3. How to validate

Bash (Git Bash), from the repo root:

```bash
cd /c/dev/school/kdd-michigan-h2a-farming && export PYTHONUTF8=1
uv run pytest -q                                          # → 66 passed
uv run ruff check . && uv run ruff format --check . && uv run mypy src   # → all clean
uv run python -m h2a_exposure.config                      # → resolved paths; source "(in place: data/raw)"
uv run python -m h2a_exposure.data.stage_raw              # → "copied 0 file(s)"; 108 rows, all skipped_same
uv run python -m h2a_exposure.data.verify                 # → exit 0: 108 hash PASS, 30/30 required inputs PASS (window FY2016–2025)
uv run python -m h2a_exposure.discovery.anchors           # → {'PASS': 36}
uv run python -m h2a_exposure.discovery.feasibility       # → panel-window table (2016–2025: 830 county-years, 62 active counties)
du -sh data/raw/*                                         # → H-2A DATA 320M · NASS_MI 118M · USDA Crop Acreage Data 1.3G
```

**Open these 5 files:**
1. `reports/discovery/h2a_mi_profile.md`: MI funnel per FY (certified cases 83 → 604; workers 3,878 → 15,984), geo quality, crop-year offsets. Check that the funnel matches your intuition.
2. `reports/discovery/anchors_check.csv`: expected / observed / result for every team anchor.
3. `docs/feasibility_matrix.md`: status of every target, feature and scenario input; the panel-window table and recommendation.
4. `reports/discovery/fsa_mi_profile.md` + `configs/fsa_crop_group_map.csv`: review the proposed crop groups (Q9).
5. `docs/agile/questions.md`: the open questions Q1b, Q3, Q5, Q9.

## 4. Anchor and invariant results

| Check | Expected | Observed | Result |
|---|---|---|---|
| Main rows FY2019–FY2025 | 15,877 / 14,063 / 16,334 / 19,088 / 20,881 / 22,621 / 24,526 | same | PASS ×7 |
| Main rows FY2026 Q3 | 20,638 | — | deferred (window ends FY2025, D26) |
| Addendum A rows FY2020–24, FY2025 old / new | 30,075 / 43,291 / 49,665 / 58,860 / 61,622 / 67,783 / 2,313 | same | PASS ×7 |
| Addendum A rows FY2026 | 65,232 | — | deferred (window ends FY2025, D26) |
| FY2019 MI worksite rows / cases | 273 / 271 | 273 / 271 | PASS |
| FY2019 MI statuses (6) and certified-type rows | 216/43/8/3/2/1; 262 | same | PASS ×7 |
| FY2020–25 national / MI / MI certified rows | 117,513 / 2,880 / 2,806 | same | PASS |
| FY2020–25 MI one row per case / certified workers | 2,806 / 82,905 | same | PASS |
| MI case share with Addendum A FY2020–25 | .47 .49 .38 .34 .35 .33 | same | PASS ×6 |
| FSA 2019 MI rows (010220 / 080119): cumulative | 6,206 / 5,996 | same | PASS |
| Every raw file vs MANIFEST SHA-256 | 108 | 108 | PASS |
| Required inputs present (FY2016–2025) | 30 | 30 | PASS |
| `src/` never reads the source root (test) | 0 hits | 0 | PASS |
| FIPS `^26\d{3}$` in the county dimension; 83 unique | 83 | 83 | PASS |

## 5. Decisions and questions

All 28 decisions are in `docs/agile/decisions_log.md`.
- **Decided by you on 2026-12-06:** D08 data in place; D14 window 2016–2025; D15 target = certified workers; D17 missing FSA counties = unobserved; D19 primary worksite + Addendum B sensitivity; D24 presentation Dec 7; D25 `uv run`; D26 data to FY2025; D27 addenda as H-2A enrichment; D28 git branching, no co-author trailers.
- **Still PROVISIONAL:** D13 text-over-ZIP precedence (Q5); D16 Michigan-only scope (kickoff); D18 "Blank" use → UNSPECIFIED (Q9); the report date in D24 (Q1b).

Notable TAKEN decisions:
- **D09** `configs/default.yaml` and `python -m h2a_exposure.config`, which stand in for `config.yaml` and `utils.config` (skill naming);
- **D20** net cash farm income is not available, so the labor-expense denominator is used.

No data contradicts a fixed §3 decision.

**Questions.** Answered on 2026-12-06: Q1 (presentation Dec 7), Q2, Q4, Q6, Q7, Q8, Q10 (see section 0).
Still open (defaults in **bold**; details in `questions.md`):
- Q1b. Report deadline: **Dec 12** · other date.
- Q3. Skill I 2026: **$13.78** · $13.77.
- Q5. County text vs ZIP conflict: **text wins + `geo_conflict`** · ZIP wins · drop.
- Q9. FSA "Blank" intended use: **UNSPECIFIED group** · treat as fresh · pro-rata (imputation). Also sent to the domain chat.

## 6. Handoffs

- `docs/handoffs/browser_tasks.md`:
  - BT-01 (deferred, D26): FY2026 Q3 main + Addendum A from Drive, then `stage_raw --source`.
  - BT-02: record layouts.
  - BT-03: legacy notebook + outputs (finishes S0-7).
  - **BT-04 (Must before Sprint 3):** AEWR/OEWS CSV.
  - BT-05: county boundaries.
  - BT-06: net cash farm income (optional).
- `docs/handoffs/ask_chat_01.md`: 7 domain questions (Skill I/II assignment, binding wage, ACA direction, reversal rate, certified vs admitted, horticulture proxy, FSA "Blank" intended use).
- **Inputs that are not staged (on Drive, not on this disk):**
  - FY2026 Q3 main (77.5 MB) and Addendum A (3.6 MB);
  - all record layouts;
  - the legacy notebook and outputs.
- **Context docs I could not read:** `LLM_Prompt_Playbook_H2A_NASS.md` (headings only), `NASS_data_pull_plan.md` (on Drive), `CIS-635_Project-Guidelines.pdf`.
- Disk: **5.5 GB free (98% full)**. BT-03 outputs may be large.

## 7. Git

Branches (nothing pushed):
- `sprint-0-discovery`: the Sprint 0 commit, reworded without the co-author line, plus a `--no-ff` merge of the task branch below.
- `s0/apply-review-decisions`: this review's changes.

```bash
git status                                  # nothing under data/ except README.md, MANIFEST.csv, .gitkeep; no *.parquet/*.xlsx/.env
git log --oneline --graph -6
ssh -T git@github-school                    # check SSH auth (remote git@github-school:KaranjaGV26/kdd-michigan-h2a-farming.git)
git push -u origin sprint-0-discovery
git push -u origin s0/apply-review-decisions   # optional: keeps the task branch visible on GitHub
# then open a PR sprint-0-discovery -> main, review, merge
```

Sprint 1 starts on `sprint-1-h2a-harmonize`. Cut it from `main` once the Sprint 0 PR is merged, or from `sprint-0-discovery` until then.

## Next sprint

**Sprint 1: harmonized H-2A case table and county-year target.**
**Branch:** `sprint-1-h2a-harmonize`. **Goal:** one MI certified case table FY2016–2025, geocoded with `geo_method`/`geo_conflict`, with `crop_year`, worker-hours and hourly wage, aggregated to `county_fips × crop_year` with `h2a_year_truncated`. Anchors are reproduced from the harmonized table.

First three tasks:
- **S1-1:** `ingest/h2a.py` loader for main + Addendum A + Addendum B (branch `s1/ingest-h2a`).
- **S1-2:** `harmonize/h2a.py`, the canonical table with master-row and MI/certified waterfalls (branch `s1/harmonize-cases`).
- **S1-3:** `geo/geocode.py`, the text → ZIP → city cascade with conflict flags (branch `s1/geocode-cascade`).
