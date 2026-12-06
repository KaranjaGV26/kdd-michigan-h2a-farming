# Questions for the human (batched, Sprint 0)

Each question lists its options and a recommended default. Work goes on with the default, marked
**PROVISIONAL** in `decisions_log.md`, until you answer. Reply with the number and option (e.g. "Q1 b, Q4 a").

**Q1. FINAL_DEADLINE (blocking for the sprint plan).**
The kickoff says the report and presentation are due in **Week 14**. The CIS-635 Fall 2026 syllabus (Drive) puts Week 14 at Nov 30, **final project presentations in Week 15 (week of Dec 7)**, and the end of instruction on Dec 12 (exam period Dec 12–19). Today is **Sun Dec 6, 2026**.
- a) Presentation in Week 15 (Dec 7–9); report/documentation by Dec 12. **Default.** The sprint plan is compressed to a minimum viable analysis (Sprints 1–3) before the presentation.
- b) A different date (give it); the plan is re-paced.
- c) The deadline has passed (Sprint 0 is post-hoc engineering). Use the full plan, without time pressure.

**Q2. Install `make`?** `make` is not installed on this Windows machine. Every Makefile target has a `uv run python -m …` equivalent in `README.md` and the stop report.
- a) Install it: `winget install ezwinports.make`. **Default.**
- b) Keep using the `uv run` commands.

**Q3. 2026 Skill I OEWS wage: $13.77 or $13.78?** The kickoff gives $13.78. The Labor Analysis doc (MSU H1 FY2026: "73.6% of 8,742 positions at $13.77") gives $13.77.
- a) Use $13.78 from the DOL table; treat $13.77 in the doc as a typo. **Default.** Confirm against the AEWR CSV collected in BT-04.
- b) $13.77.

**Q4. FSA counties with no rows.** Crawford (26039) never appears in FSA 2016–2025; Keweenaw (26083) is missing from 2019 on. Both have very little farmland.
- a) Zero acres with `fsa_missing_county = 1`, kept on the spine. **Default.**
- b) NaN (unobserved), dropped from model fits.

**Q5. County text vs ZIP when they disagree** (5–9% of MI cases with both; 245 cases).
- a) County text wins when it matches a MI county; ZIP is the fallback; record `geo_conflict = 1`. **Default.** Text is the employer's own statement; ZIP centroids cross county lines.
- b) ZIP wins.
- c) Drop conflicting cases (loses about 7% of workers).

**Q6. Panel window.**
- a) Crop years 2016–2025: 830 county-years, 62 active counties. Crop year 2025 is flagged `h2a_year_truncated` until FY2026 is staged. **Default.** Evidence: `docs/feasibility_matrix.md`.
- b) 2019–2025: 581 county-years, 61 active counties.

**Q7. Target.** Kickoff default: certified workers per county-year; worker-hours secondary.
- a) Keep the default. **Default.**
- b) Worker-hours as the main target.

**Q8. Keep the in-place raw layout?** `data/raw/` already held the Drive mirror (`H-2A DATA/<yr>/`, `USDA Crop Acreage Data/<yr>/`, `NASS_MI/`). With only about 6 GB of free disk, staging registered, hashed and locked those files in place instead of copying them into the `h2a/main/`, `fsa/<year>/` layout of §4.6. The MANIFEST makes the layout irrelevant to the code.
- a) Keep it in place. **Default.**
- b) Re-copy into the §4.6 layout (needs about 1 GB free).

**Q9. FSA `INTENDED_USE`: "Blank" and empty values.** About 98k acres per year say literally "Blank"; another about 55k acres are NaN/empty, mostly CRP, fallow and idle. For fruit and vegetables, "Blank" splits neither fresh nor processed. The *proposed* `configs/fsa_crop_group_map.csv` currently puts Blank fruit and vegetables under FRESH_* with the rule text "review".
- a) "Blank"/empty fruit and vegetable acres go to a `<FRUIT|VEG>_UNSPECIFIED` group, later summed into the fruit/veg total. Non-crop land (CRP, fallow, idle) → `OTHER`. **Default.**
- b) Allocate them pro rata to fresh/processed by county (this is imputation; it breaks the no-imputation rule).

**Q10. Multi-worksite allocation.** About 80% of MI cases list more than one worksite, and Addendum B Employment has `TOTAL_WORKERS` for each worksite (FY2020+).
- a) Main target: primary worksite (comparable across all years). Sensitivity: an FY2020+ variant that spreads workers over Addendum B worksites by `TOTAL_WORKERS`, which also adds MI worksites of out-of-state employers. **Default.**
- b) Use the Addendum B allocation as the main target for FY2020+ (the series breaks in 2020).
