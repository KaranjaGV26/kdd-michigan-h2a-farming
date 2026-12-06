"""Sprint 0 unit tests: file classification, snapshot dates, field map, county keys,
waterfalls, crop-group proposals, and the rule that nothing in src/ reads the source root."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path, PurePath

import pandas as pd
import pytest

from h2a_exposure.data.catalog import classify, parse_snapshot_date
from h2a_exposure.discovery.fsa_profile import propose_group
from h2a_exposure.discovery.h2a_fields import FieldMap, coalesce, era, parse_cell, to_number
from h2a_exposure.geo.county import FIPS_RE, clean_zip, norm_county
from h2a_exposure.utils.hashing import sha256_file
from h2a_exposure.utils.waterfall import Waterfall

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "h2a_exposure"


# ── catalog ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "kind", "year", "form"),
    [
        ("H-2A_Disclosure_Data_FY2025_Q4.xlsx", "h2a_main", 2025, None),
        ("H-2A_Disclosure_Data_FY16_updated.xlsx", "h2a_main", 2016, "updated"),
        ("H-2A_Disclosure_Data_FY2018_EOY.xlsx", "h2a_main", 2018, "eoy"),
        ("H-2A_FY2020_AddendumA.xlsx", "h2a_addendum_a", 2020, None),
        ("H-2A_Addendum_A_FY2025_Q4_old_form.xlsx", "h2a_addendum_a", 2025, "old"),
        ("H-2A_Addendum_A_FY2025_Q4_New_Form.xlsx", "h2a_addendum_a", 2025, "new"),
        ("H-2A_FY2020_AddendumB_Employment.xlsx", "h2a_addendum_b_employment", 2020, None),
        ("H-2A_Addendum_B_Employ_FY2025_Q4.xlsx", "h2a_addendum_b_employment", 2025, None),
        ("H-2A_Addendum_B_Housing_FY2023_Q4.xlsx", "h2a_addendum_b_housing", 2023, None),
        ("2019_fsa_acres_web_010220.xlsx", "fsa_snapshot", 2019, None),
    ],
)
def test_classify_known_names(name: str, kind: str, year: int, form: str | None) -> None:
    fc = classify(PurePath("data/raw/x") / name)
    assert (fc.kind, fc.year, fc.form) == (kind, year, form)


def test_addendum_b_and_c_never_classified_as_addendum_a() -> None:
    for name in [
        "H-2A_Addendum_B_Employment_Record_FY2022_Q4.xlsx",
        "H-2A_FY2020_AddendumB_Housing.xlsx",
        "H-2A_Addendum_C_FY2022_Q4.xlsx",
    ]:
        assert classify(PurePath(name)).kind != "h2a_addendum_a"


def test_nass_files_classified_by_folder() -> None:
    assert classify(PurePath("raw/NASS_MI/nass_census_county_mi.csv")).kind == "nass"
    assert classify(PurePath("raw/NASS_MI/cache/census_zip.csv")).kind == "nass_cache"
    assert classify(PurePath("raw/NASS_MI/cache/x.json")).kind == "api_cache_json"


def test_snapshot_date_parsing() -> None:
    assert parse_snapshot_date("010220", 2019) == (date(2020, 1, 2), "ok")
    assert parse_snapshot_date("080119", 2019) == (date(2019, 8, 1), "ok")
    # outside the Jul y .. Jun y+1 window
    assert parse_snapshot_date("010219", 2019) == (None, "unparsed")
    d, flag = parse_snapshot_date("1003016", 2016)
    assert d is not None and flag in {"repaired", "ambiguous"}


# ── field map ─────────────────────────────────────────────────────────────────


def test_parse_cell_drops_unavailable_and_notes() -> None:
    assert parse_cell("TOTAL_WORKSITE_RECORDS | TOTAL_WORKSITES_RECORDS") == [
        "TOTAL_WORKSITE_RECORDS",
        "TOTAL_WORKSITES_RECORDS",
    ]
    assert parse_cell("JO_ORDER_NUMBER (FY2020-FY2024) | JOB_ORDER_NUMBER (new form)") == [
        "JO_ORDER_NUMBER",
        "JOB_ORDER_NUMBER",
    ]
    assert parse_cell("NOT AVAILABLE") == []
    assert parse_cell(float("nan")) == []


def test_era_boundaries() -> None:
    assert [era(y) for y in (2016, 2018, 2019, 2020, 2026)] == [
        "fy16_18",
        "fy16_18",
        "fy19",
        "fy20plus",
        "fy20plus",
    ]


def test_coalesce_takes_first_non_null() -> None:
    df = pd.DataFrame({"A": [None, "1", None], "B": ["x", "y", None]})
    out, used = coalesce(df, ["MISSING", "A", "B"])
    assert used == ["A", "B"]
    assert out.tolist()[:2] == ["x", "1"] and pd.isna(out.iloc[2])


def test_field_map_every_main_field_has_a_name_for_fy2020plus() -> None:
    fmap = FieldMap.load(ROOT / "configs" / "field_map.csv")
    assert "workers_certified" in fmap.fields()
    assert fmap.candidates("workers_certified", 2016) == ["NBR_WORKERS_CERTIFIED"]
    assert fmap.candidates("workers_certified", 2022) == ["TOTAL_WORKERS_H2A_CERTIFIED"]


def test_to_number_strips_currency() -> None:
    assert to_number(pd.Series(["$18.15", "1,200", "abc"])).tolist()[:2] == [18.15, 1200.0]


# ── county keys ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("St. Joseph County", "ST JOSEPH"),
        ("SAINT CLAIR", "ST CLAIR"),
        (" van buren ", "VAN BUREN"),
        (None, None),
        ("nan", None),
    ],
)
def test_norm_county(text: object, expected: str | None) -> None:
    assert norm_county(text) == expected


@pytest.mark.parametrize(
    ("z", "expected"),
    [
        ("49412", "49412"),
        ("49412-1234", "49412"),
        ("49412.0", "49412"),
        ("4844", None),
        (None, None),
    ],
)
def test_clean_zip(z: object, expected: str | None) -> None:
    assert clean_zip(z) == expected


def test_fips_regex() -> None:
    assert FIPS_RE.match("26081") and not FIPS_RE.match("6081") and not FIPS_RE.match("27081")


# ── waterfall / hashing ───────────────────────────────────────────────────────


def test_waterfall_records_and_refuses_growth(tmp_path: Path) -> None:
    w = Waterfall("t")
    w.add("filter", 10, 7, "reason")
    assert w.frame().loc[0, "removed"] == 3
    with pytest.raises(ValueError, match="rows grew"):
        w.add("join", 7, 8)
    assert w.save(tmp_path / "w.csv").exists()


def test_sha256_file(tmp_path: Path) -> None:
    p = tmp_path / "a.txt"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


# ── FSA crop groups ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("crop", "use", "group"),
    [
        ("CHERRIES", "Processed", "PROCESSED_FRUIT"),
        ("BLUEBERRIES", "Fresh", "FRESH_FRUIT"),
        ("CUCUMBERS", "Processed", "PROCESSED_VEG"),
        ("CORN", "Grain", "FIELD_CROP"),
        ("ALFALFA", "Forage", "FORAGE_PASTURE"),
        ("CHRISTMAS TREES", "", "NURSERY_HORT"),
    ],
)
def test_propose_group(crop: str, use: str, group: str) -> None:
    assert propose_group(crop, "", use)[0] == group


# ── data-boundary rule (S0-2 AC) ──────────────────────────────────────────────


def test_no_source_paths_in_src() -> None:
    """After staging nothing may read the Drive/source root: only stage_raw and config know it."""
    allowed = {"data/stage_raw.py", "config.py"}
    bad = []
    for py in SRC.rglob("*.py"):
        rel = py.relative_to(SRC).as_posix()
        text = py.read_text(encoding="utf-8")
        if re.search(r"/content/drive|MyDrive|My Drive", text):
            bad.append(f"{rel}: Drive path")
        if "source_data_root" in text and rel not in allowed:
            bad.append(f"{rel}: source_data_root")
    assert not bad, bad
