"""S1-3: worksite county for each Michigan H-2A case (text -> ZIP -> city cascade).

  1. county text (WORKSITE_COUNTY) matched to the 83 Michigan counties;
  2. 5-digit ZIP -> county (offline `zipcodes` table, one county per ZIP);
  3. city -> county, only when the city name belongs to exactly one Michigan county.

When text and ZIP both resolve and disagree, `geo.precedence` decides (county text by
default, PROVISIONAL Q5). If the Census 2020 ZCTA -> county relationship file is staged
(BT-07, D30), a disagreement where the text county is one of the counties the ZIP area
overlaps is a border ZIP (`geo_border_zip = 1`), not a conflict. Only the rest get
`geo_conflict = 1`. Nothing is dropped: unresolved cases keep county_fips = NaN.

Outputs:
  data/interim/h2a/h2a_mi_cases_geo.parquet (+ .meta.json)
  reports/harmonize/geo_method_counts.csv, geo_conflicts.csv,
  geo_conflicts_for_geocoder.csv (BT-08 batch input: FY2020+ cases with a street address)
Run:  uv run python -m h2a_exposure.geo.geocode
"""

from __future__ import annotations

import argparse
import logging
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..ingest import raw
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall
from .county import (
    FIPS_RE,
    clean_zip,
    load_county_dim,
    name_to_fips,
    norm_county,
    zip_to_county_norm,
)

log = logging.getLogger(__name__)


def county_dim(config: Config) -> pd.DataFrame:
    sel = raw.selected(config, "nass")
    hit = sel[sel["dest_path"].str.endswith("mi_county_asd_crosswalk.csv")]
    if hit.empty:
        raise FileNotFoundError("mi_county_asd_crosswalk.csv is not in MANIFEST")
    return load_county_dim(raw.raw_path(hit.iloc[0]))


@lru_cache(maxsize=1)
def _mi_city_county() -> dict[str, str]:
    """Upper-cased city -> county name, for cities inside exactly one Michigan county."""
    import zipcodes

    seen: dict[str, set[str]] = {}
    for r in zipcodes.filter_by(state="MI"):
        if not r.get("county"):
            continue
        for city in [r["city"], *r.get("acceptable_cities", [])]:
            seen.setdefault(str(city).strip().upper(), set()).add(r["county"])
    return {c: next(iter(v)) for c, v in seen.items() if len(v) == 1}


def city_to_county_norm(city: object) -> str | None:
    if city is None or (isinstance(city, float) and np.isnan(city)) or pd.isna(city):
        return None
    return norm_county(_mi_city_county().get(str(city).strip().upper()))


def load_zcta_county(path: Path) -> dict[str, frozenset[str]] | None:
    """ZCTA -> set of Michigan county FIPS it overlaps (land area > 0). None if not staged."""
    if not path.exists():
        return None
    rel = pd.read_csv(path, sep="|", dtype=str, keep_default_na=False)
    need = {"GEOID_ZCTA5_20", "GEOID_COUNTY_20"}
    if not need <= set(rel.columns):
        raise ValueError(
            f"{path.name}: expected columns {sorted(need)}, got {list(rel.columns)[:8]}"
        )
    rel = rel[(rel["GEOID_ZCTA5_20"] != "") & rel["GEOID_COUNTY_20"].str.match(FIPS_RE)]
    if "AREALAND_PART" in rel.columns:
        rel = rel[pd.to_numeric(rel["AREALAND_PART"], errors="coerce").fillna(0) > 0]
    return {z: frozenset(g) for z, g in rel.groupby("GEOID_ZCTA5_20")["GEOID_COUNTY_20"]}


def geocode(
    cases: pd.DataFrame,
    lookup: dict[str, str],
    zcta: dict[str, frozenset[str]] | None,
    precedence: str = "county_text",
) -> pd.DataFrame:
    out = cases.copy()
    out["zip5"] = out["worksite_postal_code"].map(clean_zip)
    out["county_fips_text"] = out["worksite_county"].map(norm_county).map(lookup)
    out["county_fips_zip"] = out["zip5"].map(zip_to_county_norm).map(lookup)
    out["county_fips_city"] = out["worksite_city"].map(city_to_county_norm).map(lookup)
    text, zipc, city = out["county_fips_text"], out["county_fips_zip"], out["county_fips_city"]
    first, second = (text, zipc) if precedence == "county_text" else (zipc, text)
    out["county_fips"] = first.fillna(second).fillna(city)
    out["geo_method"] = np.select(
        [first.notna(), second.notna(), city.notna()],
        [precedence, "zip" if precedence == "county_text" else "county_text", "city"],
        default="unresolved",
    )
    disagree = text.notna() & zipc.notna() & (text != zipc)
    if zcta is None:
        border = pd.Series(False, index=out.index)
        out["zcta_checked"] = 0
    else:
        overlaps = out["zip5"].map(
            lambda z: zcta.get(z, frozenset()) if isinstance(z, str) else frozenset()
        )
        border = disagree & pd.Series(
            [t in s for t, s in zip(text, overlaps, strict=True)], index=out.index
        )
        out["zcta_checked"] = 1
    out["geo_border_zip"] = border.astype("int8")
    out["geo_conflict"] = (disagree & ~border).astype("int8")
    assert out["county_fips"].dropna().str.match(FIPS_RE).all(), "county_fips outside Michigan"
    return out


def lookup_validation(geo: pd.DataFrame) -> pd.DataFrame:
    """How often the external ZIP and city lookups agree with the data's own county text.

    The ZIP -> county and city -> county tables come from the `zipcodes` package, not from
    the attached datasets, so they are only trusted as far as this check supports them: on
    cases where the county text resolves, the share of lookups giving the same county.
    """
    rows = []
    has_text = geo["county_fips_text"].notna()
    for source, col in [("zip", "county_fips_zip"), ("city", "county_fips_city")]:
        both = has_text & geo[col].notna()
        agree = both & (geo[col] == geo["county_fips_text"])
        rows.append(
            {
                "lookup": source,
                "cases_with_county_text": int(has_text.sum()),
                "lookup_resolved": int(both.sum()),
                "agree_with_text": int(agree.sum()),
                "agreement_rate": round(float(agree.sum() / both.sum()), 4)
                if both.any()
                else np.nan,
                "cases_resolved_by_this_lookup_only": int((geo["geo_method"] == source).sum()),
            }
        )
    return pd.DataFrame(rows)


def geocoder_batch(geo: pd.DataFrame) -> pd.DataFrame:
    """Census Geocoder batch rows (id, street, city, state, ZIP) for the conflicts."""
    c = geo[(geo["geo_conflict"] == 1) & geo["worksite_address"].notna()]
    return pd.DataFrame(
        {
            "id": c["fiscal_year"].astype(str) + "|" + c["case_number"].astype(str),
            "street": c["worksite_address"],
            "city": c["worksite_city"],
            "state": "MI",
            "zip": c["zip5"],
        }
    )


def summary(geo: pd.DataFrame) -> pd.DataFrame:
    g = geo.groupby(["fiscal_year", "geo_method"]).agg(
        cases=("case_number", "size"), workers=("workers_certified", "sum")
    )
    flags = geo.groupby("fiscal_year")[["geo_conflict", "geo_border_zip"]].sum()
    return g.reset_index().merge(flags.reset_index(), on="fiscal_year")


def run(config: Config) -> pd.DataFrame:
    src = config.paths.interim / "h2a" / "h2a_mi_cases.parquet"
    if not src.exists():
        raise FileNotFoundError(f"{src} missing: run `uv run python -m h2a_exposure.harmonize.h2a`")
    cases = pd.read_parquet(src)
    zpath = config.paths.external / config.geo.zcta_county_file
    zcta = load_zcta_county(zpath)
    if zcta is None:
        log.warning(
            "ZCTA-county file not staged (%s): border ZIPs count as conflicts (BT-07)", zpath
        )
    geo = geocode(cases, name_to_fips(county_dim(config)), zcta, config.geo.precedence)
    wf = Waterfall("h2a_mi_cases_geo")
    wf.add("cases", len(cases), len(geo), "geocoding never drops rows")
    resolved = int(geo["county_fips"].notna().sum())
    wf.add("resolved to a county", len(geo), resolved, "no county text, ZIP or unique city")
    out = config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet"
    write_table(geo, out)
    write_metadata(
        out,
        build_metadata(
            config,
            stage="geo.geocode",
            inputs=[src] + ([zpath] if zcta is not None else []),
            extra={"precedence": config.geo.precedence, "zcta_checked": zcta is not None},
        ),
    )
    rep = config.paths.reports / "harmonize"
    rep.mkdir(parents=True, exist_ok=True)
    summary(geo).to_csv(rep / "geo_method_counts.csv", index=False)
    val = lookup_validation(geo)
    val.to_csv(rep / "geo_lookup_validation.csv", index=False)
    log.info("external lookup check against county text:\n%s", val.to_string(index=False))
    cols = [
        "fiscal_year",
        "case_number",
        "worksite_county",
        "worksite_city",
        "zip5",
        "county_fips_text",
        "county_fips_zip",
        "geo_border_zip",
        "workers_certified",
    ]
    geo[(geo["geo_conflict"] == 1) | (geo["geo_border_zip"] == 1)][cols].to_csv(
        rep / "geo_conflicts.csv", index=False
    )
    geocoder_batch(geo).to_csv(rep / "geo_conflicts_for_geocoder.csv", index=False, header=False)
    wf.save(rep / "h2a_mi_cases_geo_waterfall.csv")
    log.info(
        "%d/%d cases resolved; %d conflicts, %d border ZIPs; unresolved workers %.0f",
        resolved,
        len(geo),
        int(geo["geo_conflict"].sum()),
        int(geo["geo_border_zip"].sum()),
        geo.loc[geo["county_fips"].isna(), "workers_certified"].sum(),
    )
    return geo


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Worksite county for Michigan H-2A cases")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
