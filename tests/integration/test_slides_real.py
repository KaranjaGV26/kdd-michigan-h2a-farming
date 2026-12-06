"""The generated deck (E10-3) and the folder READMEs (Sprint 7), on the real outputs."""

from __future__ import annotations

import json
import re

import pytest

from h2a_exposure.config import default_config_path, load_config
from h2a_exposure.report import folder_docs, slides

CFG = load_config(default_config_path())
OUT = CFG.paths.reports / "final" / "slides"
pytestmark = pytest.mark.skipif(
    not (CFG.paths.processed / "panel.parquet").exists() or not (OUT / "assets.json").exists(),
    reason="pipeline outputs or uploaded assets missing",
)


@pytest.fixture(scope="module")
def deck() -> dict[str, str]:
    out = slides.run(CFG)
    idx = json.loads((out / "deck.json").read_text(encoding="utf-8"))
    return {
        sid: (out / "slides" / f"{sid}.html").read_text(encoding="utf-8") for sid in idx["order"]
    }


def test_deck_shape(deck: dict[str, str]) -> None:
    ids = list(deck)
    assert len(ids) >= 14
    assert ids[0] == "cover" and ids[-1] == "qa"
    idx = json.loads((OUT / "project" / "deck.json").read_text(encoding="utf-8"))
    assert idx["v"] == 5 and idx["format"]["shared"] == ["project/deck.css"]
    assert all(s["start"] in ids for s in idx["sections"].values())


def test_slide_format_rules(deck: dict[str, str]) -> None:
    css = (OUT / "project" / "deck.css").read_text(encoding="utf-8")
    assert "background: #FFFFFF" in css  # white background (CLAUDE.md, E10-3)
    sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", css)]
    assert min(sizes) >= 24
    urls = {v["url"] for v in json.loads((OUT / "assets.json").read_text())["figures"].values()}
    for sid, h in deck.items():
        assert h.count("<section") == 1 and f'<section id="{sid}"' in h
        assert h.rstrip().endswith("</aside>\n</section>") or h.rstrip().endswith("</section>")
        assert "<script" not in h and "data:" not in h
        assert len(re.findall(r"<[a-z][a-z0-9-]*[\s>]", h)) <= 200
        for src in re.findall(r'src="([^"]+)"', h):
            assert src in urls  # only uploaded figures


def test_numbers_come_from_outputs(deck: dict[str, str]) -> None:
    import pandas as pd

    cy = pd.read_csv(CFG.paths.reports / "harmonize" / "h2a_county_year_summary.csv")
    last = cy[cy["truncated"] == 0].iloc[-1]
    assert f"{int(last['workers_certified']):,}" in deck["growth"]
    e = pd.read_csv(CFG.paths.reports / "scenarios" / "exposure.csv")
    b = e["bill_B"].sum() / e["bill_A"].sum() - 1
    assert f"{abs(100 * b):.1f}%" in deck["bills"]


def test_folder_readmes_cover_every_folder() -> None:
    for rel, intro in folder_docs.INTROS.items():
        readme = folder_docs.ROOT / rel / "README.md"
        assert readme.exists(), rel
        if intro:
            assert folder_docs.BEGIN in readme.read_text(encoding="utf-8"), rel
    assert not any(p.split("/")[-1] == "raw" for p in folder_docs.INTROS)
