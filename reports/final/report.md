# Forecasting Michigan's H-2A Guest-Worker Demand, Reliance and Wage-Rule Exposure

*County-level evidence from DOL H-2A disclosures, USDA FSA crop acreage and the NASS Census of Agriculture. CIS-635 KDD project. Every number in this report is computed by code from the attached data when the report is built (`uv run python -m h2a_exposure.report.build`); the notebooks in `notebooks/` show each step with its outputs.*

## 1. Introduction

Michigan's fruit, vegetable and nursery growers increasingly hire seasonal workers through the federal H-2A guest-worker program. In the attached DOL disclosure files, Michigan's certified H-2A workers grew from 3,932 in crop year 2016 to 15,823 in 2025 (x4.0). Because H-2A wages are set by federal rule (the Adverse Effect Wage Rate, AEWR), a change of rule changes the wage bill of every county that relies on the program. The rule changed on 2025-10-02: the USDA-survey (FLS) based AEWR was replaced by an OEWS-based rate with two skill levels, and Michigan's minimum wage rises to $15.00 on 2027-01-01 (rates read from the official documents, section 2.5).

**Business question.** Given what a Michigan county plants:

1. how much H-2A labor will it need next season (county forecast)?
2. which counties use more H-2A labor than their crops explain (the **reliance gap**)?
3. how much would their H-2A wage bill change under (A) the old FLS-based AEWR, (B) the 2026 OEWS Skill I/II rule, or (C) B with Michigan's $15.00 minimum wage from 2027?

**Hypotheses.** H1: fruit and vegetable acres drive H-2A demand. H2: a residual reliance gap exists after crops are accounted for. H3 (descriptive): crop year 2026, the first season under the new rule, is above the forecast.

**Data.** Three sources are joined on a county × crop-year key: 4,124 Michigan certified H-2A cases (FY2016–FY2026, 127,830 certified worker-slots), FSA planted acres per county and crop for crop years 2016–2026, and NASS Census of Agriculture county values (2017, 2022). Official wage-rate documents (Federal Register, DOL, Michigan statute) supply the scenario rates; they are checked against the wage offers in the H-2A data.

**Headline findings** (details in section 4):

- **Forecast:** on the held-out test year 2025, last year's count (persistence) has a mean absolute error of 27.1 workers per county; the best model (hurdle_gbm) has 37.2. No model beats persistence, so the county forecast is persistence; the models add information on *whether* a county uses H-2A at all and on what drives the level.
- **H1 supported:** the revealed labor intensity (workers per 1,000 planted acres) is positive for every fruit and vegetable group and zero for field_crop, forage_pasture.
- **H2 supported:** 5 counties use more H-2A labor than their crops explain in almost every year under both crop-only models: Emmet, Kalamazoo, Kent, Monroe, St Joseph.
- **Exposure:** on the 2025 hours, the state H-2A wage bill at the floor is $227.1 M under A, $209.6 M under B (-7.7%) and $211.5 M under C (-6.9%): the new rule lowers the floor, most where entry-level (Skill I) hours dominate.
- **Archetypes:** 5 county archetypes from crop mix, H-2A use and the reliance gap (section 4.6, maps in figures 2, 4, 5 and 7).

## 2. Methodology

### 2.1 KDD process

The project follows the KDD process; each step is a pure, tested function with a thin `run(config)` and a numbered notebook that executes it on the data:

| KDD step | What was done | Code | Notebook |
|---|---|---|---|
| Selection | Register and hash every raw file; select one file per source and year | `data/stage_raw.py`, `data/verify.py` | 01 |
| Pre-processing | Harmonize H-2A columns across eras; Michigan + certified filter; one row per case; worksite → county | `harmonize/h2a.py`, `geo/geocode.py` | 02, 03 |
| Transformation | County × crop-year target; FSA crop-group acres; NASS Census features; addenda features; the panel join | `harmonize/county_year.py`, `features/*`, `panel/spine.py` | 04–07 |
| Data mining | Baselines, NNLS intensity, hurdle models, reliance-gap models | `models/*` | 08, 10, 11 |
| Interpretation / evaluation | Rolling-origin backtest, permutation importance, gap ranking, wage-bill scenarios | `models/*`, `scenarios/*` | 08–11 |

### 2.2 Keys and unit of analysis

- **Geography:** the 5-character county FIPS code (`26` + 3 digits). County names never join: they are converted to FIPS first.
- **Time:** `crop_year` = the calendar year in which the H-2A job starts (not the DOL fiscal year, which runs October–September). A crop year *y* gathers cases from the FY *y* and FY *y+1* files, so it is complete only when both are loaded; the last crop year is flagged `h2a_year_truncated`.
- **Unit:** one row per county × crop year: 83 counties × 11 crop years (2016–2026) = 913 rows (the *spine*).
- **Target:** `workers_certified`, the number of H-2A workers certified by DOL for jobs whose primary worksite is in the county and that start in the crop year.

### 2.3 Forecast models (next season)

Every model is fitted only on crop years ≤ *t* (the origin) and predicts *t + 1* (rolling origin, time-based; no random split):

| Model | Prediction for county *c*, year *t + 1* | Role |
|---|---|---|
| persistence | *y*(*c*, *t*) | the naive baseline every model must beat |
| mean3 | mean of *y*(*c*, *t−2 … t*) | smoother naive baseline |
| nnls | Σ<sub>g</sub> β<sub>g</sub> · acres<sub>g</sub>(*c*, *t+1*) / 1,000, β ≥ 0, no intercept | revealed labor intensity per crop group (H1) |
| hurdle_glm | P(*y* > 0) from logistic regression × E[*y* \| *y* > 0] from linear regression on log(1 + *y*) with Duan smearing | two-part model for many zero counties |
| hurdle_gbm | the same two parts with gradient-boosted trees (classifier; Poisson-loss regressor) | non-linear hurdle |
| tweedie_glm | one-part Tweedie GLM, log link, power 1.5 | zeros and amounts in one distribution |
| delta_gbm | *y*(*c*, *t*) + a gradient-boosted correction learned on *y*(*t+1*) − *y*(*t*) | can a model improve on persistence? |

**Features** (for a row of crop year *r*, all known when forecasting *r* from *r − 1*): lagged workers *y*(*r−1*), *y*(*r−2*), the 3-year mean of lags and an any-use flag; the FSA planted acres of crop year *r* by crop group (fsa_fresh_fruit_acres, fsa_processed_fruit_acres, fsa_fresh_veg_acres, fsa_processed_veg_acres, fsa_nursery_hort_acres, fsa_field_crop_acres, fsa_forage_pasture_acres, fsa_fruit_veg_share); and, for the tree models, NASS Census values (nass_fruit_nut_sales, nass_vegetable_sales, nass_berry_sales, nass_horticulture_sales, nass_nursery_sales, nass_hired_workers, nass_hired_labor_expense, nass_migrant_workers, nass_cropland_acres, nass_farm_operations). Nothing is imputed: the tree models take missing values natively; the GLMs use only fully observed columns on log(1 + x) scale, standardized.

**Gradient boosting settings** (scikit-learn `HistGradientBoosting*`, from `configs/default.yaml`): 200 iterations, learning rate 0.05, at most 8 leaves per tree, at least 20 rows per leaf, L2 penalty 1.0, random state 0. The settings are deliberately small: there are only about 80 counties per year.

**Evaluation.** Origins 2018–2024; target years ≤ 2023 are backtest, 2024 is validation (model choice) and 2025 is the test year (reported once). Metrics: mean absolute error (MAE, workers per county), RMSE, MAE on counties that use H-2A, total error in % of the state total, and Spearman rank correlation. All models are scored on the same counties (those with FSA acres). The any-use stage is scored with ROC-AUC, PR-AUC and F1 (probability ≥ 0.5) against the naive classifier "used H-2A last year".

**Permutation importance.** hurdle_gbm is fitted on crop years < 2025 and scored on 2025; each feature is shuffled across counties 20 times and the mean rise in MAE is its importance.

### 2.4 Reliance gap (H2)

The gap is what a county uses beyond what its **crops** explain, so the models use crop structure only (no lagged workers and no labor columns, which would explain the reliance away), on complete crop years and FSA counties:

- **nnls_loyo:** workers ~ planted acres by crop group with non-negative slopes, leave one year out (fit on the other years, predict the held-out year). Seven non-negative slopes cannot memorise a county, so holding out a year is enough.
- **gbm_loco:** gradient boosting (Poisson loss) on acres + NASS crop-sales values (nass_fruit_nut_sales, nass_vegetable_sales, nass_berry_sales, nass_horticulture_sales, nass_nursery_sales, nass_cropland_acres, nass_farm_operations) + crop year, leave one **county** out: a flexible model trained on a county's other years would learn its level and hide the gap.

H-2A grew several-fold over the window, so each year's predictions are scaled to that year's state total; the residual (actual − scaled prediction) is the county's departure from its crop-implied share. Per county: mean residual (workers per year), gap ratio (Σ actual / Σ predicted), years with a positive residual and a one-sided sign test. `persistent_gap` = positive in ≥ 7 years and p < 0.05. The sign test treats years as independent, which they are not, so it is a screen rather than a formal test.

### 2.5 Wage-bill exposure (scenarios A, B, C)

Hours of the base crop year (the last complete one) are split by skill level: Skill I = the job order requires fewer than 3 months of experience, Skill II otherwise. Wage bill = Skill I hours × Skill I floor + Skill II hours × Skill II floor, with every certified hour paid at the floor (so the comparison isolates the rule; offers above the floor are reported separately). Floors: A = FLS AEWR in force in 2025; B = OEWS Skill I / II rates in force on 2026-08-03; C = B with each floor raised to Michigan's minimum wage in force on 2027-01-01. Change is reported in dollars, percent and as a share of the county's NASS hired-labor expense.

**Rates are not typed in.** `scenarios/rate_sources.py` reads each rate from saved official documents (annual Federal Register AEWR notices, the October 2025 interim final rule, the DOL FLAG workbook, MCL 408.934). They are validated against the data in the same run: every AEWR period must equal the most frequent hourly wage offered by Michigan certified cases starting in that period, and every OEWS period (with enough cases) must equal the most frequent offer of cases *filed* in that period at that skill level. A disagreement stops the run.

### 2.6 County archetypes (unsupervised)

Counties with FSA acres are described by the mean over the last 3 complete crop years of: the share of planted acres in each crop group (fresh_fruit, processed_fruit, fresh_veg, processed_veg, nursery_hort, field_crop, forage_pasture), log(1 + fruit and vegetable acres), log(1 + certified H-2A workers), and asinh of the county's reliance gap (nnls_loyo, section 2.4; asinh keeps the sign and compresses the few very large gaps). Features are standardised to z-scores. k-means (50 random starts) and Ward hierarchical clustering are fitted for k = 2 … 8; k is the highest mean silhouette among k = 3 … 8 (k = 2 is reported but only separates H-2A from non-H-2A counties). The two methods are compared with the adjusted Rand index (ARI). Each archetype is named by code from its centroid: the features with |z| ≥ 0.75 (at most three). Wage-bill exposure is *described* per archetype, not used to form them: a county with no H-2A hours has no percent change, and inventing one would be imputation.

## 3. Data analysis

### 3.1 Ingestion

All inputs live in `data/raw/` (read-only) and are registered in `data/MANIFEST.csv` with a SHA-256 hash; `data.verify` re-hashes them before every run. Excel files are read once with the calamine engine, every cell as text, and cached as parquet so that no value is silently converted. Where a source publishes several cumulative snapshots per year (FSA), only the latest is selected; snapshots are never stacked. Files used:

| source / kind             |   files | first_year   | last_year   |   size (MB) |
|:--------------------------|--------:|:-------------|:------------|------------:|
| fsa_snapshot              |      11 | 2016         | 2026        |       257.6 |
| h2a_addendum_a            |       7 | 2020         | 2025        |        16.1 |
| h2a_addendum_b_employment |       6 | 2020         | 2025        |        66.9 |
| h2a_addendum_b_housing    |       6 | 2020         | 2025        |        13.5 |
| h2a_main                  |      11 | 2016         | 2026        |       322.7 |
| nass                      |       5 | —            | —           |        64.8 |

FY2026 was added as the Q4 release of the main disclosure file; DOL released no FY2026 addenda with it, so addendum features for crop year 2026 are *unobserved* (NaN), not zero. FSA crop year 2026 is the 2026-08-01 snapshot (section 3.3).

### 3.2 Pre-processing the H-2A disclosures

The DOL files change layout across three eras (FY2016–18, FY2019, FY2020+), so every field is read through an approved field map (`configs/field_map.csv`) into canonical names. Then, per fiscal year: (1) keep rows whose **worksite** state is Michigan; (2) keep certified cases (status contains CERTIFICATION, including partial and expired certifications); (3) keep one master row per case (FY2016–19 the primary row, FY2020+ the first row), so sub-rows never double-count workers. Each filter writes a row-count waterfall:

|   fiscal year |   national rows |   Michigan worksite |   certified |   cases |   certified workers |
|--------------:|----------------:|--------------------:|------------:|--------:|--------------------:|
|          2016 |          11,597 |                  88 |          83 |      83 |               3,878 |
|          2017 |          12,930 |                 153 |         148 |     148 |               6,432 |
|          2018 |          14,452 |                 225 |         219 |     218 |               8,359 |
|          2019 |          15,877 |                 273 |         262 |     260 |               9,096 |
|          2020 |          14,063 |                 302 |         296 |     296 |               9,912 |
|          2021 |          16,334 |                 370 |         354 |     354 |              11,376 |
|          2022 |          19,088 |                 476 |         465 |     465 |              15,524 |
|          2023 |          20,881 |                 531 |         525 |     525 |              15,094 |
|          2024 |          22,621 |                 567 |         562 |     562 |              15,015 |
|          2025 |          24,526 |                 634 |         604 |     604 |              15,984 |
|          2026 |          24,259 |                 614 |         609 |     609 |              17,160 |

Derived fields: start and end dates (FY2019 requested start of need; FY2020+ requested begin date with the employment begin date as fallback), `crop_year` = year of the start date, worker-hours = workers × weekly hours × season weeks, the hourly wage offer (only when the unit is per hour), required experience in months (Skill I / II) and the filing date. Nothing is imputed: a missing value stays missing.

**Worksite → county.** County text is matched to FIPS first; a ZIP code (Census ZCTA → county) and finally a city that lies in a single Michigan county are fallbacks:

| method      |   cases |   workers |   share of cases |
|:------------|--------:|----------:|-----------------:|
| county_text |   3,996 |   122,500 |            0.969 |
| zip         |     127 |     5,300 |            0.031 |
| city        |       1 |        30 |            0.000 |

The external ZIP and city lookups are validated against the county text the data itself carries: ZIP agrees in 92.8% of cases and city in 94.3%. 287 cases have county text and ZIP pointing to different counties; county text wins (PROVISIONAL, Q5) and the case is flagged.

**County × crop-year target.** Cases are summed per county and crop year on the spine (a county with no case has a structural 0):

|   crop year |   counties with H-2A |   cases |   certified workers |   worker-hours (M) | truncated   |
|------------:|---------------------:|--------:|--------------------:|-------------------:|:------------|
|        2016 |                   34 |      85 |               3,932 |               2.67 |             |
|        2017 |                   37 |     147 |               6,402 |               4.38 |             |
|        2018 |                   41 |     222 |               8,696 |               6.28 |             |
|        2019 |                   41 |     257 |               8,820 |               6.37 |             |
|        2020 |                   45 |     297 |               9,960 |               6.85 |             |
|        2021 |                   42 |     356 |              11,577 |               8.34 |             |
|        2022 |                   47 |     463 |              15,266 |              10.88 |             |
|        2023 |                   50 |     527 |              15,236 |              12.06 |             |
|        2024 |                   51 |     563 |              15,076 |              12.09 |             |
|        2025 |                   57 |     603 |              15,823 |              12.51 |             |
|        2026 |                   56 |     604 |              17,042 |              14.45 | yes         |

![Figure 1. Certified H-2A workers and counties using H-2A, by crop year; the last year is partial.](../figures/fig1_trend.png)

*Figure 1. Certified H-2A workers and counties using H-2A, by crop year; the last year is partial.*

![Figure 2. Certified H-2A workers by county, base crop year.](../figures/fig3_map_workers.png)

*Figure 2. Certified H-2A workers by county, base crop year.*

### 3.3 Pre-processing FSA crop acreage

Each year's selected snapshot is filtered to Michigan (state code 26; 5,716–6,326 rows a year). Each crop × type × intended-use combination is mapped to one crop group by a rule table (`configs/fsa_crop_group_map.csv`; fresh vs processed fruit and vegetables, nursery/horticulture, field crops, forage/pasture, other); an unmapped combination stops the run. Planted acres are summed per county, crop year and group, and the group totals must equal the input acres. Michigan totals in thousand acres:

|   crop year |   FRESH_FRUIT |   PROCESSED_FRUIT |   FRESH_VEG |   PROCESSED_VEG |   NURSERY_HORT |   FIELD_CROP |
|------------:|--------------:|------------------:|------------:|----------------:|---------------:|-------------:|
|        2016 |          22.1 |              50.5 |        35.5 |            80.2 |           15.8 |      5,102.3 |
|        2017 |          20.0 |              48.8 |        31.8 |            77.2 |           13.8 |      5,089.3 |
|        2018 |          19.1 |              46.3 |        32.7 |            76.6 |           14.4 |      5,135.1 |
|        2019 |          20.7 |              44.3 |        33.4 |            76.8 |           13.3 |      4,410.2 |
|        2020 |          20.8 |              41.5 |        32.6 |            78.1 |           13.6 |      5,224.3 |
|        2021 |          21.7 |              41.3 |        32.8 |            80.3 |           13.2 |      5,223.6 |
|        2022 |          21.5 |              42.1 |        29.9 |            79.5 |           12.8 |      5,152.5 |
|        2023 |          22.3 |              41.3 |        33.0 |            76.3 |           12.6 |      5,158.6 |
|        2024 |          24.5 |              42.1 |        32.3 |            70.9 |           11.9 |      5,032.5 |
|        2025 |          25.1 |              42.8 |        38.1 |            71.6 |           11.5 |      5,142.2 |
|        2026 |          27.4 |              43.7 |        36.4 |            72.7 |           12.0 |      5,113.2 |

**Snapshot timing.** Crop year 2026 is only available as the 2026-08-01 file; FSA snapshots are cumulative, so an August file undercounts. For earlier years with both an early-August and a final snapshot, August acres as a share of final acres:

|   crop year |   FRESH_FRUIT |   FRESH_VEG |   PROCESSED_VEG |   FIELD_CROP |
|------------:|--------------:|------------:|----------------:|-------------:|
|        2016 |         0.980 |       0.930 |           0.989 |        0.981 |
|        2017 |         0.989 |       0.951 |           0.973 |        0.980 |
|        2018 |         0.972 |       0.959 |           0.982 |        0.972 |
|        2019 |         0.917 |       0.902 |           0.943 |        0.962 |
|        2020 |         0.932 |       0.785 |           0.895 |        0.908 |
|        2021 |         0.992 |       0.944 |           0.955 |        0.996 |
|        2023 |         0.993 |       0.967 |           0.991 |        0.995 |
|        2024 |         0.981 |       0.979 |           0.997 |        0.997 |
|        2025 |         0.893 |       0.799 |           0.963 |        0.985 |

Field crops are almost complete in August, but fresh fruit and especially fresh vegetables can be understated by up to a fifth. The 2026 acres are used as published (no adjustment); the 2026 forecast must be read with this in mind.

### 3.4 Pre-processing NASS Census values

County values from the 2017 and 2022 Census of Agriculture are re-parsed from their raw text (and must equal NASS's own parsed value). Suppressed cells, (D) and (Z), stay NaN with a flag. Census 2017 describes crop years 2016–2021 and Census 2022 describes 2022 onward (`nass.census_for_crop_years`). Coverage:

| feature                    |   counties with value 2017 |   counties with value 2022 |
|:---------------------------|---------------------------:|---------------------------:|
| ag_sales_total             |                         83 |                         81 |
| berry_sales                |                         54 |                         54 |
| contract_labor_expense     |                         72 |                         74 |
| cropland_acres             |                         83 |                         83 |
| farm_operations            |                         83 |                         83 |
| fruit_nut_sales            |                         61 |                         67 |
| hired_labor_expense        |                         80 |                         78 |
| hired_workers              |                         79 |                         82 |
| hired_workers_lt150d       |                         73 |                         77 |
| horticulture_sales         |                         65 |                         65 |
| migrant_workers            |                         36 |                         49 |
| nursery_sales              |                         26 |                         29 |
| operating_expense          |                         83 |                         83 |
| vegetable_fresh_acres      |                         53 |                         46 |
| vegetable_processing_acres |                         46 |                         30 |
| vegetable_sales            |                         71 |                         62 |

### 3.5 Joining the sources (the panel)

The three datasets share no common identifier, so they are joined through two keys built in pre-processing: the 5-digit county FIPS and the crop year. The design rules are:

1. **A fixed spine.** The panel starts from every Michigan county (the 83 counties of the NASS county crosswalk) × every crop year: 913 rows. Every source is aggregated to exactly one row per county × crop year *before* the join and joined to the spine with a **left join** that is validated one-to-one. No row can be added or lost, and duplicate keys stop the run.
2. **Each source is aligned to the crop year in its own way:**

| Source | Native grain | How it becomes county × crop year | Missing value means |
|---|---|---|---|
| H-2A main file | case (one employer job order) | worksite county (text → ZIP → city); crop year = year the job starts; summed | no case = structural 0 |
| Addendum B Housing / Employment, Addendum A | site or crop row of a case | linked to the case by fiscal year + case number, then to the case's county and crop year | NaN where FY *y* has no addendum (before FY2020; FY2026) |
| FSA acreage | county × crop × use, one snapshot per year | crop group sums; FSA crop year = crop year | county absent from FSA = NaN + `fsa_missing_county` |
| NASS Census | county, Census year | Census 2017 → crop years 2016–2021; Census 2022 → 2022+ | suppressed (D)/(Z) = NaN + flag |

3. **Counts are conserved and checked:** the panel's certified workers equal the case table's, row count equals the spine, keys are unique and match `^26\d{3}$`. These are asserts in `panel/spine.py` and pytest tests, so a broken join cannot produce a report.

4. **Map geometry** comes from the Census cartographic county file (2023). It is an external file, so it is checked against the data before any map is drawn: its Michigan features are 83 county FIPS codes, exactly the spine (no county missing, none extra). Only the geometry is used.

Join diagnostics (every source matches every spine row on the key):

| source table   |   rows |   matched on key |   spine rows without a source row |   source rows not on spine |
|:---------------|-------:|-----------------:|----------------------------------:|---------------------------:|
| h2a            |    913 |              913 |                                 0 |                          0 |
| housing        |    913 |              913 |                                 0 |                          0 |
| addenda        |    913 |              913 |                                 0 |                          0 |
| fsa            |    913 |              913 |                                 0 |                          0 |
| nass           |    913 |              913 |                                 0 |                          0 |

Row-count waterfall of the join:

| step              |   rows in |   rows out | reason                         |
|:------------------|----------:|-----------:|:-------------------------------|
| spine             |       913 |        913 | 83 counties x crop years       |
| left join h2a     |       913 |        913 | a left join never removes rows |
| left join housing |       913 |        913 | a left join never removes rows |
| left join addenda |       913 |        913 | a left join never removes rows |
| left join fsa     |       913 |        913 | a left join never removes rows |
| left join nass    |       913 |        913 | a left join never removes rows |

Worker conservation: panel 127,830 certified workers = case table 127,830 (equal).

Where values are missing after the join, by source (structural zeros are not missing):

| source                                      |   columns |   mean share missing |
|:--------------------------------------------|----------:|---------------------:|
| USDA NASS Census of Agriculture             |        33 |                0.103 |
| USDA FSA crop acreage                       |        16 |                0.020 |
| US DOL OFLC H-2A (main file)                |        13 |                0.165 |
| US DOL OFLC H-2A Addenda A and B Employment |        10 |                0.602 |
| US DOL OFLC H-2A Addendum B Housing         |         5 |                0.478 |
| spine (NASS county crosswalk)               |         3 |                0.000 |

Counties without FSA rows (kept on the spine, NaN acres, flagged; the models skip them):

| county   |   from |   to |   crop years |
|:---------|-------:|-----:|-------------:|
| CRAWFORD |   2016 | 2026 |           11 |
| KEWEENAW |   2019 | 2026 |            8 |

### 3.6 Training set-up

The panel is the only modelling input. For each origin, the training rows are the county-years up to the origin with FSA acres; the model then predicts the next crop year. Lagged workers are computed per county from the panel target, so a lag that falls before the panel is NaN rather than 0.

|   origin t | train crop years   |   training rows (FSA counties) |   predicts | split                            |
|-----------:|:-------------------|-------------------------------:|-----------:|:---------------------------------|
|       2018 | 2016–2018          |                            246 |       2019 | backtest                         |
|       2019 | 2016–2019          |                            327 |       2020 | backtest                         |
|       2020 | 2016–2020          |                            408 |       2021 | backtest                         |
|       2021 | 2016–2021          |                            489 |       2022 | backtest                         |
|       2022 | 2016–2022          |                            570 |       2023 | backtest                         |
|       2023 | 2016–2023          |                            651 |       2024 | validation                       |
|       2024 | 2016–2024          |                            732 |       2025 | test                             |
|       2025 | 2016–2025          |                            813 |       2026 | forecast (truncated, not scored) |

Crop year 2026 is truncated (FY2027 not loaded) and its acres are early-season, so it is forecast but never used as a test year.

## 4. Results and interpretation

### 4.1 How much H-2A labor next season? (forecast)

MAE in workers per county, every model on the same counties:

|   target year | split      |   persistence |   mean3 |   nnls |   hurdle_glm |   hurdle_gbm |   tweedie_glm |   delta_gbm |
|--------------:|:-----------|--------------:|--------:|-------:|-------------:|-------------:|--------------:|------------:|
|          2019 | backtest   |          32.7 |    39.7 |   68.7 |         82.3 |         39.3 |          60.0 |        53.0 |
|          2020 | backtest   |          28.7 |    39.5 |   83.0 |         48.0 |         40.0 |          43.6 |        37.9 |
|          2021 | backtest   |          52.4 |    58.8 |   89.0 |         55.8 |         62.8 |          59.0 |        48.6 |
|          2022 | backtest   |          71.1 |    80.4 |  113.5 |         57.8 |         72.1 |          60.7 |        79.6 |
|          2023 | backtest   |          29.2 |    53.3 |  109.1 |         62.5 |         50.3 |          58.0 |        47.5 |
|          2024 | validation |          28.5 |    25.5 |   97.7 |         61.8 |         31.1 |          40.2 |        43.8 |
|          2025 | test       |          27.1 |    40.6 |  112.7 |         62.5 |         37.2 |          58.6 |        37.7 |

Test year 2025 in detail:

| model       |    mae |   rmse |   mae_active_counties |   total_error_pct |   spearman |
|:------------|-------:|-------:|----------------------:|------------------:|-----------:|
| persistence |  27.15 |  77.16 |                 39.27 |             -4.68 |       0.94 |
| mean3       |  40.63 | 105.55 |                 58.69 |             -3.95 |       0.93 |
| nnls        | 112.68 | 293.77 |                155.64 |            -22.62 |       0.79 |
| nnls_recent | 125.43 | 299.09 |                170.56 |             10.14 |       0.80 |
| hurdle_glm  |  62.45 | 156.02 |                 89.59 |             17.90 |       0.93 |
| hurdle_gbm  |  37.18 | 107.41 |                 53.41 |             -0.45 |       0.94 |
| tweedie_glm |  58.60 | 149.82 |                 83.54 |             -1.81 |       0.94 |
| delta_gbm   |  37.72 |  94.09 |                 54.30 |             -0.26 |       0.95 |

**Interpretation.**

- **Persistence wins.** On the validation year 2024 the best fitted model (hurdle_gbm) has MAE 31.1 against 28.5 for persistence; on the test year 2025 the best (hurdle_gbm) has 37.2 against 27.1. The other naive baseline, mean3, beats persistence on validation (25.5) and does not beat it on test (40.6), so it is not a stable alternative. The recommended county forecast is therefore last season's count; this is reported, not hidden (the project's definition of done).
- **Why:** county levels are very persistent: last year's count ranks counties at Spearman 0.90–0.98 against the next year's in every scored year. The features describe crops and farm structure, which change slowly, while the year-to-year changes in a county come from its H-2A employers, which the features do not see.
- **Where models help:** at least one model beat persistence in 2021, 2022 year(s): state growth into those years was 16.2%, 31.9% against a median of 5.0% over all scored years. When the whole state grows fast, the lagged levels and acres carry some information about expansion that persistence cannot.
- **Does a county use H-2A at all?** The hurdle classifiers rank counties better than "used H-2A last year" (test ROC-AUC 0.972 GLM, 0.983 GBM vs 0.955), but at a 0.5 threshold the F1 (0.953) only matches the naive one (0.953): the better ranking is useful to flag counties that are likely to start or stop, not to classify them.

|   crop_year | classifier   |   roc_auc |   pr_auc |    f1 |
|------------:|:-------------|----------:|---------:|------:|
|        2024 | hurdle_glm   |     0.989 |    0.994 | 0.970 |
|        2024 | hurdle_gbm   |     0.974 |    0.989 | 0.961 |
|        2024 | lag1_any     |     0.964 |    0.966 | 0.970 |
|        2025 | hurdle_glm   |     0.972 |    0.989 | 0.953 |
|        2025 | hurdle_gbm   |     0.983 |    0.993 | 0.953 |
|        2025 | lag1_any     |     0.955 |    0.972 | 0.953 |

**What drives the level (permutation importance, hurdle_gbm, test year):**

| feature                  |   mae_increase_mean |   mae_increase_sd |
|:-------------------------|--------------------:|------------------:|
| lag1                     |              134.83 |             11.57 |
| nass_hired_labor_expense |               21.64 |              5.59 |
| nass_migrant_workers     |               20.31 |              5.39 |
| nass_fruit_nut_sales     |               13.60 |              4.87 |
| fsa_fruit_veg_share      |               13.60 |              6.66 |
| lag2                     |               11.74 |              1.97 |
| nass_vegetable_sales     |                9.83 |              2.66 |
| mean3_lag                |                6.25 |              1.97 |

Last year's workers dominate; after them come nass_hired_labor_expense, nass_migrant_workers, nass_fruit_nut_sales, fsa_fruit_veg_share. 2 feature(s) have importance ≤ 0 (shuffling them does not hurt the test year): lag1_any, fsa_processed_fruit_acres.

### 4.2 H1: do fruit and vegetable acres drive H-2A demand?

Revealed labor intensity β (NNLS, all crop years ≤ 2024), certified workers per 1,000 planted acres:

| crop group      |     β |
|:----------------|------:|
| fresh_fruit     | 227.6 |
| fresh_veg       | 121.7 |
| nursery_hort    |  37.4 |
| processed_fruit |  15.4 |
| processed_veg   |  11.2 |
| field_crop      |   0.0 |
| forage_pasture  |   0.0 |

**Interpretation.** Every fruit and vegetable group has β > 0; β = 0 for field_crop, forage_pasture; the most labor-intensive groups are fresh_fruit and fresh_veg. H1 is supported as a statement about *intensity*. Acres alone are the worst forecaster in 4.1: counties with similar crops rely on H-2A very differently, which is what the reliance gap measures.

![Figure 3. Fruit and vegetable acres against certified H-2A workers per county (means of the cluster window); red = persistent reliance gap in both gap models.](../figures/fig2_acres_vs_workers.png)

*Figure 3. Fruit and vegetable acres against certified H-2A workers per county (means of the cluster window); red = persistent reliance gap in both gap models.*

### 4.3 H2: which counties use more H-2A labor than their crops explain?

Reliance-gap ranking, nnls_loyo (mean workers per year above the crop-implied share):

|   rank | county     |   workers_total |   predicted_total |   mean_residual |   gap_ratio |   years_positive |   years |   persistent_gap |
|-------:|:-----------|----------------:|------------------:|----------------:|------------:|-----------------:|--------:|-----------------:|
|      1 | OTTAWA     |          13,013 |          4,149.53 |          886.35 |        3.14 |               10 |      10 |              yes |
|      2 | OCEANA     |          11,909 |          6,208.28 |          570.07 |        1.92 |                8 |      10 |               no |
|      3 | KENT       |          15,339 |         10,391.53 |          494.75 |        1.48 |                9 |      10 |              yes |
|      4 | ST JOSEPH  |           7,547 |          4,983.51 |          256.35 |        1.51 |               10 |      10 |              yes |
|      5 | MONROE     |           5,527 |          3,513.68 |          201.33 |        1.57 |                9 |      10 |              yes |
|      6 | BRANCH     |           3,210 |          2,087.40 |          112.26 |        1.54 |                8 |      10 |               no |
|      7 | MANISTEE   |           1,953 |            904.19 |          104.88 |        2.16 |                5 |      10 |               no |
|      8 | KALAMAZOO  |           1,868 |          1,010.37 |           85.76 |        1.85 |                9 |      10 |              yes |
|      9 | EMMET      |             780 |             39.49 |           74.05 |       19.75 |               10 |      10 |              yes |
|     10 | CHARLEVOIX |             429 |             55.31 |           37.37 |        7.76 |               10 |      10 |              yes |
|     11 | MISSAUKEE  |           2,438 |          2,090.58 |           34.74 |        1.17 |                5 |      10 |               no |
|     12 | LAPEER     |           2,308 |          1,966.33 |           34.17 |        1.17 |                8 |      10 |               no |

**Interpretation.** A residual gap exists and persists: 8 counties (nnls_loyo) and 11 (gbm_loco) are above their crop-implied share in almost every year. Both models flag **Emmet, Kalamazoo, Kent, Monroe, St Joseph**. The two rankings agree at Spearman 0.636. Counties flagged by one model only (NNLS: Charlevoix, Oakland, Ottawa; GBM: Benzie, Branch, Lapeer, Lenawee, Luce, Oceana) differ in what each model can explain: NNLS sees only FSA acres, while the GBM also sees Census crop sales and is never trained on the county it predicts. The counties both models flag are the robust result. H2 is supported; the headline ranking is nnls_loyo (PROVISIONAL, Q16).

![Figure 4. Reliance gap by county (nnls_loyo mean residual); outlined = persistent gap; hatched = no FSA acres.](../figures/fig4_map_gap.png)

*Figure 4. Reliance gap by county (nnls_loyo mean residual); outlined = persistent gap; hatched = no FSA acres.*

### 4.4 County forecast for crop year 2026 and H3

Forecasts from origin 2025 (largest counties by persistence) next to the observed, partial 2026 count:

| county    |   persistence |   hurdle_gbm |   delta_gbm |   actual |
|:----------|--------------:|-------------:|------------:|---------:|
| OTTAWA    |         2,154 |        1,768 |       2,212 |    2,684 |
| KENT      |         2,041 |        2,092 |       2,081 |    2,133 |
| OCEANA    |         1,799 |        1,669 |       1,793 |    2,047 |
| BERRIEN   |         1,285 |        1,342 |       1,186 |    1,194 |
| ST JOSEPH |           955 |        1,010 |       1,074 |    1,272 |
| VAN BUREN |           912 |        1,108 |       1,041 |    1,017 |
| MONROE    |           644 |          639 |         623 |      454 |
| MISSAUKEE |           613 |          559 |         567 |      674 |
| ALLEGAN   |           529 |          594 |         566 |      569 |
| BRANCH    |           441 |          326 |         375 |      278 |

Crop year 2026 as observed in the FY2026 file is a lower bound; historically at most 4.2% of a crop year arrived in the next fiscal year's file, which gives the upper bound:

| forecast    |   state total (FSA counties) |   observed / forecast |   upper bound / forecast |
|:------------|-----------------------------:|----------------------:|-------------------------:|
| persistence |                   15,817.000 |                 1.077 |                    1.124 |
| hurdle_glm  |                   19,227.108 |                 0.886 |                    0.924 |
| hurdle_gbm  |                   15,850.631 |                 1.075 |                    1.121 |
| tweedie_glm |                   15,905.393 |                 1.071 |                    1.117 |
| delta_gbm   |                   16,537.233 |                 1.030 |                    1.075 |

**Interpretation (H3, descriptive).** Even the lower bound of crop year 2026 (17,036 workers in the FSA counties) is above the persistence forecast (15,817), i.e. 7.7% growth in the first season under the new, lower OEWS-based floor. This is consistent with H3, but it is descriptive: one year, no counterfactual, and growth was also strong before the rule changed.

### 4.5 Wage-bill exposure (base crop year 2025)

Rates (read from the official documents) and the checks against the data:

| effective_date   | end_date   |   aewr_file |   cases |   modal_wage_offer |   cases_at_aewr_share |   match |
|:-----------------|:-----------|------------:|--------:|-------------------:|----------------------:|--------:|
| 2015-12-22       | 2016-12-22 |      12.020 |      85 |             12.020 |                 0.882 |     yes |
| 2016-12-23       | 2018-01-03 |      12.750 |     147 |             12.750 |                 0.912 |     yes |
| 2018-01-04       | 2019-01-08 |      13.060 |     225 |             13.060 |                 0.888 |     yes |
| 2019-01-09       | 2020-01-01 |      13.540 |     256 |             13.540 |                 0.929 |     yes |
| 2020-01-02       | 2021-02-22 |      14.400 |     321 |             14.400 |                 0.910 |     yes |
| 2021-02-23       | 2021-12-28 |      14.720 |     330 |             14.720 |                 0.618 |     yes |
| 2021-12-29       | 2022-12-31 |      15.370 |     463 |             15.370 |                 0.931 |     yes |
| 2023-01-01       | 2023-12-31 |      17.340 |     527 |             17.340 |                 0.861 |     yes |
| 2024-01-01       | 2024-12-15 |      18.500 |     563 |             18.500 |                 0.824 |     yes |
| 2024-12-16       | 2025-10-01 |      18.150 |     588 |             18.150 |                 0.805 |     yes |

Every FLS-based AEWR period equals the most frequent wage offer in the Michigan cases. The FY2026 cases are the first filed under the new rule:

| effective_date   | skill_level   |   oews_file |   aca_adjusted |   cases_filed |   modal_wage_offer |   cases_at_rate_share |   cases_at_aca_adjusted_share |   tested | match      |
|:-----------------|:--------------|------------:|---------------:|--------------:|-------------------:|----------------------:|------------------------------:|---------:|:-----------|
| 2025-10-02       | I             |      13.780 |         12.460 |           405 |             13.780 |                 0.713 |                             0 |      yes | yes        |
| 2026-08-03       | I             |      14.450 |         13.060 |            10 |             14.450 |                 0.667 |                             0 |       no | not tested |
| 2025-10-02       | II            |      17.470 |         16.150 |           187 |             17.470 |                 0.600 |                             0 |      yes | yes        |
| 2026-08-03       | II            |      17.640 |         16.250 |             2 |             17.640 |                 0.500 |                             0 |       no | not tested |

Cases filed under the October 2025 rule offer exactly the OEWS rate most often, and no case offers the rate minus the H-2A housing adjustment, so the scenarios use the base OEWS rates (Q14). The August 2026 rates have too few filed cases yet to be tested.

Scenario floors:

| scenario   | skill_level   |   floor_usd | from                                                            |
|:-----------|:--------------|------------:|:----------------------------------------------------------------|
| A          | I             |       18.15 | AEWR on 2025-07-01: 18.15                                       |
| A          | II            |       18.15 | AEWR on 2025-07-01: 18.15                                       |
| B          | I             |       14.45 | OEWS I on 2026-08-03: 14.45                                     |
| B          | II            |       17.64 | OEWS II on 2026-08-03: 17.64                                    |
| C          | I             |       15.00 | OEWS I on 2026-08-03: 14.45 | MI_MIN_WAGE on 2027-01-01: 15.00  |
| C          | II            |       17.64 | OEWS II on 2026-08-03: 17.64 | MI_MIN_WAGE on 2027-01-01: 15.00 |

State totals: 12.51 M worker-hours, 27.8% of them Skill I. Wage bill at the floor: A $227.08 M, B $209.60 M (-7.7%), C $211.51 M (-6.9%); actual offers $228.79 M.

Exposure ranking (largest change under C vs A; $ M):

| county         |   workers_certified |   bill_A |   bill_C |   change_C_vs_A |   change_C_vs_A_pct |   change_C_vs_A_share_of_labor_expense |   skill I share |
|:---------------|--------------------:|---------:|---------:|----------------:|--------------------:|---------------------------------------:|----------------:|
| OTTAWA         |               2,154 |   26.702 |   24.483 |          -2.220 |              -8.312 |                                 -0.019 |           0.378 |
| MONROE         |                 644 |   13.653 |   11.450 |          -2.203 |             -16.136 |                                 -0.099 |           0.916 |
| KENT           |               2,041 |   27.573 |   25.744 |          -1.828 |              -6.631 |                                 -0.024 |           0.263 |
| OCEANA         |               1,799 |   26.909 |   25.526 |          -1.383 |              -5.139 |                                 -0.057 |           0.160 |
| VAN BUREN      |                 912 |    9.584 |    8.420 |          -1.164 |             -12.148 |                                 -0.031 |           0.642 |
| BERRIEN        |               1,285 |   16.422 |   15.730 |          -0.692 |              -4.215 |                                 -0.015 |           0.097 |
| LENAWEE        |                 361 |    5.744 |    5.192 |          -0.551 |              -9.596 |                                 -0.018 |           0.467 |
| LEELANAU       |                 277 |    4.274 |    3.842 |          -0.432 |             -10.103 |                                 -0.026 |           0.501 |
| GRAND TRAVERSE |                 323 |    4.678 |    4.266 |          -0.412 |              -8.809 |                                 -0.035 |           0.412 |
| ST JOSEPH      |                 955 |    8.990 |    8.602 |          -0.388 |              -4.321 |                                 -0.015 |           0.104 |
| ALLEGAN        |                 529 |    8.037 |    7.653 |          -0.384 |              -4.778 |                                 -0.005 |           0.135 |
| NEWAYGO        |                 126 |    2.516 |    2.154 |          -0.362 |             -14.399 |                                 -0.014 |           0.797 |

**Interpretation.** The new rule *lowers* the wage floor for Michigan H-2A employers, because the OEWS rates are below the old FLS-based AEWR. The saving is largest where jobs are entry-level. Because A is a single rate for both skill levels, a county's percent change is fixed by its Skill I share of hours (correlation -1.00 across counties): the ranking in dollars is driven by size, the ranking in percent by the skill mix. Michigan's minimum wage (C) raises the Skill I floor and claws back part of that saving. In practice many employers offer more than the floor (the offered bill is above A), so the realised change depends on whether offers follow the floor down.

![Figure 5. Fall in the H-2A wage bill at the floor, scenario C vs A, base crop year hours; gray = no H-2A hours.](../figures/fig5_map_exposure.png)

*Figure 5. Fall in the H-2A wage bill at the floor, scenario C vs A, base crop year hours; gray = no H-2A hours.*

### 4.6 County archetypes

Choosing k (mean silhouette; ARI = agreement between k-means and Ward):

|   k |   silhouette_kmeans |   silhouette_ward |   ari_kmeans_vs_ward |   smallest_cluster |   eligible |   chosen |
|----:|--------------------:|------------------:|---------------------:|-------------------:|-----------:|---------:|
|   2 |               0.264 |             0.228 |                0.763 |                 27 |         no |       no |
|   3 |               0.301 |             0.271 |                0.793 |                 11 |        yes |       no |
|   4 |               0.316 |             0.300 |                0.720 |                  7 |        yes |       no |
|   5 |               0.339 |             0.318 |                0.872 |                  2 |        yes |      yes |
|   6 |               0.333 |             0.314 |                0.874 |                  2 |        yes |       no |
|   7 |               0.338 |             0.330 |                0.585 |                  2 |        yes |       no |
|   8 |               0.329 |             0.301 |                0.546 |                  2 |        yes |       no |

k = 5 is chosen (silhouette 0.339, ARI with Ward 0.872; 78 of 81 counties fall in the same group under both methods). A silhouette of this size means the archetypes are real but overlapping: counties sit on a continuum and the archetypes summarise it.

![Figure 6. Mean silhouette by number of archetypes.](../figures/fig7_k_selection.png)

*Figure 6. Mean silhouette by number of archetypes.*

Archetype centroids (z-scores; the names are generated from these):

|   archetype |   share fresh fruit |   share processed fruit |   share fresh veg |   share processed veg |   share nursery hort |   share field crop |   share forage pasture |   log fruit veg acres |   log h2a workers |   gap asinh |
|------------:|--------------------:|------------------------:|------------------:|----------------------:|---------------------:|-------------------:|-----------------------:|----------------------:|------------------:|------------:|
|           1 |               -0.30 |                   -0.25 |             -0.04 |                  0.01 |                -0.26 |               0.77 |                  -0.66 |                  0.43 |              0.17 |       -0.11 |
|           2 |                2.66 |                    1.94 |              0.14 |                 -0.08 |                -0.18 |              -0.23 |                  -0.37 |                  1.09 |              1.25 |       -0.48 |
|           3 |                0.28 |                    0.78 |              4.76 |                  3.87 |                 0.25 |              -0.57 |                  -0.39 |                  1.06 |              1.13 |        0.59 |
|           4 |                0.06 |                    0.04 |             -0.09 |                  0.90 |                 4.23 |              -0.70 |                   0.32 |                 -0.13 |              0.29 |        0.46 |
|           5 |               -0.38 |                   -0.27 |             -0.35 |                 -0.45 |                -0.20 |              -1.05 |                   1.21 |                 -1.13 |             -0.83 |        0.21 |

Archetype profile (H-2A and acres: means over the cluster window; exposure: base crop year):

|   archetype | name                                                                |   counties | largest_counties                                   |   share of MI H-2A |   counties using H-2A |   fruit & veg share of acres |   workers per 1,000 F&V acres |   persistent-gap counties |   C vs A ($ M) |   C vs A (%) |   Skill I share of hours |
|------------:|:--------------------------------------------------------------------|-----------:|:---------------------------------------------------|-------------------:|----------------------:|-----------------------------:|------------------------------:|--------------------------:|---------------:|-------------:|-------------------------:|
|           1 | high field crops                                                    |         42 | Ottawa, St Joseph, Monroe, Allegan, Lenawee        |              0.448 |                    34 |                        0.017 |                        72.094 |                         5 |         -8.529 |       -7.469 |                    0.320 |
|           2 | high fresh fruit, high processed fruit, high H-2A workers           |          8 | Kent, Berrien, Van Buren, Grand Traverse, Leelanau |              0.376 |                     8 |                        0.143 |                       106.868 |                         1 |         -4.908 |       -7.411 |                    0.316 |
|           3 | high fresh vegetables, high processed vegetables, high H-2A workers |          2 | Oceana, Kalkaska                                   |              0.120 |                     2 |                        0.337 |                        95.539 |                         0 |         -1.413 |       -5.049 |                    0.154 |
|           4 | high nursery, high processed vegetables                             |          4 | Missaukee, Manistee, Luce, Wexford                 |              0.037 |                     4 |                        0.037 |                       184.816 |                         0 |         -0.346 |       -2.899 |                    0.006 |
|           5 | high forage/pasture, low fruit & veg acres, low field crops         |         25 | Emmet, Charlevoix, Osceola, Cheboygan, Houghton    |              0.019 |                     9 |                        0.003 |                       211.727 |                         2 |         -0.340 |       -5.191 |                    0.164 |

![Figure 7. County archetypes (one panel each); hatched = no FSA acres, not clustered.](../figures/fig6_map_archetypes.png)

*Figure 7. County archetypes (one panel each); hatched = no FSA acres, not clustered.*

**Interpretation.**

- **Where the workers are:** archetype 1 (*high field crops*, 42 counties) holds 44.8% of Michigan's H-2A workers; its largest users are Ottawa, St Joseph, Monroe, Allegan, Lenawee.
- **Intensity:** archetype 5 (*high forage/pasture, low fruit & veg acres, low field crops*) uses the most H-2A workers per 1,000 fruit and vegetable acres (212), so its H-2A use is the least tied to fruit and vegetable acreage.
- **Reliance gap:** archetype 1 contains 5 of the 8 persistent-gap counties (nnls_loyo).
- **Exposure:** the wage-bill change under C vs A ranges from -7.5% (archetype 1, Skill I share 32.0%) to -2.9% (archetype 4, Skill I share 0.6%); across archetypes the Skill I share and the percent change have Spearman -1.00: more entry-level hours, larger fall.
- **Boundary counties:** Berrien, Grand Traverse, Kent have the lowest silhouettes and sit between archetypes.

### 4.7 Limitations

- One state, about 80 counties per year: models must stay small; results are county aggregates and say nothing about individual employers.
- Certified workers are positions approved by DOL, not workers who arrived; the target is demand as declared by employers.
- Crop year 2026 is truncated and its FSA acres are early-season (3.3); FY2026 has no addenda.
- The reliance-gap sign test treats years as independent; NASS Census values are constant within each Census period.
- The wage-bill scenarios assume every certified hour at the floor; they isolate the rule, not the realised payroll.
- The archetypes describe a continuum (silhouette in 4.6); a county near the boundary of two archetypes should be read with both.

### 4.8 Reproducing this report

```bash
uv sync --all-groups
uv run python -m h2a_exposure.data.verify
# pipeline: see README (harmonize -> geocode -> county_year -> features -> panel -> models -> scenarios)
uv run python -m h2a_exposure.cluster.archetypes  # archetypes
uv run python -m h2a_exposure.viz.figures         # figures and maps
uv run python notebooks/build_notebooks.py <NN>   # notebooks 01-12 with outputs
uv run python -m h2a_exposure.report.build        # this report
```
