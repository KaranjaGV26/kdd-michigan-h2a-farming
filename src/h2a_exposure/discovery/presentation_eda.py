"""Descriptive EDA behind the Dec 7 presentation (H1 / H2 first look, trend, scenarios).

Not a model: a through-the-origin ratio of workers on fruit + vegetable acres, county
correlations, and statewide wage-bill scenarios from FY2025 offered worker-hours.
Inputs: reports/discovery/panel_county_years.csv, worker_hours_check.csv (from
discovery.feasibility), FSA final snapshots, configs/fsa_crop_group_map.csv.
Output: reports/discovery/presentation_eda.json
Run:  uv run python -m h2a_exposure.discovery.presentation_eda
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..ingest import raw
from ..utils.logs import setup_logging
from .fsa_profile import norm
from .h2a_profile import _crosswalk

log = logging.getLogger(__name__)

# 2026 Michigan rates, US DOL OFLC AEWR table (flag.dol.gov); share of Skill I positions from
# MSU Extension, H1 FY2026 (73.6%). Scenario inputs move to data/external/aewr/ in Sprint 3.
SKILL_I, SKILL_II, MI_MIN_2027, AEWR_2025, SKILL_I_SHARE = 13.78, 17.47, 15.00, 18.15, 0.736


def compute(cfg: Config) -> dict[str, Any]:
    res: dict[str, Any]
    gm = pd.read_csv(
        cfg.h2a.field_map.parent / "fsa_crop_group_map.csv", dtype=str, keep_default_na=False
    )
    gm["k"] = gm.crop.map(norm) + "|" + gm.crop_type.map(norm) + "|" + gm.intended_use.map(norm)
    gmap = dict(zip(gm.k, gm.crop_group, strict=True))
    parts = []
    for _, r in raw.selected(cfg, "fsa_snapshot").iterrows():
        y = int(r.fiscal_or_crop_year)
        df, _ = raw.load(cfg, r, sheet=cfg.fsa.sheet, markers=("STATE CODE",))
        mi = df[df.STATE_CODE.astype(str).str.lstrip("0") == "26"].copy()
        mi["county_fips"] = "26" + mi.COUNTY_CODE.astype(str).str.zfill(3)
        mi["acres"] = pd.to_numeric(mi.PLANTED_ACRES, errors="coerce")
        k = mi.CROP.map(norm) + "|" + mi.CROP_TYPE.map(norm) + "|" + mi.INTENDED_USE.map(norm)
        mi["group"] = k.map(gmap).fillna("OTHER")
        g = mi.groupby(["county_fips", "group"]).acres.sum().unstack(fill_value=0).reset_index()
        g["crop_year"] = y
        parts.append(g)
    fsa = pd.concat(parts).fillna(0)
    fsa["fruit_veg"] = fsa[["FRESH_FRUIT", "PROCESSED_FRUIT", "FRESH_VEG", "PROCESSED_VEG"]].sum(
        axis=1
    )
    fsa["field"] = fsa["FIELD_CROP"]
    dim = pd.read_csv(_crosswalk(cfg), dtype=str)
    dim["county_fips"] = dim.county_fips.str.zfill(5)
    spine = pd.MultiIndex.from_product(
        [dim.county_fips, range(2016, 2026)], names=["county_fips", "crop_year"]
    ).to_frame(index=False)
    h = pd.read_csv(
        cfg.paths.reports / "discovery" / "panel_county_years.csv", dtype={"county_fips": str}
    )
    p = spine.merge(h, how="left").merge(
        fsa[["county_fips", "crop_year", "fruit_veg", "field", "NURSERY_HORT"]], how="left"
    )
    p["workers"] = p.workers.fillna(0)  # observed year, no cases = structural 0
    p = p.merge(dim[["county_fips", "county_key"]])
    w = p[p.crop_year.between(2016, 2024)]  # complete crop years
    c = w.dropna(subset=["fruit_veg"])
    res = {
        "n_county_years": len(c),
        "corr_workers_fruitveg": round(c.workers.corr(c.fruit_veg), 3),
        "corr_workers_field": round(c.workers.corr(c.field), 3),
        "spearman_fruitveg": round(c.workers.corr(c.fruit_veg, method="spearman"), 3),
        "spearman_field": round(c.workers.corr(c.field, method="spearman"), 3),
    }
    # per-county means 2022-2024 for the scatter
    m = (
        w[w.crop_year >= 2022]
        .groupby(["county_fips", "county_key"])
        .agg(
            workers=("workers", "mean"),
            fruit_veg=("fruit_veg", "mean"),
            field=("field", "mean"),
            nursery=("NURSERY_HORT", "mean"),
        )
        .reset_index()
    )
    m = m.dropna(subset=["fruit_veg"])
    # simple through-origin ratio fit on fruit/veg acres (descriptive only, not the model)
    beta = (m.workers * m.fruit_veg).sum() / (m.fruit_veg**2).sum()
    m["expected"] = beta * m.fruit_veg
    m["gap"] = m.workers - m.expected
    res["workers_per_1000_fv_acres"] = round(beta * 1000, 1)
    top_gap = m.sort_values("gap", ascending=False).head(6)
    res["top_gap"] = (
        top_gap[["county_key", "workers", "fruit_veg", "expected", "gap", "nursery"]]
        .round(0)
        .to_dict("records")
    )
    res["scatter"] = m[["county_key", "workers", "fruit_veg", "field"]].round(0).to_dict("records")
    # top counties 2024
    t = w[w.crop_year == 2024].sort_values("workers", ascending=False).head(10)
    res["top2024"] = t[["county_key", "workers"]].to_dict("records")
    # statewide trend by crop year (complete years) + 2025 truncated
    tr = p.groupby("crop_year").workers.sum()
    res["trend_crop_year"] = {int(k): int(v) for k, v in tr.items()}
    res["active_counties"] = {
        int(k): int(v)
        for k, v in p[p.workers > 0].groupby("crop_year").county_fips.nunique().items()
    }
    # worker-hours FY2025 and scenarios
    wh = pd.read_csv(cfg.paths.reports / "discovery" / "worker_hours_check.csv")
    hrs = float(wh.loc[wh.fiscal_year == 2025, "worker_hours_total_millions"].iloc[0]) * 1e6
    sI, sII, mw27, aewr25, share1 = SKILL_I, SKILL_II, MI_MIN_2027, AEWR_2025, SKILL_I_SHARE
    A = hrs * aewr25
    B = hrs * (share1 * sI + (1 - share1) * sII)
    C = hrs * (share1 * max(sI, mw27) + (1 - share1) * sII)
    res["scenarios"] = {"hours": hrs, "A": A, "B": B, "C": C}
    return res


def run(config: Config) -> dict[str, Any]:
    res = compute(config)
    path = config.paths.reports / "discovery" / "presentation_eda.json"
    path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    log.info(
        "H1: r(workers, fruit+veg)=%s, r(workers, field)=%s; scenarios A/B/C ($M) = %.0f / %.0f / %.0f",
        res["corr_workers_fruitveg"],
        res["corr_workers_field"],
        res["scenarios"]["A"] / 1e6,
        res["scenarios"]["B"] / 1e6,
        res["scenarios"]["C"] / 1e6,
    )
    return res


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="EDA behind the Dec 7 presentation")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
