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
| Q3 | 2026 Skill I wage | **$13.78**, the published DOL OFLC AEWR for Michigan (Skill II $17.47), with checkable references: flag.dol.gov AEWR table; Federal Register 91(147), Aug 3 2026; MSU Extension. MSU's $13.77 is the observed certified offer, one cent lower | D29 |
| — | Data window | **Up to FY2025 for now.** FY2026 is deferred and BT-01 is no longer blocking | D26 |

## Open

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
