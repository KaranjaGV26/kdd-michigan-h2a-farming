"""BT-04 extractor: parsers on short text snippets shaped like the source documents.

The numbers in the snippets are test values, not real rates; real rates come only from the
saved documents (see tests/integration/test_rate_sources_real.py).
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from h2a_exposure.scenarios import rate_sources as rs


def test_fr_aewr_reads_the_state_row_and_dates() -> None:
    t = "DATES: These rates are applicable January 9, 2031. Iowa ...... 10.00 Michigan ......... 11.11 Ohio ..... 12.00"
    assert rs.fr_aewr(t, "Michigan") == 11.11
    assert rs.dates_line(t) == date(2031, 1, 9)
    assert rs.dates_line(
        "DATES: Effective Date: This notice is effective December 22 , 2030."
    ) == date(2030, 12, 22)


def test_fr_aewr_rejects_conflicting_rows() -> None:
    with pytest.raises(ValueError, match="expected one"):
        rs.fr_aewr("Michigan ...... 11.11 Michigan ...... 12.22", "Michigan")
    with pytest.raises(ValueError, match="expected one"):
        rs.fr_aewr("no table here", "Michigan")


def test_fr_oews_table_reads_three_columns_and_skips_four_column_tables() -> None:
    t = "Michigan ........ 10.00 12.00 -1.00 Michigan ..... 1.00 2.00 3.00 4.00"
    assert rs.fr_oews_table(t, "Michigan") == (10.0, 12.0, -1.0)


def test_mcl_min_wage_entries() -> None:
    t = "(a) Beginning February 21, 2030, $10.00. (b) Beginning January 1, 2031, $11.50."
    assert rs.mcl_min_wage(t) == [(date(2030, 2, 21), 10.0), (date(2031, 1, 1), 11.5)]


def test_end_dates_follow_the_next_row_and_aewr_ends_when_oews_starts() -> None:
    rows = pd.DataFrame(
        {
            "rate_type": ["AEWR", "AEWR", "OEWS", "OEWS", "MI_MIN_WAGE"],
            "skill_level": ["", "", "I", "II", ""],
            "effective_date": [
                date(2030, 1, 1),
                date(2031, 1, 1),
                date(2031, 6, 1),
                date(2031, 6, 1),
                date(2031, 1, 1),
            ],
        }
    )
    out = rs.add_end_dates(rows).set_index(["rate_type", "skill_level", "effective_date"])[
        "end_date"
    ]
    assert out[("AEWR", "", date(2030, 1, 1))] == date(2030, 12, 31)
    assert out[("AEWR", "", date(2031, 1, 1))] == date(2031, 5, 31)
    assert out[("OEWS", "I", date(2031, 6, 1))] is None
    with pytest.raises(ValueError, match="same day"):
        rs.add_end_dates(pd.concat([rows, rows.iloc[[0]]]))
