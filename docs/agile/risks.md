# Risks

Likelihood / impact: H, M, L.

| # | Risk | L | I | Evidence | Mitigation |
|---|---|---|---|---|---|
| R1 | **Deadline**: the presentation is Dec 7, 2026 (tomorrow), so Sprints 1–3 cannot finish before it | H | H | D24 | Present the Sprint 0 evidence and the plan. The minimum viable analysis (panel + persistence/NNLS + one scenario table) goes into the report (assumed Dec 12, Q1b); everything else is "Could" |
| R2 | Small n: 62 active counties, 830 county-years, about 29 counties active every year | H | M | `panel_window.csv` | Simple models first (persistence, NNLS, logistic); rolling-origin CV; report intervals; no deep models |
| R3 | Addendum A covers only 33–49% of MI cases, so per-crop counts are biased | H | M | `h2a_addendum_a_coverage.csv` | Per-crop answer comes from NNLS revealed intensity; Addendum A only as a validation check, with coverage shown |
| R4 | NASS suppression: specialty-crop and nursery variables are 20–80% `(D)` | H | M | `nass_feature_candidates.csv` | Use low-suppression totals (hired labor, horticulture, fruit/veg sales); flags, never imputation |
| R5 | FY2026 is deferred (window ends FY2025), so crop year 2025 is truncated (about 1–2% of its workers start in the FY2026 file) and H3 cannot be tested | H | M | D26; `h2a_crop_year_vs_fy.csv` | `h2a_year_truncated` flag; test year 2024, crop year 2025 reported separately; H3 → stretch until BT-01 |
| R6 | Certified ≠ employed (upper bound) | H | M | §4.4 | Name the target "certified demand" everywhere; limitation in the report |
| R7 | Worksite undercount: the primary worksite hides spread to other counties (about 80% of cases have several worksites) | H | M | `h2a_addendum_b_profile.csv` | FY2020+ Addendum B allocation as a sensitivity and features (D19, D27) |
| R8 | Drive streaming / SSO: missing files can only be fetched by a human | M | M | Drive and Colab need GVSU SSO | Browser tasks BT-01–BT-03; the pipeline runs on what is staged and marks the rest PENDING |
| R9 | FSA under-reports orchards and berries relative to the Census (FSA/Census 0.12–0.54 for blueberries, apples) | H | M | `nass_fsa_acres_compare.csv` | Treat acres as a relative signal; add Census acreage as a check feature; caveat in the report |
| R10 | Geocoding: text/ZIP conflicts (5–9%), FY2016 ZIP-only | M | L | `h2a_mi_geo_quality.csv` | `geo_method` and `geo_conflict` flags; sensitivity without conflicts |
| R11 | Disk nearly full (5.5 GB free); parquet caches grow | M | M | `df -h` | In-place staging; caches only in `data/interim/` (safe to delete); `min_free_gb` check in staging |
| R12 | Skill I/II tier shares are only knowable for FY2026 (no skill field) | H | M | §4.4 | Tier inference from wage offers vs. thresholds (E12); scenarios run over a range of shares |
| R13 | Legacy notebook not audited cell by cell (not downloaded) | H | L | `docs/notebook_audit.md` PROVISIONAL | BT-03; the audit is re-checked in Sprint 1 task S1-0 |
