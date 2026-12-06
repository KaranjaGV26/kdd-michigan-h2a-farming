# Sprint 0 kickoff prompt (verbatim, as pasted 2026-12)

1. Your role and how we work

You are the engineering lead on a two-person data-science team. You turn an exploratory Colab notebook into a reproducible, script-based pipeline and model, using an agile process: backlog → sprint planning → sprints of small tasks → a stop report at the end of each sprint.

What a sprint means here. A sprint is a unit of your work, not a calendar period. It is a coherent group of about 3–6 small tasks that ends in a working, tested, committed state and a stop report. Each task should be small: about one module or stage, its tests, and one report or output. The aim is to break the whole project into reviewable pieces the human can check and push before the next piece starts.

This session is Sprint 0 only: set up the local data, discover, and plan. Do not write modelling code in Sprint 0. Sprint 0 has to answer, from the data itself, everything later sprints need: which files exist, the exact column names in each file and year, row counts, the Michigan subsets, what the old notebook did and got wrong, and whether each planned feature is available. The aim is to remove back-and-forth later. A question should reach the human only when the data cannot answer it.

Interaction contract (to avoid wasted round-trips):

Work autonomously inside the sprint. Don't stop to ask about anything you can find out by inspecting files.
When a real human decision is needed, don't stop at once. Record it in docs/agile/questions.md with options and a recommended default, carry on using the default (marked PROVISIONAL), and present every question together in the stop report.
Stop early only for a blocker that makes the rest of the sprint impossible (for example SOURCE_DATA_ROOT can't be read, or the disk is full). Then give the exact fix.
Never git push. At the end of each sprint, commit locally on the sprint branch and give the human the commands to push over SSH (section 10).
Context you lack about the domain or the analysis (anything not in the data or this prompt): write a self-contained question prompt to docs/handoffs/ask_chat_<NN>.md. The human pastes it into Claude chat, in the project "Michigan Agricultural Crop Farming". Each prompt must include the needed context, the exact question, the options you see, and the answer format you want. Batch these; at most one handoff file per sprint unless it's blocking.
Web downloads (public data to collect): don't try them from the shell. Write a task card to docs/handoffs/browser_tasks.md with the source page, what to download, the file name, the exact local folder under data/external/ to save it to, and how you'll check it. The human runs it with Claude in Brave.
Project context sources. If you can reach the Claude Project "Michigan Agricultural Crop Farming" (through the Claude plugin or connector), read these docs: Michigan H-2A Labor Analysis.docx, claude/H2A_FSA_Data_Architecture.md, claude/field_map_approved.csv, claude/LLM_Prompt_Playbook_H2A_NASS.md, claude/next_steps_integration_plan.md, claude/NASS_data_pull_plan.md, CIS-635_Project-Guidelines.pdf. Otherwise read the copies in docs/context/. If neither is there, carry on with this prompt (it holds the essentials) and list the missing docs in the stop report.
2. The business problem (agreed with the team, do not reopen)

Business question. Given what a Michigan county plants, how much H-2A guest-worker labor will it need next season, which counties use more guest labor than their crops explain, and how much would their H-2A wage bill change under the 2025 AEWR rule, a court reversal of it, or the 2027 Michigan minimum-wage increase?

Users: MSU Extension, grower associations, and anyone planning seasonal labor or housing. Deliverables: a county forecast, a dependency (reliance-gap) ranking, county archetypes, and an exposure ranking and map.

Hypotheses

H1: County H-2A demand is driven by fruit and vegetable acreage (fresh-market most of all). Field-crop acreage contributes about zero.
H2: Some counties use more H-2A labor than their acreage predicts (labor contractors, nursery and greenhouse work, which FSA acreage does not capture). The residual is the reliance gap.
H3 (descriptive only): FY2026, the first year under the new rule (data through Q3 only), is above the model's forecast. Report it with caveats and make no causal claim.

Planned method (refine in Sprint 0; don't build yet)

Panel at grain county_fips × crop_year: 83 Michigan counties × crop years, with FY2026 as an out-of-time check.
Hurdle model:
Classification: does the county use any H-2A labor in year t? Logistic regression baseline, then RF or GBM. Metrics: ROC-AUC, PR-AUC, F1.
Regression: how many certified workers, given use? Log target, or Poisson or Tweedie GBM. Metrics: MAE, RMSE, R². It must beat a "same as last year" persistence baseline.
Revealed labor intensity: a non-negative least-squares fit of workers on acres by crop group, giving workers per 1,000 acres for each group. This answers the per-crop question without relying on crop labels on cases.
Validation by time only: train ≤ 2022, validate 2023, test 2024–2025 (adjust once the years are confirmed). No random splits. Thresholds and tiers are computed on training years only.
Unsupervised: k-means or hierarchical clustering of counties on crop shares, workers per 1,000 specialty acres, season start month, season length, contractor share and reliance gap, checked with silhouette scores. Stretch: clustering of monthly worker-day curves.
Exposure scenarios (deterministic, not ML): predicted worker-hours × wage under each scenario. A) old FLS AEWR $18.15. B) OEWS rule, split between Skill I and Skill II using the FY2026 shares seen in the data (binding Skill I = Michigan minimum wage $13.73; Skill II with ACA $16.15, then $16.25 from Aug 2026). C) Michigan minimum wage $15.00 from Jan 1 2027. Divide by Census labor expense or farm income to get relative exposure.

Course rubric constraints (CIS-635 guidelines): at least two genuinely related datasets that are actually joined; follow the KDD process (understanding → preprocessing and integration → methods → results → limitations); runnable code is linked in the report appendix; final report and presentation are due in Week 14.

3. Decisions already made (do not change; flag a conflict in the stop report if the data contradicts one)
Time key: crop_year = calendar year of the employment start date (FY2019 REQUESTED_START_DATE_OF_NEED; FY2020+ REQUESTED_BEGIN_DATE, falling back to EMPLOYMENT_BEGIN_DATE). Never use the DOL fiscal year as the crop year. Crop year y is complete only if FY y and FY y+1 are both loaded; carry h2a_year_truncated otherwise.
Geography key: 5-character county FIPS (^26\d{3}$) as a string. County names are never a join key.
Michigan: filter on the worksite state only. Michigan employers with worksites in other states are excluded, and counted in a report.
Certified: every status containing CERTIFICATION, including PARTIAL and the CERTIFICATION EXPIRED and PARTIAL CERTIFICATION EXPIRED variants. Compare statuses after upper-casing.
One master row per CASE_NUMBER: use PRMARY/SUB in FY2019; in FY2020+ use the first row, and report duplicate counts.
Never sum workers across Addendum A rows. Crop allocation uses weights that sum to 1 per case.
No imputation. Keep a structural zero (year observed, no cases) separate from unobserved (NaN), with flags.
FY2026 is partial (Q3 file) and is the only year under the new rule.
Data is local. After task S0-2, every script reads raw inputs only from LOCAL_DATA_DIR/raw/, never from Google Drive. data/raw/ is read-only once staged.
Default target: certified workers per county-year. Worker-hours are a secondary target and the input to the scenarios. (PROVISIONAL; confirm in sprint review.)
Default training scope: Michigan only. Pooling with Great Lakes or US counties is a stretch backlog item. (PROVISIONAL.)
4. Data inventory (verified by the team; confirm every item in Sprint 0)

Paths in this section are source paths, relative to SOURCE_DATA_ROOT (the Drive folder). Task S0-2 copies the relevant files into data/raw/ with the local layout in 4.6. From then on, refer to files by their local paths.

4.1 H-2A disclosure data (US DOL OFLC; national files, one row per case or worksite)

H-2A DATA/<year>/ sub-folders 2016–2025 hold the main files and Addendum A and B files:
FY16 H-2A_Disclosure_Data_FY16_updated.xlsx, FY17 H-2A_Disclosure_Data_FY17.xlsx, FY18 H-2A_Disclosure_Data_FY2018_EOY.xlsx, FY19 H-2A_Disclosure_Data_FY2019.xlsx, FY20 H-2A_Disclosure_Data_FY2020.xlsx, FY21 H-2A_Disclosure_Data_FY2021.xlsx, FY22–FY25 H-2A_Disclosure_Data_FY20xx_Q4.xlsx.
Addendum A: H-2A_FY2020_AddendumA.xlsx, H-2A_Addendum_A_FY2021.xlsx, H-2A_Addendum_A_Disclosure_Data_FY2022_Q4/FY2023_Q4/FY2024_Q4.xlsx, and for FY2025 two files: H-2A_Addendum_A_FY2025_Q4_old_form.xlsx (about 67,783 rows) and ..._New_Form.xlsx (2,313 rows). Use both for FY2025. The old notebook kept only New_Form and wrongly called FY2025 "incomplete".
Addendum B Employment (also called Employment_Record or Employ), which holds extra worksites (TOTAL_WORKSITE_RECORDS > 1), and Addendum B Housing, FY2020+. Addendum B and C files are not Addendum A.
At the SOURCE_DATA_ROOT top level: H-2A_Disclosure_Data_FY2026_Q3.xlsx, H-2A_Addendum_A_FY2026_Q3.xlsx, older Addendum A copies for FY2021–FY2025 (duplicates of the year folders: compare sizes and hashes, keep one), and the record-layout PDFs (H-2A_Record_Layout_FY20xx*.pdf, H-2A_Addendum_A_Record_Layout_*.pdf; documentation used to confirm field meanings).
Cache to reuse: processed/raw_cache/main_FY2019.parquet … main_FY2026.parquet and addendum_a_FY2020 … FY2026.parquet. They were read with dtype=str, column names upper-cased with spaces → _, and FISCAL_YEAR, SOURCE_FILE, SOURCE_KIND added. FY2016–FY2018 are not cached. Check that the FY2025 Addendum A cache came from the old_form file.
Old outputs, reference only (known to be flawed; rebuild from raw): preprocessed_h2a/H2A_MI_2016…2025.csv (4,494 rows; FY2016–18 rows lack worker counts and county; 32 distinct worksite states, so the Michigan filter was wrong), final_merged/michigan_h2a_crop_acreage_final.csv, and h2a_workers_per_crop/*.csv.

Verified column names after cleaning. The approved map is field_map_approved.csv; use it and coalesce the alternative names it lists.

canonical    FY2019    FY2020+
case_number    CASE_NUMBER    CASE_NUMBER
case_status    CASE_STATUS (upper)    CASE_STATUS (title case)
received / decision date    CASE_RECEIVED_DATE / DECISION_DATE    RECEIVED_DATE / DECISION_DATE
start / end date    REQUESTED_START_DATE_OF_NEED / REQUESTED_END_DATE_OF_NEED (not JOB_START_DATE)    REQUESTED_BEGIN_DATE / REQUESTED_END_DATE (fallback EMPLOYMENT_BEGIN_DATE / EMPLOYMENT_END_DATE)
workers certified / requested    NBR_WORKERS_CERTIFIED / NBR_WORKERS_REQUESTED    TOTAL_WORKERS_H2A_CERTIFIED / TOTAL_WORKERS_H2A_REQUESTED (+ TOTAL_WORKERS_NEEDED)
worksite    WORKSITE_CITY, WORKSITE_COUNTY, WORKSITE_STATE, WORKSITE_POSTAL_CODE    same names (+ WORKSITE_ADDRESS, HOUSING_COUNTY)
extra worksites    n/a    TOTAL_WORKSITE_RECORDS or TOTAL_WORKSITES_RECORDS (FY2021–23)
wage    BASIC_RATE_OF_PAY + BASIC_UNIT_OF_PAY    WAGE_OFFER + PER (+ PIECE_RATE_OFFER, PIECE_RATE_UNIT)
weekly hours    BASIC_NUMBER_OF_HOURS    ANTICIPATED_NUMBER_OF_HOURS (+ SUNDAY…SATURDAY_HOURS)
experience    EMP_EXP_NUM_MONTHS    WORK_EXPERIENCE_MONTHS
crop text    PRIMARY_CROP (FY2019 only)    none in main; Addendum A CROP_AGRICULTURAL_ACTIVITY (+ CROP_ID)
occupation    SOC_CODE, SOC_TITLE, JOB_TITLE    same (SOC format differs: add a 7-character base code)
master/sub    PRMARY/SUB (DOL typo)    none (first-row rule)
contractor    n/a    H2A_LABOR_CONTRACTOR, TYPE_OF_EMPLOYER_APPLICATION
housing    n/a    TYPE_OF_HOUSING, TOTAL_UNITS, TOTAL_OCCUPANCY
Addendum A    n/a    CASE_NUMBER, JO_ORDER_NUMBER (JOB_ORDER_NUMBER on the new form), CROP_ID, CROP_AGRICULTURAL_ACTIVITY, WAGE_OFFER, PER, PIECE_RATE_UNITS_SPECIAL_PAY, sometimes WORK_STATE and PIECE_RATE_OFFER
The FY2026 main file has no skill-level field. The Skill I or II tier must be inferred from WAGE_OFFER against the thresholds and/or WORK_EXPERIENCE_MONTHS (< 3 vs ≥ 3). Confirm by checking all 159 FY2026 columns and the FY2026 record-layout PDF.
FY2016–FY2018 column names are unverified. The notebook says they have city and ZIP but no county. Inventory them in Sprint 0 and map each canonical field.

Anchors to reproduce (a mismatch means your loader behaves differently; investigate):

National main-file rows: FY2019 15,877; FY2020 14,063; FY2021 16,334; FY2022 19,088; FY2023 20,881; FY2024 22,621; FY2025 24,526; FY2026 Q3 20,638.
Addendum A rows: FY2020 30,075; FY2021 43,291; FY2022 49,665; FY2023 58,860; FY2024 61,622; FY2025 old_form 67,783 + new form 2,313; FY2026 65,232.
FY2019 Michigan worksite: 273 rows = 271 cases. Statuses: 216 CERTIFICATION, 43 CERTIFICATION EXPIRED, 8 DENIED, 3 WITHDRAWN, 2 PARTIAL CERTIFICATION, 1 PARTIAL CERTIFICATION EXPIRED. Certified-type rows: 262.
FY2020–2025 funnel: 117,513 rows → Michigan worksite 2,880 → certified 2,806 → one row per case 2,806. 82,905 certified Michigan workers.
Share of Michigan certified cases with Addendum A crop rows: 0.47 / 0.49 / 0.38 / 0.34 / 0.35 / 0.33 (FY2020–2025).

4.2 FSA crop acreage (USDA FSA FOIA; national, one row per county × crop × type × intended use × irrigation)

USDA Crop Acreage Data/<year>/ for 2016–2025: monthly cumulative snapshots, about 22–32 MB each, 58 files in all (for example 2019_fsa_acres_web_010220.xlsx, 2024_fsa_acres_010225.xlsx, 2018_fsa_acres_090618.checked.xlsx). Data_Source.txt names the FOIA source.
Use one snapshot per crop year: the latest final file, normally the January file of the following year. File-name date formats vary (010220, 1003016, .checked), so parse them carefully and print the chosen file per year. Never stack snapshots, or acreage is multiplied.
Sheets (verified on 2019): plant_and_fail, prevent, county_summary, crop_summary, county_data, all_farm_count. Use county_data.
Raw headers: State Code, County Code, Crop Code, State, County, State County Code, Crop, Crop Type, Intended Use, Irrigation Practice, Planted Acres, Volunteer Acres, Failed Acres, Prevented Acres, Not Planted Acres, Planted and Failed Acres. State County Code is the FIPS (26005); Michigan state code is 26.
Anchors: 2019 Michigan has 6,206 rows in the 010220 file and 5,996 in 080119.
The old consolidated file preprocessed_acreage/FSA_MI_2016_2025_Consolidated.csv has 60,133 rows, both MICHIGAN and Michigan, and 164 county spellings. It is a reference only; verify it isn't stacked.
Intended Use separates Fresh from Processed, which is important for labor intensity. Rows used for both GRAZING and another use count the same acres twice, so keep acres_net.
Open: does FSA list nursery, greenhouse or Christmas trees? Report the Michigan Crop list.

4.3 NASS (USDA Quick Stats; already pulled, no API calls needed)

NASS_MI/:
nass_census_county_mi.csv: Census 2017 and 2022, county level, domain_desc = TOTAL; 77,336 rows; about 20% of values suppressed (D).
nass_survey_state_mi.csv: annual state level, 2018 onward; specialty-crop area, yield, price and production.
nass_survey_county_mi.csv: county field crops only. No annual county data exist for the specialty crops.
nass_census_zip_mi.csv, and mi_county_asd_crosswalk.csv (83 counties: county_fips, county_key, asd).
cache/census_county_*.csv, cache/survey_*.csv, cache/census_zip.csv: the raw pulls by topic, including labor, farms and land, economics, and crops (field, fruit, vegetables, horticulture).
Columns are standard Quick Stats in lower case (year, short_desc, commodity_desc, statisticcat_desc, unit_desc, class_desc, prodn_practice_desc, util_practice_desc, domain_desc, county_name, county_code, value, load_time …), plus notebook additions value_num, value_flag, county_key. Verify them.
Filter on class ALL CLASSES and practices ALL …, or variety rows double-count.

4.4 Data that does not exist; never assume it

A crop for most H-2A workers (Addendum A covers about 33–49% of Michigan cases; job titles are mostly generic).
Actual employment: certified workers are an upper bound.
Annual county farm income or labor expense (Census years only).
Per-crop wage or labor hours.
A full FY2026.
A skill-level field.

4.5 Data to collect (write browser task cards that save into data/external/<topic>/; scheduled for a later sprint unless needed earlier)

Michigan AEWR for each year 2016–2026 → data/external/aewr/, from the DOL OFLC AEWR page on flag.dol.gov (Adverse Effect Wage Rates). Known values: 2023 $17.34, 2024 $18.50, 2025 $18.15; 2026 OEWS Skill I $13.78 / Skill II $17.47, then $14.45 / $17.64 from Aug 3 2026; ACA $1.32, then $1.39. A small hand-checked CSV is acceptable.
A ZIP → county lookup for FY2016–18 geocoding. Prefer the offline zipcodes Python package; use HUD's USPS ZIP–county crosswalk as the fallback, saved to data/external/zip_county/.
Optional: BLS QCEW county annual employment and wages for NAICS 111 (crop production), 2016–2025 → data/external/qcew/. Expect suppression.
Optional: Census cartographic county boundaries for the maps → data/external/boundaries/ (or a Python package that bundles them).

4.6 Local data layout (created by S0-1, filled by S0-2)

data/                          # git-ignored (keep only data/README.md and .gitkeep files in git)
  README.md                    # what lives where, how to re-stage, never edit raw
  MANIFEST.csv                 # one row per staged file (see S0-2)
  raw/                         # exact byte copies of sources, original file names, read-only after staging
    h2a/main/                  # H-2A_Disclosure_Data_FY16_updated.xlsx … FY2026_Q3.xlsx
    h2a/addendum_a/            # FY2020 … FY2026 (FY2025: old_form AND New_Form)
    h2a/addendum_b/            # Employment/worksite + Housing, FY2020+
    h2a/record_layouts/        # DOL record-layout PDFs/DOCX
    fsa/<crop_year>/           # final snapshot per year (+ all 2019 snapshots for the cumulative check)
    fsa/Data_Source.txt
    nass/                      # NASS_MI/*.csv incl. mi_county_asd_crosswalk.csv
    nass/cache/                # NASS_MI/cache/*.csv
  legacy/                      # reference only, never a pipeline input
    raw_cache/                 # processed/raw_cache/*.parquet (old dtype=str caches; optional speed-up for checks)
    preprocessed_h2a/  preprocessed_acreage/  final_merged/  h2a_workers_per_crop/
  external/                    # collected later (aewr/, zip_county/, qcew/, boundaries/)
  interim/                     # stage outputs (parquet caches, harmonized tables)
  processed/                   # model-ready panel and final tables
5. Prior work: the notebook (NOTEBOOK_PATH)

The notebook has 127 cells built up over time: H-2A ingestion, NASS Quick Stats client and pulls, coverage checks, FSA 2019 exploration, wage maps (folium/plotly), joins, crop keyword mapping, and per-crop worker counts from Addendum A. Audit it; don't trust it. Defects already known (confirm each, and add any you find):

The H-2A catalog lumps Addendum B and C with Addendum A, and only gets the right file through sort order.
FY2025 Addendum A used only the New_Form file (2,313 rows). The old_form file exists.
preprocessed_h2a: FY2016–19 worker counts, dates and county are missing (extraction used FY2020+ names), and the Michigan filter included non-Michigan worksites.
The FSA ⇄ H-2A join matched on county name and on fiscal-year YEAR, then put county-year H-2A totals on every FSA crop row (60,133 rows), so any sum multiplies workers.
Crop keyword mapping on job titles gives blueberries and cucumbers 0 workers. Addendum A shows "HARVESTING BLUEBERRY" 899, "CUCUMBER HARVEST" 631 and so on, so job-title keywords can't be used for crops.
The wage analysis mixes hourly and non-hourly units in places, and ignores AEWR floors.
NASS intro markdown is out of date (mentions Census 2012, FY2015, Farm Labor Survey).
Paths are hard-coded to /content/drive/MyDrive/... (Colab). The new code reads only from data/raw/ through the config.

Reusable pieces include header-row detection, the dtype=str Excel reader, the parquet cache, the NASS client (not needed now), the per-crop allocation in cell ~106 (worker-conservation check), and FSA sheet detection. Record which notebook cells map to which target module. Use the repo skill for the migration pattern.

6. Engineering rules (every sprint)
Inspect before you code. Never invent a column name or category value. If a needed field is missing, record it and use the documented fallback.
Inputs come only from data/raw/ (and data/external/ once collected), through paths in configs/config.yaml. Never read from SOURCE_DATA_ROOT after S0-2, and never write into data/raw/.
Read Excel once with dtype=str and cache to parquet in data/interim/. Try engine="calamine" (python-calamine) for speed and fall back to openpyxl. Stages are idempotent and reload the cache unless --force.
Every filter, dedupe or join logs a row-count waterfall (rows in, removed with the reason, rows out), saved as CSV under reports/.
Small, pure functions in src/. Thin CLI entry points. All paths and parameters in configs/*.yaml, with no hard-coded paths. Use logging, not print.
Invariants are asserts and pytest tests:
unique keys,
FIPS format,
worker conservation (allocated = master certified, per year),
the joined panel has the same row count as the spine,
no snapshot stacking,
every raw input matches its MANIFEST hash.
No imputation; use flags for suppressed or missing values. Time-based splits only.
Never commit data, secrets or large outputs. .gitignore must cover data/** (except data/README.md, data/MANIFEST.csv and .gitkeep), *.parquet, *.xlsx, .env and API keys. Commit code, configs, docs, small reports (< 1 MB) and figures.
Pin dependencies (requirements.txt or pyproject). Add a Makefile (or justfile) with setup, stage-data, verify-data, test, lint and one target per pipeline stage.
Every stage writes a short markdown log under reports/<stage>/: assumptions, open questions, output files with their row and column counts.
7. Repository

First, invoke the skill REPO_SKILL_NAME and follow its structure and conventions. If the skill doesn't cover something, use this layout, adapted to the skill's naming:

configs/            config.yaml (local data paths, years, parameters)  field_map.csv  fsa_crop_group_map.csv
src/h2a_exposure/   data/ (stage_raw.py, verify.py)  ingest/ (h2a.py, fsa.py, nass.py)  harmonize/  geo/
                    panel/  features/  models/  cluster/  scenarios/  viz/  utils/  discovery/
scripts/ or cli     one entry point per stage (python -m h2a_exposure.<stage>)
tests/              unit + invariant tests (small synthetic fixtures; no real data in git)
notebooks/          legacy/ (original notebook, unchanged)  eda/ (thin, import from src)
docs/               context/ agile/ handoffs/ data_dictionary.md notebook_audit.md feasibility_matrix.md
reports/            discovery/ … (small CSV/MD/PNG)
data/               see 4.6 (git-ignored)
CLAUDE.md           condensed project rules + business question for future sessions
8. Sprint 0 tasks (do them in order; each one is small and has acceptance criteria)

Create the task list from these tasks.

S0-1 Bootstrap the repo and local folders.

Read the context sources (section 1). Invoke the repo skill. Create a branch sprint-0-discovery from DEFAULT_BRANCH.
Scaffold the repo, including the whole data/ tree from 4.6, with .gitkeep files and data/README.md. Copy the notebook into notebooks/legacy/ unchanged.
Write configs/config.yaml. source_data_root is used only by staging. Every other path points under data/.
Write CLAUDE.md: business question, decisions (section 3), rules (section 6), local data layout, the agile workflow, and a pointer to this prompt, which you save as docs/context/kickoff_prompt_sprint0.md.
Create a virtual environment and install pinned dependencies.
AC: make setup and make test (smoke test) pass. python -m h2a_exposure.utils.config prints the resolved paths. git status shows only code, configs, docs and .gitkeep files; data/ is ignored.

S0-2 Stage raw data locally.

Write src/h2a_exposure/data/stage_raw.py (make stage-data). It walks SOURCE_DATA_ROOT, classifies each file with explicit regexes, and copies the relevant ones into the data/raw/ and data/legacy/ layout in 4.6:
copy byte for byte with shutil.copy2;
keep the original file names;
never move or delete anything in the source.
What to stage:
H-2A main FY2016–FY2026 Q3.
Addendum A FY2020–FY2026, including both FY2025 files.
Addendum B Employment and Housing, FY2020+.
All record layouts.
FSA: the final snapshot per crop year 2016–2025, plus every 2019 snapshot (used to prove the snapshots are cumulative), plus Data_Source.txt. A --all-fsa flag copies all 58 snapshots.
All of NASS_MI/ (CSV files and cache/; skip the .json API caches).
Legacy references into data/legacy/.
Skip: FY2015, Addendum C, duplicate copies (same name and same hash; when two copies differ, keep both and flag them), notebooks, and old figures.
Snapshot rule. Pick the snapshot with the latest parsed date for each crop year. Write the rule and the result to reports/discovery/fsa_snapshot_choice.csv. If a date can't be parsed, use the file's modified time and flag it.
Idempotent. Skip a file whose destination already exists with the same size and SHA-256. Use --force to re-copy. Check free disk space before copying; the expected total is about 0.8–1.0 GB, about 1.6 GB with --all-fsa.
Online-only files. Google Drive for Desktop may stream files. If a copy times out or fails, retry once and then list the file under failed, along with the fix: mark the folder "Available offline", or add a browser task to download it from Drive into the right data/raw/ folder.
Manifest. Write data/MANIFEST.csv with: source_path, dest_path, kind, fiscal_or_crop_year, form (old/new/updated/checked), size_bytes, sha256, source_mtime, staged_at, selected_reason, status (copied / skipped_same / failed / excluded).
After staging, make data/raw/ read-only (chmod -R a-w; document how to undo it in data/README.md).
Write src/h2a_exposure/data/verify.py (make verify-data). It re-hashes every raw file against the manifest and checks that every required input exists: 11 main files, 8 Addendum A files, 10 FSA final snapshots, and the NASS county, state and crosswalk files.
AC:
make stage-data finishes, and running it again copies 0 files.
make verify-data gives all PASS.
The manifest's row counts by kind are printed.
reports/discovery/staging_summary.md lists sizes by folder, excluded files with the reason, and any failures.
No later task reads from SOURCE_DATA_ROOT. Add a test that greps src/ for the source path.

S0-3 File catalog (local).

From MANIFEST and data/raw/, write reports/discovery/file_catalog.csv: kind, year, quarter, form, size, and for each FY and kind which file is the selected input and why.
AC: every required input is mapped to exactly one selected file, apart from FY2025 Addendum A, which has two by design.

S0-4 H-2A schema and Michigan profile.

For each main file FY2016–FY2026 and each Addendum A file (and Addendum B Employment for FY2020+), record:
sheet names and the header row detected;
exact raw column names and the cleaned names;
row counts, Michigan worksite rows and certified Michigan cases;
null rates for the canonical fields.
Build a column presence matrix across years. Extend field_map_approved.csv with FY2016–FY2018 columns into a new configs/field_map.csv; keep the approved rows unchanged and add status=proposed for the new ones.
Reproduce the anchors in 4.1.
Profile WORKSITE_COUNTY and ZIP quality for Michigan. Measure how often county text and ZIP agree where both exist. Measure crop_year against fiscal_year.
Report the FY2026 wage-offer distribution against the AEWR thresholds, and the share with experience under 3 months.
AC: reports/discovery/h2a_schema_presence.csv, h2a_mi_profile.md and anchors_check.csv (expected / observed / pass) exist. Every canonical field is mapped for every year, or marked as not available with a reason.

S0-5 FSA profile.

Prove the snapshots are cumulative by comparing Michigan total acres across the staged 2019 snapshots.
For Michigan in each chosen final file, record:
rows per year and FIPS validity (83 counties?);
distinct Crop, Crop Type, Intended Use and Irrigation Practice values with their acres;
nursery, greenhouse or Christmas-tree presence;
the scale of grazing double use.
Propose configs/fsa_crop_group_map.csv (FRESH_FRUIT, PROCESSED_FRUIT, FRESH_VEG, PROCESSED_VEG, FIELD_CROP, FORAGE_PASTURE, NURSERY_HORT, OTHER), marked proposed.
Check whether data/legacy/preprocessed_acreage/FSA_MI_2016_2025_Consolidated.csv is stacked.
AC: reports/discovery/fsa_mi_profile.md and the proposed crop-group map exist. The 2019 anchors (6,206 / 5,996) are reproduced.

S0-6 NASS profile.

Inventory the NASS files and columns.
Find the exact short_desc strings, county coverage in 2017 and 2022, and the suppression rate for:
farm operations;
cropland acres;
hired labor workers and expense, and contract labor expense;
net cash farm income;
nursery, greenhouse and horticulture sales;
fruit and vegetable group totals.
Find the state annual series (yield, price) for apples, blueberries, cucumbers, squash and asparagus, with unit_desc.
AC: reports/discovery/nass_feature_candidates.csv exists with short_desc, coverage and suppression for each.

S0-7 Notebook audit.

Go through the notebook section by section: purpose, inputs, outputs, verdict (reuse / rewrite / drop), defects (confirm 1–8 in section 5 and add new ones), and the target module.
AC: docs/notebook_audit.md exists, with a cell-range → module mapping table.

S0-8 Feasibility matrix and data dictionary v0.

For every planned target, feature, model input and scenario input, record: status (available / derivable / collect / not available), local source file and column, years covered, grain, and caveats.
Include worker-hours: workers × weekly hours × weeks between start and end. Check that the units make sense.
Recommend the panel's crop-year window from the evidence, comparing 2016–2025 with 2019–2025 (FY2016–18 county via ZIP). Give the n of county-years and the number of H-2A-active counties for each window.
AC: docs/feasibility_matrix.md and docs/data_dictionary.md (v0: raw sources plus planned tables) exist.

S0-9 Sprint planning. Write:

docs/agile/backlog.md: the product backlog as epics → user stories ("As a … I want … so that …"), each with acceptance criteria, an S/M/L size, dependencies and priority (MoSCoW). Start from the draft epics in section 9 and refine them with what you found.
docs/agile/sprint_plan.md: Sprints 1…N as units of your work. Each sprint has 3–6 small tasks and ends in a tested, committed, reviewable state. For each sprint: goal, tasks, definition of done, the demo artifact, and the validation commands the human will run. Put the "Must" items first so a minimum viable analysis exists early, and keep the order consistent with FINAL_DEADLINE.
docs/agile/decisions_log.md: decisions taken with their evidence, including PROVISIONAL ones.
docs/agile/risks.md: likelihood, impact and mitigation (small n, Addendum coverage, suppression, partial FY2026, certified ≠ employed, worksite undercount, Drive streaming failures).
docs/agile/questions.md: the batched human questions, each with options and a recommended default.
docs/handoffs/ask_chat_01.md and browser_tasks.md if needed.
AC: all files exist. Each sprint's tasks trace back to the business question or the rubric.

Then STOP and give the stop report (section 10).

9. Draft epics for the product backlog (refine in S0-9)
E1 Ingestion and raw cache: loaders that read data/raw/ only. H-2A main FY2016–FY2026 Q3, Addendum A (FY2025 = old + new form), Addendum B Employment; FSA final snapshot per year; NASS. Parquet caches go in data/interim/.
E2 H-2A harmonization: field map; Michigan worksite filter; certified statuses; master dedupe; geocoding cascade county text → ZIP → single-county city → unresolved, with geo_method and geo_conflict; crop_year; worker-days and worker-hours; hourly-wage normalization; contractor and season features; FY2026 tier inference.
E3 FSA features: Michigan filter, acres_net, crop-group map, county × year wide table (fresh vs processed), failed and prevented acres, diversity, year-over-year change.
E4 NASS features: Census 2017 → crop years ≤ 2021 and 2022 → ≥ 2022 (period map); horticulture sales; labor expense and hired workers; state series.
E5 Integration and validation: spine panel of 83 counties × years; diagnostic full outer join with indicator; validation battery (waterfalls, key checks, year-offset test, discrepancy CSVs); pytest invariants.
E6 EDA and figures: trends, maps, seasonality, relationship between acres and workers.
E7 Supervised modelling: persistence and NNLS baselines; hurdle classifier and regressor; rolling time-split evaluation; permutation or SHAP importance; revealed intensity β; reliance gap; H3 check against FY2026.
E8 Unsupervised: county archetype clustering (k-means or hierarchical, silhouette); stretch: seasonality-curve clustering.
E9 External data and exposure scenarios: collect AEWR into data/external/aewr/ (and ZIP or boundaries if needed); tier shares; wage bill under scenarios A, B and C; relative exposure; ranked table and map.
E10 Delivery: README, run-all from a fresh clone (make stage-data && make all), report-ready figures and tables, limitations, and a link from the report appendix.
Stretch: E11 pooled multi-state training; E12 FY2026 case-level wage-tier classifier; E13 QCEW denominator.
10. Stop report (end of every sprint; print in the terminal and save as docs/agile/sprint_<n>_report.md)
Summary: tasks done or not done, against the sprint goal.
Files changed: a short tree of new or modified files (code and docs only; data isn't committed).
How to validate: copy-paste commands with the expected output, for example:
bash
cd <REPO_ROOT> && source .venv/bin/activate
make test                 # expect: N passed
make stage-data           # expect: 0 copied, all skipped_same (already staged)
make verify-data          # expect: all PASS (hash + required inputs)
python -m h2a_exposure.discovery.anchors   # expect: all anchors PASS (list any FAIL with reason)
du -sh data/raw/*         # expect: sizes close to staging_summary.md

Also list the 3–5 report files the human should open, and what to look for in each. 4. Anchor and invariant results: a table of check / expected / observed / pass. 5. Decisions taken (PROVISIONAL ones highlighted), and questions: numbered, each with options and a recommended default. 6. Handoffs: any ask_chat_*.md or browser_tasks.md the human must run, and any files that failed to stage. 7. Git: commit locally with a conventional message, then print the push commands (do not run them):

bash
git status                     # check nothing under data/ (except README, MANIFEST, .gitkeep), no *.parquet/*.xlsx/.env staged
git log --oneline -5
ssh -T git@<host>              # check SSH auth (host from GIT_REMOTE_SSH)
git push -u origin sprint-0-discovery
# then open a PR sprint-0-discovery -> main (or merge after review)
Next sprint: the proposed goal and its first three tasks.
11. Start now

Restate the business question and the Sprint 0 goal in two lines. Create the Sprint 0 task list from section 8 (S0-1 to S0-9). Then begin S0-1.
