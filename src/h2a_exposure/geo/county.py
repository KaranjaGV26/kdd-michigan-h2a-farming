"""Michigan county dimension and name/ZIP -> FIPS lookups (county names are never join keys).

`norm_county()` is the single normaliser for every county string: upper-case, drop
punctuation and a trailing COUNTY, SAINT/ST./ST -> ST (the crosswalk spells 'ST CLAIR').
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

FIPS_RE = re.compile(r"^26\d{3}$")


def _missing(x: object) -> bool:
    try:
        return x is None or bool(pd.isna(x))
    except (TypeError, ValueError):
        return False


def norm_county(text: object) -> str | None:
    if _missing(text):
        return None
    s = str(text).upper().strip()
    if not s or s in {"NAN", "NONE", "N/A", "NA"}:
        return None
    s = re.sub(r"[.,'`]", " ", s)
    s = re.sub(r"\bCOUNTY\b|\bCNTY\b|\bCO\b$", " ", s)
    s = re.sub(r"\bSAINT\b|\bST\b", "ST", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def load_county_dim(crosswalk: Path) -> pd.DataFrame:
    """83-row dim_county from the NASS crosswalk (county_fips as 5-char string)."""
    dim = pd.read_csv(crosswalk, dtype=str)
    dim["county_fips"] = dim["county_fips"].str.zfill(5)
    dim["county_norm"] = dim["county_key"].map(norm_county)
    assert dim["county_fips"].str.match(FIPS_RE).all(), "bad FIPS in crosswalk"
    assert dim["county_fips"].is_unique and dim["county_norm"].is_unique
    return dim


def name_to_fips(dim: pd.DataFrame) -> dict[str, str]:
    return dict(zip(dim["county_norm"], dim["county_fips"], strict=True))


def clean_zip(z: object) -> str | None:
    """First 5 digits of a ZIP / ZIP+4; None when malformed (e.g. '4844')."""
    if _missing(z):
        return None
    m = re.match(r"^\s*(\d{5})(?:\D?\d{4})?(?:\.0)?\s*$", str(z))
    return m.group(1) if m else None


@lru_cache(maxsize=1)
def _mi_zip_county() -> dict[str, str]:
    import zipcodes

    return {r["zip_code"]: r["county"] for r in zipcodes.filter_by(state="MI") if r.get("county")}


def zip_to_county_norm(z: object) -> str | None:
    """Michigan ZIP -> normalised county name (offline `zipcodes` package), else None."""
    if _missing(z) or not z:
        return None
    return norm_county(_mi_zip_county().get(str(z)))
