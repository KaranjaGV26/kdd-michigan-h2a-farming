"""S1-2: harmonized Michigan H-2A case table, one row per certified case (FY2016-FY2025).

Rules (CLAUDE.md, decisions log):
  * Michigan = worksite state only; certified = status contains CERTIFICATION (upper-cased).
  * One master row per CASE_NUMBER: FY2016-19 the first PRIMARY/PRMARY row, FY2020+ the
    first row. Sub rows are never summed.
  * crop_year = calendar year of the employment start date (FY2020+ falls back to
    EMPLOYMENT_BEGIN_DATE), never the DOL fiscal year.
  * No imputation: missing values stay NaN; FY2016-19 fields that only exist from FY2020
    (labor contractor, worksite address) are NaN, not 0.

Outputs:
  data/interim/h2a/h2a_mi_cases.parquet (+ .meta.json sidecar)
  reports/harmonize/h2a_mi_cases_waterfall.csv
Run:  uv run python -m h2a_exposure.harmonize.h2a
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..data_io import write_table
from ..ingest import h2a as ingest
from ..provenance import build_metadata, write_metadata
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall
from .fields import FieldMap, canonical, to_date, to_number

log = logging.getLogger(__name__)

HOURLY_UNITS = ("HOUR", "HR", "HOURLY", "PER HOUR")
# Kept from the canonical fields, in this order; derived columns follow.
KEEP = [
    "case_number",
    "case_status",
    "employer_name",
    "employer_state",
    "worksite_state",
    "worksite_county",
    "worksite_city",
    "worksite_postal_code",
    "worksite_address",
    "job_title",
    "soc_code",
    "naics_code",
    "basic_wage_rate",
    "basic_wage_unit",
    "experience_months",
    "n_worksite_records",
    "n_addendum_a_records",
]


def upper(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().str.upper()


def master_rows(can: pd.DataFrame, fy: int) -> tuple[pd.Series, dict[str, int]]:
    """Boolean mask of one master row per case_number, with diagnostics."""
    case = can["case_number"]
    info: dict[str, int] = {}
    if fy <= 2019:
        # first primary row (raw values: PRI; PRIMARY/PRMARY also accepted); a case without a PRI row keeps its first row (counted)
        msi = upper(can["master_sub_indicator"])
        is_pri = msi.str.match(r"PRI|PRMARY").fillna(False).astype(bool)  # PRI, PRIMARY, PRMARY
        order = pd.DataFrame({"case": case, "not_pri": ~is_pri}).sort_values(
            "not_pri", kind="stable"
        )
        keep = ~order["case"].duplicated(keep="first")
        mask = keep.reindex(can.index).fillna(False).astype(bool)
        pri_per_case = is_pri.groupby(case).sum()
        info["cases_without_primary_row"] = int((pri_per_case == 0).sum())
        info["cases_with_multiple_primary_rows"] = int((pri_per_case > 1).sum())
    else:
        mask = ~case.duplicated(keep="first")
    info["duplicate_case_rows"] = int(case.duplicated().sum())
    return mask.astype(bool), info


def select_mi_certified(can: pd.DataFrame, fy: int, config: Config, wf: Waterfall) -> pd.DataFrame:
    """MI worksite -> certified -> one master row per case, each step in the waterfall."""
    n0 = len(can)
    mi = upper(can["worksite_state"]).isin(config.h2a.michigan_values).fillna(False).astype(bool)
    wf.add(f"FY{fy} all rows", n0, n0, "national file", fiscal_year=fy)
    wf.add(f"FY{fy} MI worksite", n0, int(mi.sum()), "worksite state not Michigan", fiscal_year=fy)
    sub = can[mi]
    cert = (
        upper(sub["case_status"])
        .str.contains(config.h2a.certified_substring, regex=False)
        .fillna(False)
        .astype(bool)
    )
    wf.add(
        f"FY{fy} certified", len(sub), int(cert.sum()), "status lacks CERTIFICATION", fiscal_year=fy
    )
    sub = sub[cert]
    mask, info = master_rows(sub, fy)
    out = sub[mask].copy()
    wf.add(
        f"FY{fy} one row per case",
        len(sub),
        len(out),
        "sub/duplicate rows of a case",
        fiscal_year=fy,
        **info,
    )
    return out


def derive(m: pd.DataFrame, fy: int, config: Config) -> pd.DataFrame:
    """Typed and derived columns; nothing is imputed."""
    start = to_date(m["employment_start_date"])
    end = to_date(m["employment_end_date"])
    if fy >= 2020:
        start = start.fillna(to_date(m["employment_begin_date"]))
        end = end.fillna(to_date(m["employment_finish_date"]))
    out = m[[c for c in KEEP if c in m.columns]].copy()
    out.insert(0, "fiscal_year", fy)
    out["start_date"] = start
    out["end_date"] = end
    # filing date (field map: received_date); the wage offer is set when the job order is filed
    out["received_date"] = (
        to_date(m["received_date"])
        if "received_date" in m.columns
        else pd.Series(pd.NaT, index=m.index)
    )
    out["crop_year"] = start.dt.year.astype("Int64")
    out["workers_certified"] = to_number(m["workers_certified"])
    out["workers_requested"] = to_number(m["workers_requested"])
    out["weekly_hours"] = to_number(m["weekly_hours"])
    weeks = (end - start).dt.days / 7
    out["season_weeks"] = weeks.where(weeks > 0)
    out["worker_hours"] = out["workers_certified"] * out["weekly_hours"] * out["season_weeks"]
    wage = to_number(m["basic_wage_rate"])
    hourly = upper(m["basic_wage_unit"]).isin(HOURLY_UNITS).fillna(False).astype(bool)
    out["wage_hourly"] = wage.where(hourly)
    out["experience_months"] = to_number(m["experience_months"])
    out["n_worksite_records"] = to_number(m["n_worksite_records"])
    flag = upper(m["labor_contractor_flag"]) if fy >= 2020 else pd.Series(pd.NA, index=m.index)
    out["labor_contractor"] = flag.map({"Y": 1.0, "N": 0.0}).astype("Float64")
    return out


def add_window_flags(cases: pd.DataFrame, fiscal_years: list[int]) -> pd.DataFrame:
    """Crop year y is complete only if FY y and FY y+1 are loaded (`h2a_year_truncated`)."""
    loaded = set(fiscal_years)
    cy = cases["crop_year"]
    complete = cy.map(lambda y: pd.notna(y) and y in loaded and (y + 1) in loaded)
    out = cases.copy()
    out["h2a_year_truncated"] = (~complete.astype(bool)).astype("int8")
    out["crop_year_outside_window"] = (~cy.isin(sorted(loaded))).fillna(True).astype("int8")
    return out


def check_invariants(cases: pd.DataFrame) -> None:
    dup = cases.duplicated(["fiscal_year", "case_number"]).sum()
    assert dup == 0, f"{dup} duplicate (fiscal_year, case_number) rows"
    assert (cases["workers_certified"].dropna() >= 0).all(), "negative certified workers"
    assert cases["start_date"].notna().mean() > 0.99, "start date parsed for under 99% of cases"


def build(config: Config, mains: dict[int, pd.DataFrame]) -> tuple[pd.DataFrame, Waterfall]:
    fmap = FieldMap.load(config.h2a.field_map)
    wf = Waterfall("h2a_mi_cases")
    parts = []
    for fy, df in sorted(mains.items()):
        can, _used = canonical(df, fmap, fy)
        parts.append(derive(select_mi_certified(can, fy, config, wf), fy, config))
    cases = add_window_flags(pd.concat(parts, ignore_index=True), sorted(mains))
    # a case number appearing in two fiscal years is kept in both (re-filed), but counted
    cross = int(cases["case_number"].duplicated().sum())
    wf.add("all FY stacked", len(cases), len(cases), "no rows removed", cross_fy_repeat_cases=cross)
    check_invariants(cases)
    return cases, wf


def run(config: Config) -> pd.DataFrame:
    mains = ingest.load_main(config)
    cases, wf = build(config, mains)
    out = config.paths.interim / "h2a" / "h2a_mi_cases.parquet"
    write_table(cases, out)
    rows = ingest.selected_rows(config, "main")
    write_metadata(
        out,
        build_metadata(
            config,
            stage="harmonize.h2a",
            inputs=[Path(p) for p in rows["dest_path"]],
            extra={
                "rows": len(cases),
                "workers_certified": float(cases["workers_certified"].sum()),
            },
        ),
    )
    wf.save(config.paths.reports / "harmonize" / "h2a_mi_cases_waterfall.csv")
    log.info(
        "wrote %s: %d cases, %.0f certified workers",
        out,
        len(cases),
        cases["workers_certified"].sum(),
    )
    return cases


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Harmonized Michigan H-2A case table")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
