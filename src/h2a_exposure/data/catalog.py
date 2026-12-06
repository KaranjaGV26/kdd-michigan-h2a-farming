"""Classify raw files by name with explicit regexes (never by sort order).

The old notebook lumped Addendum B and C files in with Addendum A and only picked the
right one because of sort order. Here every kind has its own anchored pattern, and a
file that matches none is reported as `unclassified`, never guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath

_I = re.IGNORECASE

# kind -> list of patterns; named groups: fy / year, q (quarter), form, date
PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "h2a_main": [
        re.compile(
            r"^H-2A_Disclosure_Data_FY(?P<fy>\d{4}|\d{2})(?:_(?P<q>Q\d))?(?:_(?P<form>updated|EOY))?\.xlsx$",
            _I,
        )
    ],
    "h2a_addendum_a": [
        re.compile(r"^H-2A_FY(?P<fy>\d{4})_AddendumA\.xlsx$", _I),
        re.compile(
            r"^H-2A_Addendum_A_(?:Disclosure_Data_)?FY(?P<fy>\d{4})(?:_(?P<q>Q\d))?"
            r"(?:_(?P<form>old_form|new_form))?\.xlsx$",
            _I,
        ),
    ],
    "h2a_addendum_b_employment": [
        re.compile(r"^H-2A_FY(?P<fy>\d{4})_AddendumB_Employment\.xlsx$", _I),
        re.compile(
            r"^H-2A_Addendum_B_(?:Employment_Record|Employment|Employ|Worksite)_FY(?P<fy>\d{4})(?:_(?P<q>Q\d))?\.xlsx$",
            _I,
        ),
    ],
    "h2a_addendum_b_housing": [
        re.compile(r"^H-2A_FY(?P<fy>\d{4})_AddendumB_Housing\.xlsx$", _I),
        re.compile(r"^H-2A_Addendum_B_Housing_FY(?P<fy>\d{4})(?:_(?P<q>Q\d))?\.xlsx$", _I),
    ],
    "h2a_addendum_c": [re.compile(r"^H-2A_.*Addendum_?C.*\.xlsx$", _I)],
    "h2a_record_layout": [
        re.compile(r"^H-2A_FY(?P<fy>\d{2}|\d{4})_Record_Layout\.(?:pdf|docx?)$", _I),
        re.compile(
            r"^H-2A_(?P<form>Addendum_A_)?Record_Layout_FY(?P<fy>\d{4})(?:_(?P<q>Q\d))?[^.]*\.(?:pdf|docx?)$",
            _I,
        ),
        re.compile(r"^H-2A_.*Record_Layout.*\.(?:pdf|docx?)$", _I),
    ],
    "fsa_snapshot": [
        re.compile(
            r"^(?P<year>\d{4})_fsa_acres_(?:web_)?(?P<date>\d{6,7})(?P<form>\.checked)?\.xlsx$",
            _I,
        )
    ],
}

# Kinds that are never staged as pipeline inputs, with the reason.
EXCLUDED_KINDS = {
    "h2a_addendum_c": "Addendum C is not used (not Addendum A)",
    "notebook": "notebooks are not data (legacy notebook goes to notebooks/legacy/)",
    "figure": "old figures are not inputs",
    "api_cache_json": "NASS API JSON caches are not needed (CSV pulls are kept)",
    "unclassified": "no explicit pattern matched",
}

LEGACY_DIRS = {
    "raw_cache",
    "preprocessed_h2a",
    "preprocessed_acreage",
    "final_merged",
    "h2a_workers_per_crop",
}


@dataclass(frozen=True)
class FileClass:
    kind: str
    year: int | None = None  # fiscal year (H-2A) or crop year (FSA)
    quarter: str | None = None
    form: str | None = None  # old/new (Addendum A FY2025), updated/EOY, checked
    snapshot_token: str | None = None  # FSA date digits as written in the name


def _year(token: str | None) -> int | None:
    if not token:
        return None
    y = int(token)
    return 2000 + y if y < 100 else y


def classify(path: PurePath) -> FileClass:
    """Classify one file by its name (and, for NASS/legacy, its parent folders)."""
    name = path.name
    parts = {p.lower() for p in path.parts[:-1]}
    suffix = path.suffix.lower()

    for kind, patterns in PATTERNS.items():
        for pat in patterns:
            m = pat.match(name)
            if not m:
                continue
            g = m.groupdict()
            if kind == "fsa_snapshot":
                return FileClass(
                    kind,
                    year=int(g["year"]),
                    form="checked" if g.get("form") else None,
                    snapshot_token=g["date"],
                )
            form = g.get("form")
            if form:
                form = {"old_form": "old", "new_form": "new", "addendum_a_": "addendum_a"}.get(
                    form.lower(), form.lower()
                )
            if kind == "h2a_record_layout" and not form:
                form = "addendum_a" if "addendum_a" in name.lower() else "main"
            return FileClass(kind, year=_year(g.get("fy")), quarter=g.get("q"), form=form)

    if parts & LEGACY_DIRS:
        return FileClass("legacy")
    if name == "Data_Source.txt":
        return FileClass("fsa_doc")
    if name == "Website.txt":
        return FileClass("h2a_doc")
    if "nass_mi" in parts:
        if suffix == ".json":
            return FileClass("api_cache_json")
        if suffix == ".csv":
            return FileClass("nass_cache" if "cache" in parts else "nass")
    if suffix == ".ipynb":
        return FileClass("notebook")
    if suffix in {".png", ".html", ".jpg", ".svg"}:
        return FileClass("figure")
    return FileClass("unclassified")


# ── FSA snapshot dates ────────────────────────────────────────────────────────


def _mmddyy(token: str) -> date | None:
    try:
        return date(2000 + int(token[4:6]), int(token[0:2]), int(token[2:4]))
    except ValueError:
        return None


def parse_snapshot_date(token: str, crop_year: int) -> tuple[date | None, str]:
    """Parse the MMDDYY token of an FSA file name. Returns (date, flag).

    A valid snapshot falls between Jul 1 of the crop year and Jun 30 of the next year.
    Seven-digit tokens (e.g. 2016's `1003016`) are repaired by dropping one digit; when
    several repairs are valid the earliest is used and the flag says `ambiguous`.
    flag is one of: ok, repaired, ambiguous, unparsed.
    """
    lo, hi = date(crop_year, 7, 1), date(crop_year + 1, 6, 30)

    def ok(d: date | None) -> bool:
        return d is not None and lo <= d <= hi

    if len(token) == 6:
        d = _mmddyy(token)
        return (d, "ok") if ok(d) else (None, "unparsed")
    if len(token) == 7:
        cands = (_mmddyy(token[:i] + token[i + 1 :]) for i in range(7))
        found: set[date] = {d for d in cands if d is not None and ok(d)}
        if len(found) == 1:
            return found.pop(), "repaired"
        if found:
            return min(found), "ambiguous"
    return None, "unparsed"
