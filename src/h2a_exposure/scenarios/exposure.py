"""S3-4: county H-2A wage bill under scenarios A / B / C, and the exposure ranking.

Base: the certified Michigan cases of the base crop year (default: the last complete crop
year), placed at their primary worksite county. Worker-hours of a case =
workers certified x weekly hours x season weeks (Sprint 1, `worker_hours`).

Skill level of a case: Skill I if it requires fewer than `h2a.skill_ii_min_experience_months`
months of experience, else Skill II (field `experience_months`).

Wage bill under scenario s (D40, PROVISIONAL):
    bill_s(county) = hours_I x floor_s(I) + hours_II x floor_s(II)
i.e. every certified hour paid at the scenario's wage floor. This isolates the effect of the
rule; actual offers above the floor are reported separately (`bill_offered`, base-year wage
offers) and are not part of the scenario comparison. Exposure = bill_s - bill_A, also relative
to the county's hired-labor expense in the NASS Census used for the base year.

Data-side table (always written): reports/scenarios/exposure_hours.csv
With the BT-04 rates staged: reports/scenarios/exposure.csv, scenario_rates.csv,
                             aewr_vs_wage_offers.csv
Run:  uv run python -m h2a_exposure.scenarios.exposure
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.logs import setup_logging
from . import inputs

log = logging.getLogger(__name__)


def base_year(panel: pd.DataFrame, config: Config) -> int:
    if config.scenarios.base_crop_year is not None:
        return config.scenarios.base_crop_year
    return int(panel.loc[panel["h2a_year_truncated"] == 0, "crop_year"].max())


def hours_by_county(cases: pd.DataFrame, year: int, min_exp_months: int) -> pd.DataFrame:
    c = cases[cases["crop_year"] == year].copy()
    exp = pd.to_numeric(c["experience_months"], errors="coerce")
    c["skill"] = np.where(exp.isna(), "unknown", np.where(exp < min_exp_months, "I", "II"))
    c["hours"] = c["worker_hours"].astype(float)
    c["offered"] = c["hours"] * c["wage_hourly"].astype(float)
    g = c.pivot_table(
        index="county_fips", columns="skill", values="hours", aggfunc="sum", fill_value=0.0
    )
    g = g.reindex(columns=["I", "II", "unknown"], fill_value=0.0)
    g.columns = ["hours_skill_i", "hours_skill_ii", "hours_skill_unknown"]
    g["cases"] = c.groupby("county_fips").size()
    g["workers_certified"] = c.groupby("county_fips")["workers_certified"].sum()
    g["bill_offered"] = c.groupby("county_fips")["offered"].sum(min_count=1)
    g["cases_wage_missing"] = c.groupby("county_fips")["wage_hourly"].apply(
        lambda s: int(s.isna().sum())
    )
    assert np.isclose(
        g[["hours_skill_i", "hours_skill_ii", "hours_skill_unknown"]].sum().sum(), c["hours"].sum()
    )
    return g.reset_index().assign(crop_year=year)


def exposure(hours: pd.DataFrame, floors: pd.DataFrame, labor_expense: pd.Series) -> pd.DataFrame:
    if (hours["hours_skill_unknown"] > 0).any():
        raise ValueError("cases without experience_months: decide their skill level first")
    out = hours.set_index("county_fips").copy()
    f = floors.pivot(index="scenario", columns="skill_level", values="floor_usd")
    for s in f.index:
        out[f"bill_{s}"] = (
            out["hours_skill_i"] * f.loc[s, "I"] + out["hours_skill_ii"] * f.loc[s, "II"]
        )
    for s in [x for x in f.index if x != "A"]:
        out[f"change_{s}_vs_A"] = out[f"bill_{s}"] - out["bill_A"]
        out[f"change_{s}_vs_A_pct"] = out[f"change_{s}_vs_A"] / out["bill_A"] * 100
    out["nass_hired_labor_expense"] = labor_expense.reindex(out.index)
    for s in [x for x in f.index if x != "A"]:
        out[f"change_{s}_vs_A_share_of_labor_expense"] = (
            out[f"change_{s}_vs_A"] / out["nass_hired_labor_expense"]
        )
    return out.reset_index()


def run(config: Config) -> pd.DataFrame:
    panel = pd.read_parquet(config.paths.processed / "panel.parquet")
    cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
    year = base_year(panel, config)
    hours = hours_by_county(cases, year, config.h2a.skill_ii_min_experience_months)
    rep = config.paths.reports / "scenarios"
    rep.mkdir(parents=True, exist_ok=True)
    hours.round(2).to_csv(rep / "exposure_hours.csv", index=False)
    log.info("base crop year %d: %d counties with H-2A hours", year, len(hours))
    rates = inputs.load_rates(inputs.rate_path(config))  # stops here until BT-04 is staged
    check = inputs.check_aewr(rates, cases)
    check.to_csv(rep / "aewr_vs_wage_offers.csv", index=False)
    oews = inputs.check_oews(rates, cases, config.h2a.skill_ii_min_experience_months)
    oews.to_csv(rep / "oews_vs_wage_offers.csv", index=False)
    floors = inputs.scenario_rates(rates, config)
    floors.to_csv(rep / "scenario_rates.csv", index=False)
    lab = panel[panel["crop_year"] == year].set_index("county_fips")["nass_hired_labor_expense"]
    out = exposure(hours, floors, lab)
    out.round(4).to_csv(rep / "exposure.csv", index=False)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="County H-2A wage bill under scenarios A/B/C")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
