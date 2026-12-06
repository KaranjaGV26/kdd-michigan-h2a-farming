"""D47: how much does an early-August FSA snapshot understate a crop year's planted acres?

Crop year 2026 is only available as the 2026-08-01 snapshot, while every earlier crop year
uses its final (latest) snapshot. FSA snapshots are cumulative (S0-5), so an August file is an
undercount. For every earlier crop year that has both an early-August snapshot (Jul 25 - Aug 15)
and a final snapshot, this compares Michigan planted acres by crop group. Nothing is adjusted:
the ratios are reported so the 2026 forecast can be read with them.

Output: reports/features/fsa_snapshot_timing.csv
Run:    uv run python -m h2a_exposure.features.fsa_timing
"""

from __future__ import annotations

import argparse
import logging
from datetime import date
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..discovery.fsa_profile import _mi, propose_group
from ..ingest import raw
from ..utils.logs import setup_logging
from .fsa import GROUPS, key, load_group_map, map_rows

log = logging.getLogger(__name__)


def early_august(d: date) -> bool:
    return (d.month == 7 and d.day >= 25) or (d.month == 8 and d.day <= 15)


def group_acres(config: Config, dest_path: str, gmap: pd.DataFrame) -> pd.Series:
    row = raw.manifest(config).set_index("dest_path").loc[dest_path]
    row = row.copy()
    row["dest_path"] = dest_path
    df, _ = raw.load(config, row, sheet=config.fsa.sheet, markers=("STATE CODE",))
    mi = _mi(df, config)
    # keys that only appear in a non-final snapshot: same rule function that built the map
    k = key(mi["CROP"], mi["CROP_TYPE"], mi["INTENDED_USE"])
    new = mi.loc[~k.isin(gmap["key"]), ["CROP", "CROP_TYPE", "INTENDED_USE"]].drop_duplicates()
    if len(new):
        extra = pd.DataFrame(
            {
                "key": key(new["CROP"], new["CROP_TYPE"], new["INTENDED_USE"]),
                "crop_group": [propose_group(*r)[0] for r in new.itertuples(index=False)],
                "rule": "propose_group (non-final snapshot only)",
            }
        ).drop_duplicates("key")
        gmap = pd.concat([gmap, extra], ignore_index=True)
    d = map_rows(mi, gmap, config.fsa.acre_column)
    return d.groupby("crop_group")["acres"].sum().reindex(GROUPS, fill_value=0.0)


def run(config: Config) -> pd.DataFrame:
    choice = pd.read_csv(config.paths.reports / "discovery" / "fsa_snapshot_choice.csv", dtype=str)
    choice["snapshot_date"] = pd.to_datetime(choice["snapshot_date"]).dt.date
    choice["selected"] = choice["selected"].str.lower() == "true"
    gmap = load_group_map(config.fsa.crop_group_map, config.fsa.blank_use_policy)
    rows = []
    for y, g in choice.groupby("crop_year"):
        aug = g[g["snapshot_date"].map(early_august)].sort_values("snapshot_date")
        final = g[g["selected"]]
        if aug.empty or final.empty or aug["source_path"].iloc[0] == final["source_path"].iloc[0]:
            continue
        a = group_acres(config, aug["source_path"].iloc[0], gmap)
        f = group_acres(config, final["source_path"].iloc[0], gmap)
        for grp in GROUPS:
            rows.append(
                {
                    "crop_year": int(y),
                    "crop_group": grp,
                    "august_snapshot": aug["snapshot_date"].iloc[0],
                    "final_snapshot": final["snapshot_date"].iloc[0],
                    "august_acres": a[grp],
                    "final_acres": f[grp],
                    "august_over_final": a[grp] / f[grp] if f[grp] else float("nan"),
                }
            )
        log.info("crop year %s: August %s vs final %s", y, aug["snapshot_date"].iloc[0],
                 final["snapshot_date"].iloc[0])  # fmt: skip
    out = pd.DataFrame(rows)
    rep = config.paths.reports / "features"
    rep.mkdir(parents=True, exist_ok=True)
    out.round(4).to_csv(rep / "fsa_snapshot_timing.csv", index=False)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Early-August vs final FSA snapshot acres")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
