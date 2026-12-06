"""S0-8 evidence: panel window sizes, active counties, worker-hours unit check, job titles.

Uses the S0-4 profiles (no modelling). County per case for this evidence only:
county text -> FIPS, else ZIP -> FIPS (the real geocoding cascade is Sprint 1 work).
Outputs (reports/discovery/): panel_window.csv, panel_county_years.csv,
worker_hours_check.csv, h2a_mi_job_titles.csv
Run:  uv run python -m h2a_exposure.discovery.feasibility
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..geo.county import clean_zip, load_county_dim, name_to_fips, norm_county, zip_to_county_norm
from ..harmonize.fields import to_date, to_number
from ..utils.logs import setup_logging
from .h2a_profile import _crosswalk, build_profiles, load_h2a, upper

log = logging.getLogger(__name__)


def mi_cases(config: Config) -> pd.DataFrame:
    files = load_h2a(config, with_addb=False)
    prof = build_profiles(config, files)
    dim = load_county_dim(_crosswalk(config))
    lookup = name_to_fips(dim)
    parts = []
    for fy, p in prof.items():
        m = p.mi_cert_master.copy()
        fips_text = m["worksite_county"].map(norm_county).map(lookup)
        fips_zip = m["worksite_postal_code"].map(clean_zip).map(zip_to_county_norm).map(lookup)
        m["county_fips"] = fips_text.fillna(fips_zip)
        m["geo_method"] = np.where(
            fips_text.notna(), "county_text", np.where(fips_zip.notna(), "zip", "unresolved")
        )
        end = to_date(m["employment_end_date"])
        if fy >= 2020:
            end = end.fillna(to_date(m["employment_finish_date"]))
        m["end_date"] = end
        parts.append(m)
    return pd.concat(parts, ignore_index=True)


def panel_window(
    cases: pd.DataFrame, config: Config, last_complete_crop_year: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cy = (
        cases.dropna(subset=["county_fips", "crop_year"])
        .groupby(["county_fips", "crop_year"])
        .agg(cases=("case_number", "size"), workers=("workers_certified_num", "sum"))
        .reset_index()
    )
    rows = []
    for name, (y0, y1) in {
        "2016-2025": (2016, 2025),
        "2017-2025": (2017, 2025),
        "2019-2025": (2019, 2025),
        "2016-2024 (complete crop years only)": (2016, last_complete_crop_year),
        "2019-2024 (complete crop years only)": (2019, last_complete_crop_year),
    }.items():
        w = cy[(cy["crop_year"] >= y0) & (cy["crop_year"] <= y1)]
        years = y1 - y0 + 1
        active = w["county_fips"].nunique()
        per_year = w.groupby("crop_year")["county_fips"].nunique()
        heavy = w.groupby("county_fips")["workers"].mean()
        rows.append(
            {
                "window": name,
                "crop_years": years,
                "county_years_spine": 83 * years,
                "county_years_with_h2a": len(w),
                "share_county_years_positive": round(len(w) / (83 * years), 3),
                "counties_ever_active": active,
                "counties_active_every_year": int(
                    (w.groupby("county_fips")["crop_year"].nunique() == years).sum()
                ),
                "active_counties_per_year_min": int(per_year.min()),
                "active_counties_per_year_max": int(per_year.max()),
                "counties_mean_ge_100_workers": int((heavy >= 100).sum()),
                "workers_total": float(w["workers"].sum()),
            }
        )
    return pd.DataFrame(rows), cy


def worker_hours(cases: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for fy, m in cases.groupby("fiscal_year"):
        hrs = to_number(m["weekly_hours"])
        weeks = (m["end_date"] - m["start_date"]).dt.days / 7
        wh = m["workers_certified_num"] * hrs * weeks
        rows.append(
            {
                "fiscal_year": fy,
                "cases": len(m),
                "weekly_hours_missing": int(hrs.isna().sum()),
                "weekly_hours_p05": hrs.quantile(0.05),
                "weekly_hours_median": hrs.median(),
                "weekly_hours_p95": hrs.quantile(0.95),
                "weekly_hours_gt_80": int((hrs > 80).sum()),
                "season_weeks_median": round(weeks.median(), 1),
                "season_weeks_p95": round(weeks.quantile(0.95), 1),
                "season_weeks_gt_52": int((weeks > 52).sum()),
                "season_weeks_le_0": int((weeks <= 0).sum()),
                "hours_per_worker_median": round((hrs * weeks).median(), 0),
                "worker_hours_total_millions": round(wh.sum() / 1e6, 2),
                "worker_hours_null_cases": int(wh.isna().sum()),
            }
        )
    return pd.DataFrame(rows)


def job_titles(cases: pd.DataFrame) -> pd.DataFrame:
    t = upper(cases["job_title"]).fillna("<NULL>")
    g = (
        cases.assign(title=t)
        .groupby("title")
        .agg(cases=("case_number", "size"), workers=("workers_certified_num", "sum"))
    )
    g["case_share"] = (g["cases"] / g["cases"].sum()).round(4)
    out = g.sort_values("cases", ascending=False).reset_index()
    crop_words = (
        r"BLUEBERR|CUCUMBER|APPLE|ASPARAGUS|SQUASH|CHERR|TOMATO|STRAWBERR|PICKLE|NURSERY|GREENHOUSE"
    )
    out["mentions_crop"] = out["title"].str.contains(crop_words, regex=True)
    return out


def run(config: Config) -> dict[str, pd.DataFrame]:
    cases = mi_cases(config)
    staged_fy = set(cases["fiscal_year"].unique())
    # crop year y is complete only if FY y and FY y+1 are both loaded
    complete = [y for y in range(2016, 2027) if y in staged_fy and (y + 1) in staged_fy]
    last_complete = max(complete)
    win, cy = panel_window(cases, config, last_complete)
    wh = worker_hours(cases)
    jt = job_titles(cases)
    geo = cases.groupby(["fiscal_year", "geo_method"]).size().unstack(fill_value=0).reset_index()
    d = config.paths.reports / "discovery"
    out = {
        "panel_window": win,
        "panel_county_years": cy,
        "worker_hours_check": wh,
        "h2a_mi_job_titles": jt,
        "geo_method_counts": geo,
    }
    for k, v in out.items():
        v.to_csv(d / f"{k}.csv", index=False)
    log.info("complete crop years: %s (last %d)", complete, last_complete)
    log.info("panel windows:\n%s", win.to_string(index=False))
    log.info(
        "job titles mentioning a crop: %.1f%% of MI cases",
        100 * jt.loc[jt["mentions_crop"], "cases"].sum() / jt["cases"].sum(),
    )
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="S0-8 feasibility evidence")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
