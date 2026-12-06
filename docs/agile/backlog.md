# Product backlog

Epics → user stories. Priority is MoSCoW (M = Must, S = Should, C = Could, W = Won't this term). Size S/M/L.
Personas:
- **analyst**: the team;
- **planner**: MSU Extension or a grower association;
- **grader**: CIS-635 rubric.

## E1 Ingestion and raw cache (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E1-1 | As an analyst I want H-2A main, Addendum A and Addendum B loaded from `data/raw` only, so that runs are reproducible | `ingest/h2a.py` returns per-FY frames from the parquet cache; it never touches the source root; MANIFEST hash checked first | S | done in S0 (`ingest/excel.py`, `ingest/raw.py`) → wrap | M |
| E1-2 | As an analyst I want the FSA final snapshot per year loaded with the MI filter | `ingest/fsa.py`; MI row counts = `fsa_mi_year_summary.csv` | S | — | M |
| E1-3 | As an analyst I want NASS long files loaded with flags parsed | `ingest/nass.py`; `(D)`/`(Z)` → flag columns | S | — | M |
| E1-4 | As an analyst I want FY2026 Q3 staged (deferred: window ends FY2025, D26) | BT-01 done; FY2026 added back to `data.required` and the anchors; verify all PASS | S | human | C |

## E2 H-2A harmonization (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E2-1 | ✅ Sprint 1 · As an analyst I want one canonical case table for FY2016–2026 via `field_map.csv` | Columns as in the data dictionary; master-row and MI/certified waterfalls saved; anchors PASS | M | E1-1 | M |
| E2-2 | ✅ Sprint 1 · As an analyst I want every case geocoded to a county FIPS | Cascade text → ZIP → city → unresolved; `geo_method`, `geo_conflict`; unresolved ≤ 1 case per year | M | E2-1 | M |
| E2-3 | ✅ Sprint 1 · As an analyst I want worker-hours and hourly wages per case | `weeks`, `worker_hours`, `wage_hourly`; non-hourly flagged; unit tests | S | E2-1 | M |
| E2-4 | As an analyst I want season and contractor features (start month, length, contractor share FY2020+) | Columns + tests | S | E2-1 | S |
| E2-5 | ✅ Sprint 2 · As an analyst I want an FY2020+ Addendum B worksite allocation | Weights sum to 1 per case (worker conservation test) | M | E2-1 | S |
| E2-6 | As an analyst I want FY2026 Skill I/II tier inference from wage offers | Shares by county; thresholds from config | M | E1-4 | C |
| E2-7 | ✅ Sprint 2 · As an analyst I want the addenda used as extra H-2A information (D27): Addendum A activity/crop shares and wage/piece-rate offers; Addendum B worksite count, workers per worksite, county spread; Addendum B Housing capacity | County × crop-year features FY2020+; FY2016–19 NaN + era flag; Addendum A weights sum to 1 per case; Addendum B workers reconcile to the case total or the gap is reported | M | E2-1 | M |

## E3 FSA features (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E3-1 | ✅ Sprint 2 · As an analyst I want reviewed crop groups | `configs/fsa_crop_group_map.csv` status approved (Q9) | S | Q9 | M |
| E3-2 | ✅ Sprint 2 · As an analyst I want a county × crop-year acres table by group | Unique key; 83 counties on the spine with `fsa_missing_county` | M | E3-1 | M |
| E3-3 | As an analyst I want failed/prevented acres, diversity and YoY change | Columns + tests | S | E3-2 | C |

## E4 NASS features (S)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E4-1 | ✅ Sprint 2 · As an analyst I want Census labor and sales features mapped to crop years (2017 → ≤ 2021, 2022 → ≥ 2022) | Low-suppression list from `nass_feature_candidates.csv`; flags | S | E1-3 | S |
| E4-2 | As a planner I want state yield/price context for the five spec crops | Table + figure; units documented | S | E1-3 | C |

## E5 Integration and validation (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E5-1 | ✅ Sprint 2 · As a grader I want two datasets genuinely joined on a spine | `panel` has 83 × years rows; full outer diagnostic join with indicator saved | M | E2, E3 | M |
| E5-2 | ✅ Sprint 2 · As an analyst I want invariant tests | Unique keys, FIPS format, worker conservation, panel = spine rows, no snapshot stacking, manifest hashes | M | E5-1 | M |

## E6 EDA and figures (S)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E6-1 | As a planner I want trends, a county map and acres-vs-workers plots | 4–6 report-ready figures in `reports/figures/` | M | E5-1 | S |

## E7 Supervised modelling (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E7-1 | ✅ Sprint 3 · As an analyst I want persistence and NNLS baselines | Rolling-origin backtest; MAE/RMSE; β per crop group (workers per 1,000 acres) | M | E5-1 | M |
| E7-2 | As a planner I want a hurdle model (any use + how many) | Logistic → GBM; ROC/PR-AUC, F1; regressor beats persistence; time splits only | L | E7-1 | M |
| E7-3 | As a planner I want the reliance gap ranking (H2) | Leave-one-year-out residuals; ranked table | M | E7-1 | M |
| E7-4 | As an analyst I want feature importance (and, once FY2026 is in, the H3 check) | Permutation importance; H3 table only after E1-4 | S | E7-2 (E1-4 for H3) | S |

## E8 Unsupervised (S)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E8-1 | As a planner I want county archetypes | k-means/hierarchical; silhouette; profile table + map | M | E5-1, E7-3 | S |
| E8-2 | Seasonality-curve clustering | — | M | E2-4 | C |

## E9 External data and exposure scenarios (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E9-1 | ⏳ code done, waiting for BT-04 · As an analyst I want MI AEWR 2016–2026 and the OEWS tiers in `data/external/aewr/` | BT-04 done; hand-checked CSV; Q3 resolved | S | human | M |
| E9-2 | ⏳ code + hours done, rates waiting for BT-04 · As a planner I want the county wage bill under scenarios A/B/C | worker-hours × wage; relative to labor expense; ranked table + map | M | E2-3, E9-1 | M |

## E10 Delivery (M)
| ID | Story | AC | Size | Deps | Pri |
|---|---|---|---|---|---|
| E10-1 | As a grader I want run-all from a fresh clone | `make stage-data && make all` documented; README appendix link | S | all | M |
| E10-2 | As a grader I want a KDD-structured report | Limitations section; figures; tables, every number traced to a notebook output | M | E6–E9 | M |
| E10-3 | As the team I want the presentation slides **last**, built only from reviewed notebook outputs | Slides start only after the lifecycle notebooks (ingestion → preprocessing → joins → models) run top to bottom on the attached data and the human has reviewed them; every number on a slide cites the notebook and cell it comes from; no number from web sources or hand-typed; **white background on every slide** (content and accent colors may vary, the background stays white) | M | E10-2, E10-4 | M |
| E10-4 | As a grader I want runnable lifecycle notebooks with outputs | `notebooks/NN_*.ipynb` (ingestion, preprocessing, geocoding, county-year + joins; then FSA/NASS features, panel join, models) execute cleanly via `uv run python notebooks/build_notebooks.py`; outputs kept in git; assertions on anchors and invariants | M | each sprint | M |

## Stretch (W this term unless time remains)
E11 pooled multi-state training · E12 case-level FY2026 tier classifier · E13 QCEW denominator.
