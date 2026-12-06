# Feasibility matrix (S0-8)

Status values:
- **available**: a column exists and can be used as is;
- **derivable**: computed from available columns;
- **collect**: needs a browser task;
- **not available**: does not exist; never assume it.

Evidence files are in `reports/discovery/`. Years are crop years unless marked FY.

## Targets

| Item | Status | Local source → column | Years | Grain | Caveats |
|---|---|---|---|---|---|
| Certified H-2A workers per county-year (**default target, PROVISIONAL**) | derivable | H-2A main → `workers_certified` (FY16–19 `NBR_WORKERS_CERTIFIED`, FY20+ `TOTAL_WORKERS_H2A_CERTIFIED`; see `configs/field_map.csv`) on master rows, MI worksite, certified status; summed by `county_fips` × `crop_year` | 2016–2025 (window ends FY2025, D26); crop year 2025 truncated | county × crop year | Certified is an upper bound on employment (§4.4). Primary worksite only: about 80% of cases list more than one worksite (`h2a_addendum_b_profile.csv`). |
| Any H-2A use (hurdle classifier label) | derivable | the target above > 0, on the 83-county spine | same | county × crop year | 51–57% of county-years are positive (`panel_window.csv`). Balanced enough; PR-AUC still reported. |
| Worker-hours (secondary target, scenario input) | derivable | workers × `weekly_hours` (`BASIC_NUMBER_OF_HOURS` FY16–19 / `ANTICIPATED_NUMBER_OF_HOURS` FY20+) × weeks between start and end (`REQUESTED_END_DATE_OF_NEED` / `REQUESTED_END_DATE`, FY20+ fallback `EMPLOYMENT_END_DATE`) | as the target | case → county × crop year | Unit check passed (`worker_hours_check.csv`). Weekly hours median 40, p05 35, p95 45–54, none above 80, none missing. Season median 18–26 weeks, p95 37–43, none above 52 weeks, one non-positive (FY2017). About 700–1,020 hours per worker. MI totals 2.6 M (FY2016) to 12.8 M (FY2025). Hours are *offered*, not worked. |
| Reliance gap | derivable (Sprint 4) | residual of observed workers vs. the NNLS / model prediction from acres | training years | county | Depends on the FSA crop-group map (Q9) and leave-one-year-out fits. |

## Features

| Item | Status | Local source → column | Years | Grain | Caveats |
|---|---|---|---|---|---|
| FSA planted acres by crop group (fresh / processed fruit & veg, field, forage, nursery) | derivable | FSA final snapshot → `PLANTED_ACRES` by `CROP`, `CROP_TYPE`, `INTENDED_USE` → `configs/fsa_crop_group_map.csv` (proposed) | 2016–2025 | county × crop year | Crawford (26039) is never listed; Keweenaw (26083) is missing from 2019 on: **unobserved** (NaN + `fsa_missing_county`, D17). `INTENDED_USE="Blank"` is about 98k acres per year (Q9). FSA reports only 12–54% of Census blueberry/apple acres (`nass_fsa_acres_compare.csv`): orchards and berries are under-reported to FSA, so acres are a relative signal, not a census. |
| Failed and prevented acres | available | FSA `FAILED_ACRES`, `PREVENTED_ACRES` | 2016–2025 | county × crop year | 2019 prevented 923k acres (wet year): an outlier year for features. |
| Grazing double use | derivable | FSA `INTENDED_USE` Grazing / Grain/Graze | 2016–2025 | county × crop year | 0.7–0.9% of acres; exclude from net acres. |
| Crop diversity, YoY change | derivable | FSA | 2017–2025 (YoY) | county × crop year | |
| Census hired workers, hired labor expense, contract labor expense | available | `nass_census_county_mi.csv` short_desc `LABOR, HIRED - NUMBER OF WORKERS`, `LABOR, HIRED - EXPENSE, MEASURED IN $`, `LABOR, CONTRACT - EXPENSE, MEASURED IN $` | Census 2017, 2022 | county × census year → period map | (D) suppression 0–10% (`nass_feature_candidates.csv`). Use the 2017 values for crop years ≤ 2021 and 2022 for ≥ 2022. |
| Migrant workers (Census) | available | `LABOR, MIGRANT - NUMBER OF WORKERS` | 2017, 2022 | county | 28–33% suppressed: use with flags only. |
| Horticulture sales (nursery/greenhouse proxy, H2) | available | `HORTICULTURE TOTALS, (EXCL CUT TREES & VEGETABLE SEEDS & TRANSPLANTS) - SALES, MEASURED IN $` | 2017, 2022 | county | 18.8% suppressed (65 counties with a value). `NURSERY TOTALS - SALES` is 57–62% suppressed. No `GREENHOUSE` short_desc exists. |
| Fruit / berry / vegetable sales totals | available | `FRUIT & TREE NUT TOTALS - SALES, MEASURED IN $`; `BERRY TOTALS - SALES, MEASURED IN $`; `VEGETABLE TOTALS, INCL SEEDS & TRANSPLANTS, IN THE OPEN - SALES, MEASURED IN $` | 2017, 2022 | county | 13–32% suppressed. |
| Farm operations, cropland, total sales, operating expense | available | `FARM OPERATIONS - NUMBER OF OPERATIONS`, `AG LAND, CROPLAND - ACRES`, `COMMODITY TOTALS - SALES, MEASURED IN $`, `EXPENSE TOTALS, OPERATING - EXPENSE, MEASURED IN $` | 2017, 2022 | county | 0–2.4% suppressed. |
| Net cash farm income | **not available** in the staged pull | the short_desc pattern `INCOME, NET CASH FARM` is absent from every NASS file | — | — | Use hired + contract labor expense or operating expense as the exposure denominator, or collect it (optional browser task BT-06). |
| State annual yield / price (apples, blueberries, cucumbers, squash, asparagus) | available | `nass_survey_state_mi.csv`, e.g. `APPLES - YIELD, MEASURED IN LB / ACRE`, `CUCUMBERS - PRICE RECEIVED, MEASURED IN $ / CWT` (`nass_state_series.csv`) | 2018–2025 (no 2016–2017) | state × year | Units differ by crop (LB/ACRE vs CWT/ACRE; $/LB vs $/CWT vs $/TON): never mix them without converting. The series starts in 2018, so as a feature it would cut the panel; use it as context only. |
| Season start month, season length | derivable | H-2A start / end dates | as the target | case → county | Start month mode 3–8 by year (`h2a_crop_year_vs_fy.csv`). |
| Addendum A activity / crop shares, wage + piece-rate offers per case | derivable FY2020+ | Addendum A `CROP_AGRICULTURAL_ACTIVITY`, `WAGE_OFFER`, `PER`, `PIECE_RATE_*` (FY2025 = old + new form) | FY2020–2025 | case → county × crop year | Covers 33–49% of MI cases: shares are among cases that filed Addendum A. Weights sum to 1 per case; never sum workers. FY2016–19 NaN + era flag (D27). |
| Addendum B worksites: count per case, workers per worksite, county spread, MI worksites of out-of-state employers | derivable FY2020+ | Addendum B Employment `TOTAL_WORKERS`, `PLACE_OF_EMPLOYMENT_*` (county column FY2025 only; city/ZIP otherwise) | FY2020–2025 | worksite → county × crop year | Geocode like the main file. Reconcile with the case total. FY2016–19 NaN (D19, D27). |
| Addendum B Housing: housing type / capacity | derivable FY2020+ (to profile in Sprint 1) | Addendum B Housing files (staged, not profiled) | FY2020–2025 | housing site → county | Columns not inspected yet (S1-6). |
| Contractor share (H-2ALC) | derivable FY2020+ only | H-2A `H2A_LABOR_CONTRACTOR` + `TYPE_OF_EMPLOYER_APPLICATION` (FY20+) | FY2020+ | county | No contractor field in FY2016–19 (`field_map.csv`: NOT AVAILABLE). Use it as a feature only in the 2020+ sub-panel, or as an archetype input. |
| Crop of the H-2A workers | **not available** for most cases | Addendum A `CROP_AGRICULTURAL_ACTIVITY` covers 33–49% of MI cases (45–60% of workers). Job titles name a crop in 13.9% of cases. | FY2020+ | case | Never treat this as complete. NNLS revealed intensity replaces crop labels (H1). |
| County centroid / boundaries (maps) | collect | `data/external/boundaries/` (BT-05) | — | county | Optional; a package may bundle them. |

## Scenario inputs (exposure, deterministic)

| Item | Status | Source | Caveats |
|---|---|---|---|
| Michigan AEWR 2016–2026 | collect (BT-04) → `data/external/aewr/aewr_mi.csv` | DOL OFLC AEWR page | Known values: 2023 $17.34, 2024 $18.50, 2025 $18.15. The Labor Analysis doc gives 2026 Skill I as **$13.77**; the kickoff gives **$13.78** (Q3). |
| OEWS Skill I / II with ACA, Aug-2026 update | collect (BT-04) | DOL | Skill I $13.78 → $14.45; Skill II $17.47 → $17.64; ACA $1.32 → $1.39 |
| Skill I / II case shares | **not available** for FY2016–25 (no skill field, §4.4); FY2026 deferred (D26) | FY2025 baseline: 79.6% of cases at exactly $18.15; experience < 3 months 28.3% | Scenario B runs over a range of Skill I shares (MSU's 73.6% for H1 FY2026 as the central case) until FY2026 is brought in (E2-6). |
| MI minimum wage $13.73 → $15.00 (Jan 2027) | available (config constant) | `configs/default.yaml` → `h2a.wage_thresholds` | |
| Exposure denominator | available (Census years) | hired + contract labor expense, or operating expense (above) | Net cash farm income not in the pull. |

## Panel window: recommendation

From `panel_window.csv`. County per case uses text, then ZIP. FY2016 has no county text: 82/83 cases resolve by ZIP and 1 case (30 workers) is unresolved.

| Window | Crop years | County-years (spine) | With H-2A | Counties ever active | Active every year | Active per year |
|---|---|---|---|---|---|---|
| 2016–2025 | 10 | 830 | 445 | 62 | 29 | 34–57 |
| 2019–2025 | 7 | 581 | 333 | 61 | 38 | 41–57 |
| 2016–2024 (complete only) | 9 | 747 | 388 | 58 | 29 | 34–51 |
| 2019–2024 (complete only) | 6 | 498 | 276 | 56 | 38 | 41–51 |

**Decision (D14, human): 10 crop years, 2016–2025**, with `h2a_year_truncated = 1` on crop year 2025 (the data window ends FY2025, D26).
- It gives 830 county-years against 581, so 3 more training years for the lag and persistence features, and only one fewer active county.
- FY2017–18 have county text after all (it was assumed they did not). Only FY2016 depends on the ZIP, and its ZIP match is 82/83.
- Time split: train crop years ≤ 2022, validate 2023, test 2024; crop year 2025 is reported separately (truncated).
- FY2026 Q3 (H3 check) is deferred.
- Sensitivity check: refit on 2019–2025 and report both.
