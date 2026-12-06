"""S0-4/S0-5 anchors: reproduce the team-verified counts (expected / observed / pass).

A mismatch means a loader behaves differently from the one the team verified. Inputs
that are not staged yet are reported as PENDING, never as PASS.
Writes reports/discovery/anchors_check.csv.  Run:  uv run python -m h2a_exposure.discovery.anchors
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..ingest import raw
from ..utils.logs import setup_logging
from .h2a_profile import build_profiles, load_h2a, upper

log = logging.getLogger(__name__)


def _row(
    check: str, expected: Any, observed: Any, tol: float = 0.0, note: str = ""
) -> dict[str, Any]:
    if observed is None:
        result = "PENDING"
    elif isinstance(expected, float) or tol:
        result = "PASS" if abs(float(observed) - float(expected)) <= tol else "FAIL"
    else:
        result = "PASS" if observed == expected else "FAIL"
    return {
        "check": check,
        "expected": expected,
        "observed": observed,
        "result": result,
        "note": note,
    }


def h2a_anchors(config: Config) -> list[dict[str, Any]]:
    a = config.discovery.anchors
    files = load_h2a(config, with_addb=False)
    prof = build_profiles(config, files)
    out: list[dict[str, Any]] = []

    for fy, exp in a["main_rows"].items():
        df = files.main.get(int(fy))
        out.append(
            _row(
                f"main rows FY{fy}",
                int(exp),
                None if df is None else len(df),
                note="" if df is not None else "file not staged (browser task BT-01)",
            )
        )
    for key, exp in a["addendum_a_rows"].items():
        fy, _, form = str(key).partition("_")
        df = files.adda.get((int(fy), form or "only"))
        out.append(
            _row(
                f"Addendum A rows FY{key}",
                int(exp),
                None if df is None else len(df),
                note="" if df is not None else "file not staged (browser task BT-01)",
            )
        )

    p19 = prof[2019]
    mi19 = p19.can[p19.mi]
    out.append(_row("FY2019 MI worksite rows", a["fy2019_mi_rows"], len(mi19)))
    out.append(
        _row("FY2019 MI worksite cases", a["fy2019_mi_cases"], mi19["case_number"].nunique())
    )
    st = (
        upper(mi19["case_status"])
        .str.replace("DETERMINATION ISSUED - ", "", regex=False)
        .value_counts()
    )
    for status, exp in a["fy2019_mi_status"].items():
        out.append(_row(f"FY2019 MI status {status}", exp, int(st.get(status, 0))))
    out.append(
        _row(
            "FY2019 MI certified-type rows",
            a["fy2019_mi_certified_rows"],
            int((p19.mi & p19.cert).sum()),
        )
    )

    years = range(2020, 2026)
    out.append(
        _row("FY2020-25 national rows", a["fy2020_2025_rows"], sum(len(prof[y].can) for y in years))
    )
    out.append(
        _row(
            "FY2020-25 MI worksite rows",
            a["fy2020_2025_mi_rows"],
            sum(int(prof[y].mi.sum()) for y in years),
        )
    )
    out.append(
        _row(
            "FY2020-25 MI certified rows",
            a["fy2020_2025_mi_certified"],
            sum(int((prof[y].mi & prof[y].cert).sum()) for y in years),
        )
    )
    out.append(
        _row(
            "FY2020-25 MI one row per case",
            a["fy2020_2025_mi_cases"],
            sum(len(prof[y].mi_cert_master) for y in years),
        )
    )
    out.append(
        _row(
            "FY2020-25 MI certified workers",
            a["fy2020_2025_mi_workers"],
            int(sum(prof[y].mi_cert_master["workers_certified_num"].sum() for y in years)),
        )
    )

    for fy, exp in a["addendum_a_case_share"].items():
        fy = int(fy)
        cases = set(prof[fy].mi_cert_master["case_number"])
        adda_cases: set[str] = set()
        for (y, _form), df in files.adda.items():
            if y == fy:
                adda_cases |= set(df["CASE_NUMBER"].dropna())
        share = round(len(cases & adda_cases) / len(cases), 2)
        out.append(_row(f"MI case share with Addendum A FY{fy}", float(exp), share, tol=0.005))
    return out


def fsa_anchors(config: Config) -> list[dict[str, Any]]:
    a = config.discovery.anchors["fsa_2019_mi_rows"]
    m = raw.manifest(config)
    snaps = m[(m["kind"] == "fsa_snapshot") & (m["fiscal_or_crop_year"] == "2019")]
    out = []
    for token, exp in a.items():
        hit = snaps[snaps["dest_path"].str.contains(f"_{token}.xlsx", regex=False)]
        if hit.empty:
            out.append(_row(f"FSA 2019 MI rows ({token})", exp, None, note="snapshot not staged"))
            continue
        df, _ = raw.load(config, hit.iloc[0], sheet=config.fsa.sheet, markers=("STATE CODE",))
        n = int((df["STATE_CODE"].str.lstrip("0") == config.fsa.michigan_state_code).sum())
        out.append(_row(f"FSA 2019 MI rows ({token})", int(exp), n))
    return out


def run(config: Config) -> pd.DataFrame:
    df = pd.DataFrame(h2a_anchors(config) + fsa_anchors(config))
    path = config.paths.reports / "discovery" / "anchors_check.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    log.info("anchors: %s", df["result"].value_counts().to_dict())
    for r in df[df["result"] != "PASS"].itertuples():
        log.warning(
            "%s %s: expected %s observed %s %s", r.result, r.check, r.expected, r.observed, r.note
        )
    return df


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="anchor checks")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
