"""BT-04 (D43): build `aewr_mi.csv` by reading every rate out of the saved official documents.

No rate is typed into code or config. `configs/default.yaml` lists only file names, URLs and
which parser reads each file; the numbers and dates come from the documents themselves:

- fr_aewr       : annual Federal Register AEWR notice (2016-2025, USDA FLS based). The state's
                  row in the table, and the date in the DATES line ("effective/applicable <date>").
- fr_oews_table : the October 2025 interim final rule (90 FR 47914). The state's row of the
                  statewide table: Skill I, Skill II, H-2A adverse compensation adjustment.
- flag_xlsx     : DOL OFLC FLAG AEWR workbook (first sheet, field and livestock workers). The
                  effective date comes from the Federal Register notice named in `dates_from`.
- mcl_min_wage  : Michigan Compiled Laws 408.934, every "Beginning <date>, $<rate>" entry.

end_date of each row is the day before the next row of the same series starts. The FLS-based
AEWR series ends the day before the OEWS series starts (the IFR replaced the methodology).

Checks in the same run:
- every parser must find exactly one value (or one consistent value) per document;
- each `cross_checks` pair (FLAG workbook vs Federal Register table) must agree;
- `exposure` then checks every AEWR row against the modal wage offer in the H-2A data.

Outputs: <paths.external>/<scenarios.aewr_file>, reports/scenarios/rate_sources.csv
"""

from __future__ import annotations

import argparse
import logging
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

from ..config import Config, RateDocument, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging
from .inputs import COLUMNS

log = logging.getLogger(__name__)

CHECKED_BY = "auto:rate_sources"  # extracted by code; a human hand check is still asked (Q13)
_DATE = r"([A-Z][a-z]+\s+\d{1,2}\s*,\s*\d{4})"
_NUM = r"\$?\s*(\d+\.\d{2})"


# The Federal Register symbol font maps the minus sign of table cells to these glyphs.
MINUS_GLYPHS = "−–¥"


def pdf_text(path: Path, layout: bool = False) -> str:
    """All pages, whitespace collapsed to single spaces (PDF line breaks split dates and rows).

    layout=True keeps table rows together (needed for the multi-column IFR table)."""
    pages = PdfReader(path).pages
    if layout:
        logging.getLogger("pypdf").setLevel(logging.ERROR)  # 'rotated text' notices
        text = " ".join(p.extract_text(extraction_mode="layout") or "" for p in pages)
    else:
        text = " ".join(p.extract_text() or "" for p in pages)
    for g in MINUS_GLYPHS:
        text = text.replace(g, "-")
    return re.sub(r"\s+", " ", text)


def parse_date(s: str) -> date:
    return datetime.strptime(re.sub(r"\s*,\s*", ", ", s.strip()), "%B %d, %Y").date()


def dates_line(text: str) -> date:
    """First 'effective|applicable <Month D, YYYY>' in the DATES section of a FR document."""
    m = re.search(r"DATES?\s*:(.{0,400})", text)
    if not m:
        raise ValueError("no DATES section")
    d = re.search(r"(?:effective|applicable)\s+(?:on\s+)?" + _DATE, m.group(1))
    if not d:
        raise ValueError(f"no effective date in DATES section: {m.group(1)[:200]!r}")
    return parse_date(d.group(1))


def fr_aewr(text: str, state: str) -> float:
    """The state's AEWR in an annual notice table ('Michigan ......... 12.02')."""
    vals = {float(v) for v in re.findall(rf"{state}\s*(?:\.\s*){{3,}}{_NUM}", text)}
    if len(vals) != 1:
        raise ValueError(f"expected one {state} AEWR, found {sorted(vals)}")
    return vals.pop()


def fr_oews_table(text: str, state: str) -> tuple[float, float, float]:
    """(Skill I, Skill II, adjustment) from the IFR statewide table row of the state."""
    rows = set(
        re.findall(
            rf"{state}\s*(?:\.\s*){{3,}}{_NUM}\s+{_NUM}\s+(-\s*\$?\s*\d+\.\d{{2}})",
            text,
        )
    )
    if len(rows) != 1:
        raise ValueError(f"expected one {state} OEWS row, found {sorted(rows)}")
    s1, s2, adj = rows.pop()
    return float(s1), float(s2), float(re.sub(r"[\s$]", "", adj))


def flag_xlsx(path: Path, state: str, state_code: str) -> tuple[float, float, float]:
    """(Skill I, Skill II, adjustment) for U.S. workers, field and livestock, first sheet."""
    df = pd.read_excel(path, sheet_name=0, header=None, dtype=str, engine="calamine")
    row = df[df[0].astype(str).str.strip() == state_code]
    if len(row) != 1 or str(row.iloc[0, 1]).strip() != state:
        raise ValueError(f"{path.name}: expected one row {state_code} {state}, found {len(row)}")
    r = row.iloc[0]
    return round(float(r[2]), 2), round(float(r[3]), 2), round(float(r[6]), 2)


def mcl_min_wage(text: str) -> list[tuple[date, float]]:
    """Every 'Beginning <date>, $<rate>' in MCL 408.934(1)."""
    hits = re.findall(r"Beginning\s+" + _DATE + r"\s*,\s*\$\s*(\d+\.\d{2})", text)
    if not hits:
        raise ValueError("no 'Beginning <date>, $<rate>' entries")
    return [(parse_date(d), float(v)) for d, v in hits]


def extract(doc: RateDocument, src: Path, state: str, state_code: str) -> list[dict[str, object]]:
    """Rows (without end_date) read from one document."""
    path = src / doc.file
    base: dict[str, object] = {
        "source_url": doc.url,
        "checked_by": CHECKED_BY,
        "source_file": doc.file,
        "citation": doc.citation,
    }
    if doc.parser == "fr_aewr":
        text = pdf_text(path)
        row = {"rate_type": "AEWR", "skill_level": "", "wage_usd": fr_aewr(text, state)}
        return [{**base, **row, "effective_date": dates_line(text), "aca_adjustment_usd": None}]
    if doc.parser in ("fr_oews_table", "flag_xlsx"):
        if doc.parser == "fr_oews_table":
            s1, s2, adj = fr_oews_table(pdf_text(path, layout=True), state)
            eff = dates_line(pdf_text(path))
        else:
            s1, s2, adj = flag_xlsx(path, state, state_code)
            eff = dates_line(pdf_text(src / doc.dates_from))
        return [
            {**base, "rate_type": "OEWS", "skill_level": lvl, "wage_usd": w,
             "effective_date": eff, "aca_adjustment_usd": adj}
            for lvl, w in (("I", s1), ("II", s2))
        ]  # fmt: skip
    return [
        {**base, "rate_type": "MI_MIN_WAGE", "skill_level": "", "wage_usd": w,
         "effective_date": d, "aca_adjustment_usd": None}
        for d, w in mcl_min_wage(pdf_text(path))
    ]  # fmt: skip


def add_end_dates(rows: pd.DataFrame) -> pd.DataFrame:
    """end_date = day before the next row of the same series; AEWR ends when OEWS starts."""
    out = rows.sort_values(["rate_type", "skill_level", "effective_date"]).reset_index(drop=True)
    nxt = out.groupby(["rate_type", "skill_level"])["effective_date"].shift(-1)
    out["end_date"] = [d - timedelta(days=1) if pd.notna(d) else None for d in nxt]
    oews = out.loc[out["rate_type"] == "OEWS", "effective_date"]
    if len(oews):
        last_aewr = out[out["rate_type"] == "AEWR"]["effective_date"].idxmax()
        out.loc[last_aewr, "end_date"] = min(oews) - timedelta(days=1)
    dup = out.duplicated(["rate_type", "skill_level", "effective_date"])
    if dup.any():
        raise ValueError(f"two rates start on the same day:\n{out[dup]}")
    return out


def cross_check(config: Config, src: Path) -> pd.DataFrame:
    """FLAG workbook vs Federal Register table for the same rule: values must agree."""
    rs = config.scenarios.rate_sources
    rows = []
    for xlsx, pdf in rs.cross_checks:
        a = flag_xlsx(src / xlsx, rs.state, rs.state_code)
        b = fr_oews_table(pdf_text(src / pdf, layout=True), rs.state)
        rows.append({"workbook": xlsx, "federal_register": pdf, "workbook_values": a,
                     "fr_values": b, "match": a == b})  # fmt: skip
        if a != b:
            raise ValueError(f"{xlsx} {a} disagrees with {pdf} {b}")
    return pd.DataFrame(rows)


def build(config: Config) -> pd.DataFrame:
    rs = config.scenarios.rate_sources
    src = config.paths.external / rs.dir
    missing = [d.file for d in rs.documents if not (src / d.file).exists()]
    if missing:
        raise FileNotFoundError(f"BT-04 source files missing in {src}: {missing}")
    rows = [r for d in rs.documents for r in extract(d, src, rs.state, rs.state_code)]
    out = add_end_dates(pd.DataFrame(rows))
    out["source_sha256"] = [sha256_file(src / f) for f in out["source_file"]]
    return out[[*COLUMNS, "source_file", "citation", "source_sha256"]]


def run(config: Config) -> pd.DataFrame:
    src = config.paths.external / config.scenarios.rate_sources.dir
    rates = build(config)
    checks = cross_check(config, src)
    target = config.paths.external / config.scenarios.aewr_file
    target.parent.mkdir(parents=True, exist_ok=True)
    rates.to_csv(target, index=False)
    rep = config.paths.reports / "scenarios"
    rep.mkdir(parents=True, exist_ok=True)
    rates.to_csv(rep / "rate_sources.csv", index=False)
    checks.to_csv(rep / "rate_cross_checks.csv", index=False)
    log.info("%d rates extracted from %d documents -> %s", len(rates),
             rates["source_file"].nunique(), target)  # fmt: skip
    return rates


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Extract the BT-04 wage rates from source files")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
