"""S1-1: H-2A loader selection logic on a fake manifest (no real data)."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd
import pytest

from h2a_exposure.ingest import h2a


def _manifest() -> pd.DataFrame:
    rows = [
        ("h2a_main", "2024", "", "True"),
        ("h2a_main", "2025", "", "True"),
        ("h2a_main", "2026", "", "True"),
        ("h2a_addendum_a", "2025", "old", "True"),
        ("h2a_addendum_a", "2025", "new", "True"),
        ("h2a_addendum_a", "2024", "", "False"),
    ]
    return pd.DataFrame(rows, columns=["kind", "fiscal_or_crop_year", "form", "selected"])


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    m = _manifest()

    def selected(config: object, kind: str, year: int | None = None) -> pd.DataFrame:
        return m[(m["kind"] == kind) & (m["selected"] == "True")]

    monkeypatch.setattr(h2a.raw, "selected", selected)
    return SimpleNamespace(h2a=SimpleNamespace(fiscal_years=[2024, 2025]))


def test_selected_rows_respects_config_years(fake: SimpleNamespace) -> None:
    rows = h2a.selected_rows(fake, "main")  # type: ignore[arg-type]
    assert rows["fiscal_or_crop_year"].tolist() == ["2024", "2025"]  # FY2026 outside the window


def test_unknown_kind_rejected(fake: SimpleNamespace) -> None:
    with pytest.raises(KeyError):
        h2a.selected_rows(fake, "addendum_c")  # type: ignore[arg-type]


def test_stack_by_year_keeps_both_fy2025_forms() -> None:
    meta = None
    old = pd.DataFrame({"CASE_NUMBER": ["a", "b"], "CROP_ID": ["1", "2"]})
    new = pd.DataFrame({"CASE_NUMBER": ["c"], "WORK_STATE": ["MI"]})
    files = [
        h2a.H2AFile("addendum_a", 2025, "old", old, meta),  # type: ignore[arg-type]
        h2a.H2AFile("addendum_a", 2025, "new", new, meta),  # type: ignore[arg-type]
    ]
    out = h2a.stack_by_year(files)
    assert list(out) == [2025]
    assert len(out[2025]) == 3
    assert set(out[2025]["SOURCE_FORM"]) == {"old", "new"}
    assert {"CROP_ID", "WORK_STATE"} <= set(out[2025].columns)
