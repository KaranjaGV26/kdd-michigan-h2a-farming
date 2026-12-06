"""S3-3: wage-rate inputs for the exposure scenarios, read from the staged BT-04 file and checked.

The rates are NOT typed into code or config. They come from one hand-checked file staged by
the human (browser task BT-04): `data/external/<scenarios.aewr_file>`, columns

    effective_date, end_date, rate_type, skill_level, wage_usd, aca_adjustment_usd,
    source_url, checked_by

rate_type is AEWR, OEWS or MI_MIN_WAGE; skill_level is I or II for OEWS rows, else empty.

Validation against the attached H-2A data (same run): for every AEWR row, the most frequent
hourly wage offered by Michigan certified cases that start while that rate is in force must
equal the rate (the AEWR is the legal floor, so most employers offer exactly it). A period
with fewer than `min_cases` cases is reported but not tested. A mismatch stops the run.
OEWS and Michigan minimum-wage rows cannot be checked this way (no case in the window is paid
under them); the report says so.

Outputs: reports/scenarios/rate_inputs.csv, reports/scenarios/aewr_vs_wage_offers.csv
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, RateRef

log = logging.getLogger(__name__)

COLUMNS = [
    "effective_date",
    "end_date",
    "rate_type",
    "skill_level",
    "wage_usd",
    "aca_adjustment_usd",
    "source_url",
    "checked_by",
]
RATE_TYPES = {"AEWR", "OEWS", "MI_MIN_WAGE"}


def rate_path(config: Config) -> Path:
    return config.paths.external / config.scenarios.aewr_file


def load_rates(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is not staged. It is browser task BT-04 (docs/handoffs/browser_tasks.md): "
            "the exposure scenarios need hand-checked rates and none are typed into the code."
        )
    r = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(COLUMNS) - set(r.columns)
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    r = r[COLUMNS].apply(lambda s: s.str.strip())
    r["rate_type"] = r["rate_type"].str.upper()
    r["skill_level"] = r["skill_level"].str.upper()
    bad = set(r["rate_type"]) - RATE_TYPES
    if bad:
        raise ValueError(f"{path.name}: unknown rate_type {sorted(bad)}")
    r["effective_date"] = pd.to_datetime(r["effective_date"], errors="raise").dt.date
    r["end_date"] = pd.to_datetime(r["end_date"].replace("", None), errors="raise").dt.date
    r["wage_usd"] = pd.to_numeric(r["wage_usd"], errors="raise")
    r["aca_adjustment_usd"] = pd.to_numeric(r["aca_adjustment_usd"].replace("", None))
    if (r["wage_usd"] <= 0).any():
        raise ValueError(f"{path.name}: non-positive wage_usd")
    if (r["checked_by"] == "").any():
        raise ValueError(f"{path.name}: every row needs checked_by (hand check, BT-04)")
    oews_skill = r.loc[r["rate_type"] == "OEWS", "skill_level"]
    if not oews_skill.isin(["I", "II"]).all():
        raise ValueError(f"{path.name}: OEWS rows need skill_level I or II")
    return r


def in_force(rates: pd.DataFrame, ref: RateRef) -> float:
    """The single rate of this type / skill level in force on `ref.in_force_on`; anything else stops."""
    on: date = ref.in_force_on
    m = (
        (rates["rate_type"] == ref.rate_type)
        & (rates["skill_level"] == ref.skill_level)
        & (rates["effective_date"] <= on)
        & (rates["end_date"].isna() | (rates["end_date"] >= on))
    )
    hit = rates[m]
    if len(hit) != 1:
        raise ValueError(f"{len(hit)} rates in force for {ref.model_dump()}; need exactly one")
    return float(hit["wage_usd"].iloc[0])


def check_aewr(rates: pd.DataFrame, cases: pd.DataFrame, min_cases: int = 20) -> pd.DataFrame:
    """Each AEWR row vs the wage offers of MI certified cases starting while it is in force."""
    start = pd.to_datetime(cases["start_date"]).dt.date
    rows = []
    for _, r in rates[rates["rate_type"] == "AEWR"].sort_values("effective_date").iterrows():
        end = r["end_date"] if pd.notna(r["end_date"]) else date.max
        c = cases[(start >= r["effective_date"]) & (start <= end)]
        w = c["wage_hourly"].dropna().astype(float).round(2)
        mode = float(w.mode().iloc[0]) if len(w) else np.nan
        at = np.isclose(w, r["wage_usd"], atol=0.005)
        tested = len(w) >= min_cases
        rows.append(
            {
                "effective_date": r["effective_date"],
                "end_date": r["end_date"],
                "aewr_file": r["wage_usd"],
                "cases": len(c),
                "modal_wage_offer": mode,
                "cases_at_aewr_share": round(float(at.mean()), 3) if len(w) else np.nan,
                "tested": tested,
                "match": bool(np.isclose(mode, r["wage_usd"], atol=0.005)) if tested else None,
            }
        )
    out = pd.DataFrame(rows)
    failed = out[out["tested"] & (out["match"] == False)]  # noqa: E712
    if len(failed):
        raise ValueError(f"AEWR file disagrees with the wage offers in the data:\n{failed}")
    return out


def check_oews(
    rates: pd.DataFrame, cases: pd.DataFrame, skill_ii_min_months: int, min_cases: int = 20
) -> pd.DataFrame:
    """Each OEWS row vs the offers of MI certified cases FILED while it is in force (D48).

    The offer is fixed in the job order at filing, so cases are matched by `received_date`
    (not start date) and by skill level (Skill II = required experience >= skill_ii_min_months).
    A period with fewer than `min_cases` filed cases is reported but not tested."""
    filed = pd.to_datetime(cases["received_date"]).dt.date
    months = pd.to_numeric(cases["experience_months"], errors="coerce").astype(float)
    skill = np.where(months.isna(), "", np.where(months >= skill_ii_min_months, "II", "I"))
    rows = []
    oews = rates[rates["rate_type"] == "OEWS"].sort_values(["skill_level", "effective_date"])
    for _, r in oews.iterrows():
        end = r["end_date"] if pd.notna(r["end_date"]) else date.max
        c = cases[(filed >= r["effective_date"]) & (filed <= end) & (skill == r["skill_level"])]
        w = c["wage_hourly"].dropna().astype(float).round(2)
        mode = float(w.mode().iloc[0]) if len(w) else np.nan
        tested = len(w) >= min_cases
        rows.append(
            {
                "effective_date": r["effective_date"],
                "end_date": r["end_date"],
                "skill_level": r["skill_level"],
                "oews_file": r["wage_usd"],
                "aca_adjusted": round(r["wage_usd"] + (r["aca_adjustment_usd"] or 0), 2),
                "cases_filed": len(c),
                "modal_wage_offer": mode,
                "cases_at_rate_share": round(
                    float(np.isclose(w, r["wage_usd"], atol=0.005).mean()), 3
                )
                if len(w)
                else np.nan,
                "cases_at_aca_adjusted_share": round(
                    float(
                        np.isclose(
                            w, r["wage_usd"] + (r["aca_adjustment_usd"] or 0), atol=0.005
                        ).mean()
                    ),
                    3,
                )
                if len(w)
                else np.nan,
                "tested": tested,
                "match": bool(np.isclose(mode, r["wage_usd"], atol=0.005)) if tested else None,
            }
        )
    out = pd.DataFrame(rows)
    failed = out[out["tested"] & (out["match"] == False)]  # noqa: E712
    if len(failed):
        raise ValueError(f"OEWS rows disagree with the wage offers in the data:\n{failed}")
    return out


def scenario_rates(rates: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Floor per scenario and skill level = the highest of its listed rates in force."""
    rows = []
    for name, d in config.scenarios.definitions.items():
        for skill, refs in [("I", d.skill_i), ("II", d.skill_ii)]:
            vals = [in_force(rates, ref) for ref in refs]
            rows.append(
                {
                    "scenario": name,
                    "skill_level": skill,
                    "floor_usd": max(vals),
                    "from": " | ".join(
                        f"{ref.rate_type}{(' ' + ref.skill_level) if ref.skill_level else ''} "
                        f"on {ref.in_force_on}: {v:.2f}"
                        for ref, v in zip(refs, vals, strict=True)
                    ),
                    "description": d.description,
                }
            )
    return pd.DataFrame(rows)
