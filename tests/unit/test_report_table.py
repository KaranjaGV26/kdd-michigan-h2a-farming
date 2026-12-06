"""Report formatting: years without separators, counts with them, flags as text."""

from __future__ import annotations

import numpy as np
import pandas as pd

from h2a_exposure.report.build import table


def test_table_formats_years_counts_and_flags() -> None:
    df = pd.DataFrame(
        {
            "crop_year": [2016.0, 2025.0],
            "workers_total": [13013.0, 980.0],
            "mae": [27.149, 3.0],
            "persistent_gap": [True, False],
            "match": [1.0, np.nan],
        }
    )
    md = table(df)
    assert "2016" in md and "2,016" not in md
    assert "13,013" in md
    assert "27.1" in md
    assert "yes" in md and "no" in md and "not tested" in md
