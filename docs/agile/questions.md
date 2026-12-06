# Questions for the human

Answer by number. Until an open question is answered, work uses its **default** and marks it PROVISIONAL in `decisions_log.md`.

## Answered (review of 2026-12-06)

| Q | Question | Answer | Decision |
|---|---|---|---|
| Q1 | Final deadline | **Presentation on Dec 7, 2026.** Report date not given (see Q1b) | D24 |
| Q2 | Install `make`? | **No: use the `uv run` commands** (the Makefile stays for anyone who has make) | D25 |
| Q4 | FSA counties with no rows (Crawford all years; Keweenaw 2019+) | **Unobserved (NaN) + `fsa_missing_county` flag**; not zero | D17 |
| Q6 | Panel window | **10 crop years, 2016–2025** | D14 |
| Q7 | Target | **Certified workers per county × crop year** | D15 |
| Q8 | Raw layout | **Keep the data in place**; no duplicate copy | D08 |
| Q10 | Multi-worksite / addenda | "**The addenda provide further H-2A information**": Addendum A (crop activities, wages, piece rates) and Addendum B (worksites with workers, housing) become FY2020+ enrichment features and the worksite-allocation sensitivity. The target stays on the primary worksite so the 2016–2025 series is comparable | D19, D27 |
| Q3 | 2026 Skill I wage | **Withdrawn (D34).** No web-sourced rate is used. The 2026 values stay as unverified config parameters until FY2026 data can check them | D34 |
| — | Data window | **Up to FY2025 for now.** FY2026 is deferred and BT-01 is no longer blocking | D26 |

## Open

**Q17. FY2026 anchor not hand-verified** (D47). `anchors.main_rows[2026] = 24259` was set from the file as loaded, not from an independent count (the other years were checked against the Sprint 0 profile). `data.verify` therefore only proves the file has not changed since staging.
- a) **Open the FY2026 xlsx once and confirm the row count (24,259 data rows) and the Michigan worksite count (614); then mark the anchor verified.** **Default:** keep it, flagged PROVISIONAL.
- b) Accept the load as the anchor.

**Q16. Reliance-gap headline model** (D46). After the FY2026 rerun (complete years 2016–2025) the two crop-only models agree on rank at Spearman 0.636 and on 5 persistent counties (Emmet, Kalamazoo, Kent, Monroe, St Joseph); NNLS alone flags Charlevoix, Oakland, Ottawa; GBM alone Benzie, Branch, Lapeer, Lenawee, Luce, Oceana.
- a) **nnls_loyo is the headline ranking (matches the plan and the H1 intensities); gbm_loco is the robustness check, and the report names the counties both flag.** **Default.**
- b) gbm_loco as the headline (uses Census crop sales, so it explains more of each county).
- c) Average the two ranks.

**Q13. Hand-check of the BT-04 rates** (D43). The file was extracted by code from the official documents, and the AEWR rows agree with the data, and since the FY2026 rerun the October 2025 OEWS rows do too (modal offer of cases filed under them, D48). The August 2026 OEWS rows (10 and 2 filed cases) and the minimum-wage rows still cannot be checked against the H-2A data.
- a) **Open `data/external/aewr/sources/` and tick the 7 OEWS / minimum-wage rows against the PDFs and workbook; then replace `auto:rate_sources` with your initials (add a `checked_by` override in the extractor or note it in this file).** **Default:** keep `auto:rate_sources` until then.
- b) Accept the code extraction as the check.

**Q14. Scenario B/C for H-2A workers with employer housing: base OEWS rates or the housing-adjusted ones?** Evidence (D48): of 592 MI certified cases filed under the October 2025 rows, 0 offer the adjusted rate; 71% (Skill I) and 60% (Skill II) offer the base rate. This supports a). The rule lets employers pay H-2A workers who get free housing the OEWS rate minus the adjustment (Michigan, from 2026-08-03: Skill I 14.45 − 1.39, Skill II 17.64 − 1.39; values in `aewr_mi.csv`).
- a) **Base rates (what U.S. workers must be offered; the current config).** **Default.**
- b) Adjusted rates for H-2A workers (bigger fall vs A; Skill I would then sit below the Michigan minimum wage, which C lifts).
- c) Report both (adds B_adj and C_adj).

**Q15. Remove `h2a.wage_thresholds` from the config?** All 8 values equal the official documents (D44); only notebook 02 uses one.
- a) **Yes: notebook 02 reads `aewr_mi.csv` instead.** **Default** (not applied without your OK).
- b) Keep.

**Q11. Which 2026 OEWS rate is scenario B?** The 2026 table was updated on 2026-08-03.
- a) **The rate in force on 2026-08-03 (the latest).** **Default** (`scenarios.definitions.B`).
- b) The rate in force on 2026-01-01.

**Q12. Scenario wage bill basis** (D40).
- a) **Every certified hour paid at the scenario floor (isolates the rule).** **Default.**
- b) max(actual 2024 offer, scenario floor) per case (includes offers above the floor; scenario A then nearly equals the offered bill).

**Q1b. Report / documentation deadline.**
- a) Dec 12, 2026 (end of instruction per the syllabus). **Default.**
- b) Another date.

**Q5. County text vs ZIP when they disagree** (5–9% of MI cases; 245 cases).
- a) **County text wins; ZIP is the fallback; `geo_conflict = 1`.** **Default.**
- b) ZIP wins.
- c) Drop conflicting cases.

**Q9. FSA `INTENDED_USE` "Blank"** (about 98k acres per year) and empty values (about 55k, mostly CRP/fallow). *You were unsure, so it is sent to the domain chat as question 7 in `docs/handoffs/ask_chat_01.md`.*
- a) **Blank/empty fruit and veg → `<FRUIT|VEG>_UNSPECIFIED`, counted in the fruit/veg totals but in neither the fresh nor the processed split; non-crop land → `OTHER`.** **Default.** No imputation; reversible.
- b) Treat Blank as fresh, which is what the proposed map currently does (flagged "review").
- c) Allocate pro rata to fresh/processed (imputation: breaks the rule).
