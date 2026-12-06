from pathlib import Path

import pandas as pd
import pytest

from h2a_exposure.data_io import read_table, write_if_absent, write_table


@pytest.mark.parametrize("suffix", [".csv", ".parquet"])
def test_round_trip(tmp_path: Path, suffix: str) -> None:
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    path = write_table(df, tmp_path / f"t{suffix}")
    pd.testing.assert_frame_equal(read_table(path), df)


def test_raw_files_are_never_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "raw.csv"
    write_if_absent(pd.DataFrame({"a": [1]}), path)
    _, written = write_if_absent(pd.DataFrame({"a": [2]}), path)
    assert not written
    assert read_table(path)["a"].tolist() == [1]


def test_unknown_format(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unsupported"):
        write_table(pd.DataFrame(), tmp_path / "t.xlsx")
