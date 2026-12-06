"""S0-5: FSA crop acreage profile for Michigan, snapshot proof, proposed crop-group map.

Outputs:
  reports/discovery/fsa_snapshot_cumulative_2019.csv  MI rows/acres per staged 2019 snapshot
  reports/discovery/fsa_mi_year_summary.csv          rows, FIPS validity, acres per final file
  reports/discovery/fsa_mi_crop_values.csv           crop x type x use x irrigation with acres
  reports/discovery/fsa_mi_grazing_double_use.csv    scale of the grazing dual-use double count
  reports/discovery/fsa_mi_profile.md                narrative
  configs/fsa_crop_group_map.csv                     PROPOSED map (status=proposed; review it)
Run:  uv run python -m h2a_exposure.discovery.fsa_profile
"""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..geo.county import FIPS_RE, load_county_dim
from ..ingest import raw
from ..utils.logs import setup_logging
from .h2a_profile import _crosswalk

log = logging.getLogger(__name__)

ACRE_COLS = [
    "PLANTED_ACRES",
    "VOLUNTEER_ACRES",
    "FAILED_ACRES",
    "PREVENTED_ACRES",
    "NOT_PLANTED_ACRES",
    "PLANTED_AND_FAILED_ACRES",
]
CELL_KEY = ["STATE_COUNTY_CODE", "CROP", "CROP_TYPE", "INTENDED_USE", "IRRIGATION_PRACTICE"]

FRUIT = {
    "APPLES", "APRICOTS", "BLUEBERRIES", "CANEBERRIES", "CHERRIES", "CRANBERRIES", "CURRANTS",
    "ELDERBERRIES", "FIGS", "GOOSEBERRIES", "GRAPES", "HONEYBERRIES", "JUNEBERRIES", "MULBERRIES",
    "NECTARINES", "PEACHES", "PEARS", "PERSIMMONS", "PLUMCOTS", "PLUMS", "PRUNES", "STRAWBERRIES",
    "LONGAN", "ARONIA", "HASKAP", "KIWI", "QUINCE", "SASKATOONS", "SEABERRY", "RASPBERRIES",
    "BLACKBERRIES", "BOYSENBERRIES",
}  # fmt: skip
VEG = {
    "ASPARAGUS", "BEETS", "BROCCOLI", "BRUSSEL SPROUTS", "CABBAGE", "CANTALOUPES", "CARROTS",
    "CAULIFLOWER", "CELERIAC", "CELERY", "CUCUMBERS", "EGGPLANT", "GARLIC", "GOURDS", "GREENS",
    "HERBS", "KOHLRABI", "LEEKS", "LETTUCE", "OKRA", "ONIONS", "PARSNIP", "PEPPERS", "POTATOES",
    "POTATOES SWEET", "PUMPKINS", "RADISHES", "RHUBARB", "RUTABAGA", "SHALLOTS", "SQUASH",
    "TOMATILLOS", "TOMATOES", "TURNIPS", "WATERMELON", "GARDEN COMMERCIAL", "HONEYDEW", "SPINACH",
    "ARTICHOKES", "MUSHROOMS", "MELONS", "CHICORY", "ENDIVE", "ESCAROLE", "HORSERADISH",
}  # fmt: skip
DUAL_VEG_FIELD = {
    "BEANS",
    "PEAS",
    "CORN",
}  # vegetable when Fresh/Processed (sweet corn, snap beans, green peas)
FIELD = {
    "WHEAT", "OATS", "BARLEY", "CORN", "SOYBEANS", "SUGAR BEETS", "RYE", "SORGHUM", "SORGHUM DUAL PURPOSE",
    "CANOLA", "BUCKWHEAT", "FLAX", "MILLET", "SAFFLOWER", "SPELT", "SUNFLOWERS", "TRITICALE", "EINKORN",
    "EMMER", "TEFF", "RICE WILD", "BEANS", "PEAS", "HEMP", "MUSTARD", "LENTILS", "CHICKPEAS", "QUINOA",
}  # fmt: skip
FORAGE = {
    "ALFALFA",
    "BIRDSFOOT/TREFOIL",
    "CLOVER",
    "GRASS",
    "MIXED FORAGE",
    "SORGHUM FORAGE",
    "VETCH",
    "SUNN HEMP",
    "PERENNIAL PEANUTS",
}
NURSERY = {"NURSERY", "CHRISTMAS TREES", "FLOWERS", "SHRUBS/FORBS"}
FORAGE_USES = {"FORAGE", "GRAZING", "SILAGE", "LEFT STANDING"}
COVER_USES = {"COVER ONLY", "GREEN MANURE"}


def norm(s: object) -> str:
    return re.sub(r"\s+", " ", str(s).strip().upper()) if pd.notna(s) else ""


def propose_group(crop: str, crop_type: str, use: str) -> tuple[str, str]:
    """(group, rule) for one crop x type x intended-use combination."""
    c, t, u = norm(crop), norm(crop_type), norm(use)
    if u == "SOD" or c in NURSERY:
        return "NURSERY_HORT", "nursery/Christmas trees/flowers or sod use"
    if c in FRUIT:
        if u == "PROCESSED":
            return "PROCESSED_FRUIT", "fruit, intended use Processed"
        if u in FORAGE_USES | COVER_USES:
            return "OTHER", "fruit crop with forage/cover use (check)"
        return (
            "FRESH_FRUIT",
            "fruit, intended use Fresh/Blank/other (Blank treated as fresh: review)",
        )
    if c in VEG or (c in DUAL_VEG_FIELD and (u in {"FRESH", "PROCESSED"} or "SWEET" in t)):
        if u == "PROCESSED":
            return "PROCESSED_VEG", "vegetable, intended use Processed"
        if u in FORAGE_USES | COVER_USES | {"SEED", "DRY EDIBLE", "GRAIN"}:
            return (
                "FORAGE_PASTURE" if u in FORAGE_USES else "FIELD_CROP"
            ), f"vegetable crop with use {u} (check)"
        return "FRESH_VEG", "vegetable, intended use Fresh/Table/Blank/other"
    if c in FORAGE or u in FORAGE_USES:
        return "FORAGE_PASTURE", "forage crop or forage/grazing/silage use"
    if c in FIELD:
        return "FIELD_CROP", "field crop"
    return "OTHER", "programme, fallow, cover, timber, nuts, hops, ginseng, etc."


def _mi(df: pd.DataFrame, config: Config) -> pd.DataFrame:
    mi = df[df["STATE_CODE"].str.lstrip("0") == config.fsa.michigan_state_code].copy()
    for c in ACRE_COLS:
        mi[c] = pd.to_numeric(mi[c], errors="coerce")
    return mi


NATIONAL: dict[int, dict[str, int]] = {}


def load_final(config: Config) -> dict[int, tuple[str, pd.DataFrame]]:
    out = {}
    for _, r in raw.selected(config, "fsa_snapshot").iterrows():
        df, _ = raw.load(config, r, sheet=config.fsa.sheet, markers=("STATE CODE",))
        y = int(r["fiscal_or_crop_year"])
        # some files pad the sheet with formula-only rows (no state code): count them
        NATIONAL[y] = {
            "national_rows": len(df),
            "padding_rows_no_state": int(df["STATE_CODE"].isna().sum()),
        }
        out[y] = (Path(r["dest_path"]).name, _mi(df, config))
    return out


def cumulative_check(config: Config) -> pd.DataFrame:
    m = raw.manifest(config)
    snaps = m[
        (m["kind"] == "fsa_snapshot")
        & (m["fiscal_or_crop_year"] == str(config.fsa.snapshot_check_year))
    ]
    snap_dates = pd.read_csv(
        config.paths.reports / "discovery" / "fsa_snapshot_choice.csv", dtype=str
    )
    dates = dict(zip(snap_dates["source_path"], snap_dates["snapshot_date"], strict=False))
    rows = []
    for _, r in snaps.iterrows():
        df, _ = raw.load(config, r, sheet=config.fsa.sheet, markers=("STATE CODE",))
        mi = _mi(df, config)
        rows.append(
            {
                "file": Path(r["dest_path"]).name,
                "snapshot_date": dates.get(r["dest_path"], ""),
                "mi_rows": len(mi),
                "mi_planted_acres": round(mi["PLANTED_ACRES"].sum(), 1),
                "mi_failed_acres": round(mi["FAILED_ACRES"].sum(), 1),
                "mi_prevented_acres": round(mi["PREVENTED_ACRES"].sum(), 1),
                "national_rows": len(df),
                "selected_final": r["selected"] == "True",
            }
        )
    out = pd.DataFrame(rows).sort_values("snapshot_date")
    out["rows_non_decreasing"] = out["mi_rows"].diff().fillna(0).ge(0)
    out["planted_non_decreasing"] = out["mi_planted_acres"].diff().fillna(0).ge(-0.5)
    return out


def year_summary(finals: dict[int, tuple[str, pd.DataFrame]], dim: pd.DataFrame) -> pd.DataFrame:
    rows = []
    all_fips = set(dim["county_fips"])
    for y, (name, mi) in sorted(finals.items()):
        fips = mi["STATE_COUNTY_CODE"].astype("string")
        dup = mi.duplicated(subset=CELL_KEY).sum()
        rows.append(
            {
                "crop_year": y,
                "file": name,
                "mi_rows": len(mi),
                "distinct_fips": fips.nunique(),
                "fips_format_ok": bool(fips.str.match(FIPS_RE).all()),
                "fips_not_in_crosswalk": ",".join(sorted(set(fips) - all_fips)),
                "crosswalk_counties_missing": ",".join(sorted(all_fips - set(fips))),
                "state_name_spellings": ",".join(sorted(mi["STATE"].dropna().unique())),
                "county_name_spellings": mi["COUNTY"].nunique(),
                "duplicate_cell_keys": int(dup),
                "planted_acres": round(mi["PLANTED_ACRES"].sum(), 1),
                "failed_acres": round(mi["FAILED_ACRES"].sum(), 1),
                "prevented_acres": round(mi["PREVENTED_ACRES"].sum(), 1),
                "distinct_crops": mi["CROP"].nunique(),
                **NATIONAL.get(y, {}),
            }
        )
    return pd.DataFrame(rows)


def crop_values(finals: dict[int, tuple[str, pd.DataFrame]]) -> pd.DataFrame:
    parts = []
    for y, (_, mi) in finals.items():
        g = (
            mi.groupby(["CROP", "CROP_TYPE", "INTENDED_USE", "IRRIGATION_PRACTICE"], dropna=False)[
                "PLANTED_ACRES"
            ]
            .agg(["size", "sum"])
            .reset_index()
        )
        g["crop_year"] = y
        parts.append(g)
    a = pd.concat(parts)
    out = (
        a.groupby(["CROP", "CROP_TYPE", "INTENDED_USE", "IRRIGATION_PRACTICE"], dropna=False)
        .agg(
            years=("crop_year", "nunique"), rows=("size", "sum"), planted_acres_total=("sum", "sum")
        )
        .reset_index()
    )
    out["planted_acres_per_year"] = (out["planted_acres_total"] / len(finals)).round(1)
    return out.sort_values("planted_acres_total", ascending=False)


def grazing_double_use(finals: dict[int, tuple[str, pd.DataFrame]]) -> pd.DataFrame:
    rows = []
    base = ["STATE_COUNTY_CODE", "CROP", "CROP_TYPE", "IRRIGATION_PRACTICE"]
    for y, (_, mi) in sorted(finals.items()):
        u = mi["INTENDED_USE"].astype("string").str.upper()
        g = mi.assign(_graz=u.eq("GRAZING"), _other=~u.eq("GRAZING"))
        cell = g.groupby(base, dropna=False).agg(
            has_graz=("_graz", "any"), has_other=("_other", "any")
        )
        dual = cell[cell["has_graz"] & cell["has_other"]].index
        gi = g.set_index(base)
        dual_graz = gi.loc[gi.index.isin(dual) & gi["_graz"].to_numpy()]
        gross = mi["PLANTED_ACRES"].sum()
        dup = dual_graz["PLANTED_ACRES"].sum()
        rows.append(
            {
                "crop_year": y,
                "grazing_rows": int(u.eq("GRAZING").sum()),
                "grazing_acres": round(mi.loc[u.eq("GRAZING"), "PLANTED_ACRES"].sum(), 1),
                "dual_use_cells": len(dual),
                "dual_use_grazing_acres": round(dup, 1),
                "acres_gross": round(gross, 1),
                "acres_net": round(gross - dup, 1),
                "double_count_share": round(dup / gross, 4) if gross else None,
            }
        )
    return pd.DataFrame(rows)


def crop_group_map(values: pd.DataFrame) -> pd.DataFrame:
    keys = values[["CROP", "CROP_TYPE", "INTENDED_USE"]].drop_duplicates()
    acres = values.groupby(["CROP", "CROP_TYPE", "INTENDED_USE"], dropna=False)[
        "planted_acres_per_year"
    ].sum()
    rows = []
    for r in keys.itertuples(index=False):
        group, rule = propose_group(r.CROP, r.CROP_TYPE, r.INTENDED_USE)
        rows.append(
            {
                "crop": r.CROP,
                "crop_type": r.CROP_TYPE,
                "intended_use": r.INTENDED_USE,
                "crop_group": group,
                "rule": rule,
                "mi_planted_acres_per_year": round(
                    float(acres.get((r.CROP, r.CROP_TYPE, r.INTENDED_USE), 0.0)), 1
                ),
                "status": "proposed",
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["crop_group", "mi_planted_acres_per_year"], ascending=[True, False]
    )


def legacy_check(config: Config) -> str:
    path = config.paths.legacy / "preprocessed_acreage" / "FSA_MI_2016_2025_Consolidated.csv"
    if not path.exists():
        return (
            f"Not checked: `{path.name}` is not staged (data/legacy is empty; the legacy outputs are on "
            "Drive only). Browser task BT-03 stages it; the check then compares its rows per year with "
            "the final-snapshot counts above (stacking shows as multiples)."
        )
    old = pd.read_csv(path, dtype=str)
    return (
        f"Legacy consolidated file has {len(old)} rows (compare with the per-year final-file rows)."
    )


def run(config: Config) -> dict[str, pd.DataFrame]:
    d = config.paths.reports / "discovery"
    d.mkdir(parents=True, exist_ok=True)
    dim = load_county_dim(_crosswalk(config))
    cum = cumulative_check(config)
    finals = load_final(config)
    ys = year_summary(finals, dim)
    vals = crop_values(finals)
    graz = grazing_double_use(finals)
    cmap = crop_group_map(vals)
    out = {
        "fsa_snapshot_cumulative_2019": cum,
        "fsa_mi_year_summary": ys,
        "fsa_mi_crop_values": vals,
        "fsa_mi_grazing_double_use": graz,
    }
    for k, v in out.items():
        v.to_csv(d / f"{k}.csv", index=False)
    cmap.to_csv(
        config.source.parent / "fsa_crop_group_map.csv"
        if config.source
        else d / "fsa_crop_group_map.csv",
        index=False,
    )
    (d / "fsa_mi_profile.md").write_text(
        render_md(out, cmap, legacy_check(config)), encoding="utf-8"
    )
    return out


def render_md(o: dict[str, pd.DataFrame], cmap: pd.DataFrame, legacy: str) -> str:
    vals = o["fsa_mi_crop_values"]
    crop_tot = vals.groupby("CROP")["planted_acres_per_year"].sum().sort_values(ascending=False)
    hort = crop_tot[
        crop_tot.index.isin(
            ["NURSERY", "CHRISTMAS TREES", "FLOWERS", "SHRUBS/FORBS", "HEMP", "HOPS", "GINSENG"]
        )
    ]
    sod = vals[vals["INTENDED_USE"].astype("string").str.upper() == "SOD"][
        "planted_acres_per_year"
    ].sum()
    grp = (
        cmap.groupby("crop_group")["mi_planted_acres_per_year"]
        .sum()
        .sort_values(ascending=False)
        .rename("acres_per_year")
        .reset_index()
    )
    use = (
        vals.groupby("INTENDED_USE", dropna=False)["planted_acres_per_year"]
        .sum()
        .sort_values(ascending=False)
        .rename("acres_per_year")
        .reset_index()
    )
    lines = [
        "# FSA crop acreage profile, Michigan (S0-5)",
        "",
        "## Snapshots are cumulative (all staged 2019 files)",
        "",
        o["fsa_snapshot_cumulative_2019"].to_markdown(index=False),
        "",
        "## Final snapshot per crop year",
        "",
        o["fsa_mi_year_summary"].to_markdown(index=False),
        "",
        "## Grazing dual use (same acres reported for GRAZING and another use)",
        "",
        o["fsa_mi_grazing_double_use"].to_markdown(index=False),
        "",
        "## Intended use (acres per year, mean over the final files)",
        "",
        use.to_markdown(index=False),
        "",
        "## Proposed crop groups (configs/fsa_crop_group_map.csv, status=proposed)",
        "",
        grp.to_markdown(index=False),
        "",
        "## Nursery, greenhouse, Christmas trees",
        "",
        "FSA lists these Michigan crops (acres per year):",
        "",
        hort.rename("acres_per_year").reset_index().to_markdown(index=False),
        "",
        f"Sod (intended use SOD): {sod:,.1f} acres per year. No greenhouse crop or use exists in FSA; "
        "greenhouse/nursery labour must come from NASS Census horticulture sales instead.",
        "",
        "## Top 40 crops by acres per year",
        "",
        crop_tot.head(40).rename("acres_per_year").reset_index().to_markdown(index=False),
        "",
        "## Legacy consolidated file",
        "",
        legacy,
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="S0-5 FSA profile")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
