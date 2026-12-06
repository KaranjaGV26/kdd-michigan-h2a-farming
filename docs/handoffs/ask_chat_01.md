# Ask Chat 01: domain questions (paste into Claude, project "Michigan Agricultural Crop Farming")

---

I'm building a county-level model of Michigan H-2A labor demand. It uses:
- DOL OFLC H-2A disclosure data, FY2016–FY2025, with FY2026 Q3 to come;
- USDA FSA crop acreage, 2016–2025;
- NASS Census 2017/2022.

The scenarios price the H-2A wage bill under:
- A) the old FLS-based AEWR, $18.15 for 2025;
- B) the 2026 OEWS rule with Skill I / Skill II rates;
- C) Michigan's $15.00 minimum wage from Jan 2027.

Facts from the data:
- 79.6% of FY2025 Michigan certified cases (87.7% of workers) offer exactly $18.15; the rest offer more.
- 28.3% of FY2025 cases require under 3 months' experience.
- There is no skill-level field in any year.
- About 80% of Michigan cases list more than one worksite.

Please answer each question below in the format shown (short answer, then one or two sentences of reasoning, then a source if you have one):

1. **Skill I vs Skill II assignment under the 2026 rule.** Is a job's skill level determined by the SOC code, the experience requirement, the job duties, or the employer's choice? Can "experience required < 3 months" stand in for Skill I? Answer: `rule | proxy OK yes/no | caveat`.
2. **Binding wage for Skill I in Michigan in 2026.** The kickoff treats the Michigan minimum wage ($13.73) as binding over OEWS Skill I ($13.78 or $13.77; the Labor Analysis doc says $13.77). Which is correct, and which figure is the official DOL value? Answer: `binding wage | official Skill I value | source`.
3. **ACA adjustment.** For scenario B, is the ACA adjustment ($1.32, then $1.39) *subtracted* from the Skill II rate (giving $16.15, then $16.25)? Does it also apply to Skill I? Answer: `applies to | direction | resulting rates`.
4. **Court reversal scenario.** If a court reverses the 2025/2026 rule, which rate applies to Michigan: the 2025 FLS AEWR ($18.15), or a newer FLS figure? Answer: `rate | effective date assumption`.
5. **Certified vs employed.** Is there a published ratio of H-2A certified positions to visas issued or workers admitted (DOS / DHS) that we could quote as a caveat? Answer: `ratio or range | year | source`.
6. **Nursery and greenhouse labor (H2).** FSA lists only nursery, Christmas tree and flower acres (about 11k acres per year) and no greenhouse area. Is NASS Census horticulture sales a reasonable proxy for nursery/greenhouse labor demand in Michigan counties? Answer: `yes/no | better proxy if any`.
7. **FSA intended use "Blank".** In FSA crop acreage for Michigan, about 98k acres per year have `INTENDED_USE` = "Blank" (literal), and about 55k more are empty (mostly CRP/fallow). For fruit and vegetables we split acres into fresh vs processed. Does "Blank" mean the producer did not report the use? Is it more likely fresh, processed, or unknown? Should it be kept as a separate "unspecified" group? Answer: `meaning | likely use by crop type | recommended treatment`.
