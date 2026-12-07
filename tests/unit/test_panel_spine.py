"""S2-4/S2-6: spine joins keep rows, refuse duplicate keys and column clashes; invariants."""

from __future__ import annotations

import pandas as pd
import pytest

from h2a_exposure.panel import spine


def _dim() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "county_fips": ["26001", "26003"],
            "county_key": ["A", "B"],
            "asd_code": ["1", "2"],
            "asd_desc": ["x", "y"],
        }
    )


def test_join_all_keeps_rows_and_reports_dropped_keys() -> None:
    sp = spine.spine(_dim(), [2024, 2025])
    t = pd.DataFrame(
        {
            "county_fips": ["26001", "26099"],
            "crop_year": [2024, 2024],
            "workers_certified": [5.0, 9.0],
        }
    )
    panel, diag, _ = spine.join_all(sp, {"h2a": t})
    assert len(panel) == 4
    d = diag.iloc[0]
    assert (d["both"], d["spine_only"], d["table_only_dropped"]) == (1, 3, 1)


def test_join_all_rejects_duplicates_and_clashes() -> None:
    sp = spine.spine(_dim(), [2024])
    dup = pd.DataFrame({"county_fips": ["26001", "26001"], "crop_year": [2024, 2024], "x": [1, 2]})
    with pytest.raises(AssertionError, match="duplicate"):
        spine.join_all(sp, {"t": dup})
    clash = pd.DataFrame({"county_fips": ["26001"], "crop_year": [2024], "county_key": ["A"]})
    with pytest.raises(AssertionError, match="already in the panel"):
        spine.join_all(sp, {"t": clash})


def test_check_catches_stacked_snapshots_and_lost_workers() -> None:
    sp = spine.spine(_dim(), [2024])
    panel = sp.assign(workers_certified=[1.0, 2.0])
    spine.check(panel, 2, [2024], 3.0, pd.Series({"2024": 1}))
    with pytest.raises(AssertionError, match="stacked"):
        spine.check(panel, 2, [2024], 3.0, pd.Series({"2024": 2}))
    with pytest.raises(AssertionError, match="conserved"):
        spine.check(panel, 2, [2024], 4.0, pd.Series({"2024": 1}))


def test_panel_csv_round_trip_keeps_dtypes_and_empty_flags(tmp_path) -> None:
    df = pd.DataFrame(
        {
            "county_fips": pd.array(["26001", "26003"], dtype="string"),
            "crop_year": [2024, 2025],
            "workers_certified": pd.array([5, None], dtype="Int64"),
            "fsa_fruit_acres": [1.5, float("nan")],
            "nass_hired_workers_flag": pd.array(["", "D"], dtype="string"),
        }
    )
    path = tmp_path / "panel.csv"
    df.to_csv(path, index=False)
    back = spine.read_panel_csv(path, {c: str(df[c].dtype) for c in df.columns})
    pd.testing.assert_frame_equal(back, df)
    assert back.loc[0, "nass_hired_workers_flag"] == ""  # "reported", not missing
