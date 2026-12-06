# H-2A + NASS integration – review of the combined notebook and next steps (Oct 2026)

## Done so far
- H-2A: all main files FY2015-FY2026 (203,346 rows x 207 cols, all states) and Addendum A FY2020-FY2026 (311,058 rows x 12 cols) loaded in memory. No Michigan filter, dedupe, join or saved output yet.
- NASS: 5 CSVs saved to Drive (Census county 77,336 rows; Survey state 4,282; Survey county field crops 5,339; Census ZIP 78,490; county->district crosswalk 83 rows). Spec crops confirmed: Census county (63-82 of 83 counties per crop per year), state-level annual series; no annual county/district data.

## Issues found
1. File catalog treats Addendum B/C files as Addendum A (kept the right file only because of sort order) -> match Addendum A explicitly.
2. FY2025 Addendum A has 2,313 rows vs 43-65k in other years -> crop detail for FY2025 is effectively missing (new-form file only?). Look for another FY2025 Addendum A file.
3. Schema break at FY2020: 60-64 columns before, 140-141 after; 183 of 205 columns not in every year -> explicit field map needed (workers certified, county/state, dates, wage, crop, master/sub).
4. Addendum A: PER values differ by year ("Hour" vs "HR"); WORK_STATE only in new-form files.
5. MIN_FY=2015 still loads FY2015-18 (not needed; window decided FY2019-FY2026).
6. NASS intro markdown in the notebook is the old version (Census 2012, FY2015+, FLS) - code uses 2017/2022, FY2019+.
7. NASS census_county has many variety/organic/practice variants per crop -> filter class ALL CLASSES / ALL PRODUCTION PRACTICES / ALL UTILIZATION PRACTICES or acres double-count.
8. Crop presence is broad (63-82 counties) -> use intensity (acres/share), not presence. Only TOMATOES has county SALES; apples/blueberries/cucumbers/squash/asparagus have acreage only -> estimate value = county acres x state yield x state price.
9. survey_state: tomatoes only 2018 (drop as annual series); rows carry load_time (revisions) -> keep latest per key. survey_county has 'OTHER (COMBINED) COUNTIES' rows.
10. Time key: H-2A fiscal year (Oct-Sep) vs NASS calendar crop year -> use calendar year of employment start for the join.
11. Multi-worksite cases (Addendum B worksite) and cases with MI employer but non-MI worksite need a rule.
12. Notebook title says "wage impact"; spec question is county/crop labor dependency (wage is a feature + AEWR indicator).

## Next steps
1. Housekeeping: MIN_FY=2019; Addendum A-only catalog; update markdown; save Michigan subset to Drive.
2. Print FY2020/2025/2026 main column lists; build canonical field map (old <=FY2019 vs new FY2020+).
3. Filter Michigan (WORKSITE_STATE, flag employer-state mismatches) and certified cases; dedupe to master record (PRIMARY/SUB in old files, first row in new).
4. County name -> FIPS using the saved 83-county crosswalk + aliases (St./Saint, County suffix, case); report unmatched rate.
5. Join Addendum A (FY2020+); build crop crosswalk (free text -> spec crops / crop group / general); never sum workers across crop rows.
6. Aggregate to county x crop-year: certified workers, cases/job orders, avg hourly wage; add pre/post Oct-2025 flag; FY2026 partial.
7. NASS features: acres by spec crop and group per county (2017 for FY2019-21, 2022 for FY2022+), farms, ag land, hired labor; state annual yield/price/production; estimated crop value.
8. Join on county FIPS + census period (+ state-year series); define target (workers per farm/acre), select H-2A-heavy counties, EDA.
