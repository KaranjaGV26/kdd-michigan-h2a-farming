"""S1-3: geocoding cascade, precedence and the ZCTA border-ZIP check (synthetic lookups)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from h2a_exposure.geo import geocode as g

LOOKUP = {"KENT": "26081", "OTTAWA": "26139", "ALLEGAN": "26005"}
ZIPS = {"49301": "KENT", "49460": "OTTAWA", "49010": "ALLEGAN"}
CITIES = {"HOLLAND": "OTTAWA"}


@pytest.fixture(autouse=True)
def fake_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        g, "zip_to_county_norm", lambda z: ZIPS.get(z) if isinstance(z, str) else None
    )
    monkeypatch.setattr(
        g,
        "city_to_county_norm",
        lambda c: CITIES.get(str(c).upper()) if isinstance(c, str) else None,
    )


def _cases() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "fiscal_year": [2022] * 5,
            "case_number": list("ABCDE"),
            "worksite_county": ["Kent", "Kent", None, None, "Ottawa County"],
            "worksite_postal_code": ["49301", "49460", "49010-1234", None, "49010"],
            "worksite_city": ["Sparta", "x", "y", "Holland", "z"],
            "worksite_address": ["1 Main St", "2 Main St", None, None, None],
            "workers_certified": [10.0, 5.0, 3.0, 2.0, 1.0],
        }
    )


def test_cascade_text_then_zip_then_city() -> None:
    out = g.geocode(_cases(), LOOKUP, None)
    assert out["county_fips"].tolist() == ["26081", "26081", "26005", "26139", "26139"]
    assert out["geo_method"].tolist() == [
        "county_text",
        "county_text",
        "zip",
        "city",
        "county_text",
    ]
    assert out["geo_conflict"].tolist() == [0, 1, 0, 0, 1]  # no ZCTA file: every disagreement
    assert len(out) == 5  # never drops rows


def test_zip_precedence() -> None:
    out = g.geocode(_cases(), LOOKUP, None, precedence="zip")
    assert out.loc[1, "county_fips"] == "26139"
    assert out.loc[1, "geo_method"] == "zip"


def test_zcta_border_zip_is_not_a_conflict() -> None:
    zcta = {"49460": frozenset({"26139", "26081"}), "49010": frozenset({"26005"})}
    out = g.geocode(_cases(), LOOKUP, zcta)
    assert out["geo_border_zip"].tolist() == [0, 1, 0, 0, 0]  # Kent text, ZIP spans Kent+Ottawa
    assert out["geo_conflict"].tolist() == [0, 0, 0, 0, 1]  # Ottawa text, ZIP only in Allegan
    assert (out["zcta_checked"] == 1).all()


def test_load_zcta_county(tmp_path: Path) -> None:
    f = tmp_path / "rel.txt"
    f.write_text(
        "GEOID_ZCTA5_20|GEOID_COUNTY_20|AREALAND_PART\n"
        "49460|26139|100\n49460|26081|5\n49460|26005|0\n|26001|9\n49010|39001|7\n",
        encoding="utf-8",
    )
    z = g.load_zcta_county(f)
    assert z == {"49460": frozenset({"26139", "26081"})}  # zero-land part, blank ZCTA, Ohio dropped
    assert g.load_zcta_county(tmp_path / "missing.txt") is None


def test_geocoder_batch_only_conflicts_with_address() -> None:
    out = g.geocode(_cases(), LOOKUP, None)
    b = g.geocoder_batch(out)
    assert b["id"].tolist() == ["2022|B"]  # E conflicts but has no street address


def test_lookup_validation_counts_agreement() -> None:
    v = g.lookup_validation(g.geocode(_cases(), LOOKUP, None)).set_index("lookup")
    assert v.loc["zip", "lookup_resolved"] == 3  # A, B, E have text and a ZIP county
    assert v.loc["zip", "agree_with_text"] == 1  # only A agrees
    assert v.loc["city", "lookup_resolved"] == 0
    assert v.loc["city", "cases_resolved_by_this_lookup_only"] == 1
