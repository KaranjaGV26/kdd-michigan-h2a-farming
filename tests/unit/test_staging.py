"""Staging + verify on a tiny synthetic tree (no real data, no network)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from h2a_exposure.config import load_config


@pytest.fixture
def tiny_project(tmp_path: Path) -> Path:
    raw = tmp_path / "data" / "raw"
    (raw / "H-2A DATA" / "2025").mkdir(parents=True)
    (raw / "NASS_MI").mkdir(parents=True)
    (raw / "H-2A DATA" / "2025" / "H-2A_Disclosure_Data_FY2025_Q4.xlsx").write_bytes(b"fake-main")
    (raw / "NASS_MI" / "nass_census_county_mi.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    cfg = tmp_path / "configs"
    cfg.mkdir()
    base = yaml.safe_load(
        (Path(__file__).resolve().parents[2] / "configs" / "default.yaml").read_text(
            encoding="utf-8"
        )
    )
    base["data"]["make_read_only"] = False
    (cfg / "default.yaml").write_text(yaml.safe_dump(base), encoding="utf-8")
    return tmp_path


def test_stage_is_idempotent_and_verify_detects_tampering(
    tiny_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from h2a_exposure.data import stage_raw, verify

    root = tiny_project.resolve()
    monkeypatch.setattr(stage_raw, "repo_root", lambda: root)
    monkeypatch.setattr(verify, "repo_root", lambda: root)
    config = load_config(tiny_project / "configs" / "default.yaml")

    m1 = stage_raw.stage(config)
    assert set(m1["status"]) <= stage_raw.LIVE_STATUSES
    assert (tiny_project / "data" / "MANIFEST.csv").exists()
    m2 = stage_raw.stage(config)
    assert (m2["status"] == "copied").sum() == 0
    assert m1["sha256"].tolist() == m2["sha256"].tolist()

    res = verify.verify(config)
    hash_rows = res[res["check"].str.startswith("hash")]
    assert (hash_rows["result"] == "PASS").all()

    target = tiny_project / "data" / "raw" / "NASS_MI" / "nass_census_county_mi.csv"
    target.write_text("tampered\n", encoding="utf-8")
    res = verify.verify(config)
    assert (res[res["check"].str.startswith("hash")]["result"] == "FAIL").any()
    assert isinstance(res, pd.DataFrame)
