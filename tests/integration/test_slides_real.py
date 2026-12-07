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
    assert 14 <= len(ids) <= slides.MAX_SLIDES
    assert ids[0] == "cover" and ids[-1] == "qa"
    assert slides.TITLE in deck["cover"]
    qa = re.sub(r"<aside>.*?</aside>", "", deck["qa"], flags=re.S)
    assert re.sub(r"<[^>]+>|\s", "", qa) == "QA"  # the QA slide shows only "QA"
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
    assert f"{int(last['workers_certified']):,}" in deck["story"]
    p = pd.read_parquet(CFG.paths.processed / "panel.parquet")
    latest = p[p["crop_year"] == p["crop_year"].max()]["workers_certified"].sum()
    assert f"{int(latest):,}" in deck["where"] and f"{int(latest):,}" in deck["forecast"]


def test_no_wage_rule_slides(deck: dict[str, str]) -> None:
    text = " ".join(deck.values())
    assert "AEWR" not in text and "wage bill" not in text.lower()


def test_folder_readmes_cover_every_folder() -> None:
    for rel, intro in folder_docs.INTROS.items():
        readme = folder_docs.ROOT / rel / "README.md"
        assert readme.exists(), rel
        if intro:
            assert folder_docs.BEGIN in readme.read_text(encoding="utf-8"), rel
    assert not any(p.split("/")[-1] == "raw" for p in folder_docs.INTROS)
