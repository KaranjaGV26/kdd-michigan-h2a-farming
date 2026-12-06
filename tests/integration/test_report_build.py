"""The report builds from the real pipeline outputs (skipped until they exist)."""

from __future__ import annotations

import re

import pytest

from h2a_exposure.config import default_config_path, load_config
from h2a_exposure.report import build

CFG = load_config(default_config_path())
NEEDED = [
    CFG.paths.processed / "panel.parquet",
    CFG.paths.processed / "predictions_hurdle.parquet",
    CFG.paths.reports / "scenarios" / "exposure.csv",
    CFG.paths.reports / "models" / "reliance_gap.csv",
    CFG.paths.reports / "cluster" / "archetype_profile.csv",
]
pytestmark = pytest.mark.skipif(not all(p.exists() for p in NEEDED), reason="pipeline not run")


def test_report_builds_every_section() -> None:
    c = build.load(CFG)
    for key, fn in build.SECTIONS.items():
        text = fn(c)
        assert text.startswith("#"), key
        # missing values print as an em dash, never as a raw "nan" cell
        assert not re.search(r"\|\s*nan\s*\|", text, flags=re.IGNORECASE), key
    # worker conservation is stated as equal, never NOT EQUAL
    assert "NOT EQUAL" not in build.s3_data(c)
