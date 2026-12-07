"""E10-3: the presentation deck, generated from the pipeline outputs (the last deliverable).

The deck tells the project as the story of a Michigan fruit grower, in plain words, and follows
the course outline: title, the problem and data, hypotheses, EDA, predictive modeling (the task,
the experiment, the results), learning and task assignments, then QA. It covers the forecast and
the reliance gap; the wage-rule exposure is in the written report only. At most 15 slides.

Every number on a slide is read from reports/**.csv or data/**.parquet through the same loaders
and computed facts as the report (`report.build`); none is typed here. Every slide's speaker
notes name the files its numbers come from. Names and task lists (not data) come from
configs/slides.yaml. The figures are the PNGs of `viz.figures`, uploaded to the deck as assets;
`reports/final/slides/assets.json` maps each to its asset url and the SHA-256 of the file that
was uploaded, and the build stops if a figure has changed since (`--preview` uses the local
files instead, for a look before uploading).

The deck follows the Slides artifact format: project/deck.json (index), project/deck.css (shared
look: white background, Space Grotesk + Inter) and one project/slides/<id>.html per slide.

Output: reports/final/slides/project/{deck.json, deck.css, slides/*.html}
Run:    uv run python -m h2a_exposure.report.slides [--preview]
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..config import Config, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging
from .build import Ctx, facts, load, n, names, pct

log = logging.getLogger(__name__)

TITLE = "Michigan H-2A Labor Demand and Reliance"
MAX_SLIDES = 15
FONTS = {
    "space-grotesk": ("Space Grotesk", "family=Space+Grotesk:wght@300..700"),
    "inter": ("Inter", "family=Inter:wght@400;600"),
}
# usable frame: 1664 x 792 inside the margins (the bottom margin holds the footer)
INNER_W, INNER_H = 1664, 792
ACCENT, INK = "#1757AC", "#14213D"

# plain-language names (the same words as the figures, viz.figures.MODEL_LABEL)
MODEL = {
    "persistence": "Same as last year",
    "mean3": "Average of last 3 years",
    "nnls": "Acres only",
    "hurdle_glm": "Two-step regression",
    "hurdle_gbm": "Two-step decision trees",
    "tweedie_glm": "One-step regression",
    "delta_gbm": "Change-from-last-year trees",
}
FEATURE = {
    "lag1": "workers last year",
    "lag2": "workers two years ago",
    "mean3_lag": "3-year average of workers",
    "fsa_fruit_veg_share": "fruit and vegetable share of acres",
    "nass_hired_labor_expense": "farm spending on hired labor",
    "nass_migrant_workers": "migrant workers on farms",
    "nass_fruit_nut_sales": "fruit and nut sales",
}
SRC = {
    "dol": "U.S. Dept. of Labor H-2A data",
    "fsa": "USDA crop acreage (FSA)",
    "nass": "USDA Census of Agriculture",
    "bnd": "Census Bureau county maps",
    "models": "project models (notebooks 08–11)",
}

CSS = """\
section { background: #FFFFFF; color: #4A5568; font-family: 'Inter', Arial, sans-serif;
  font-size: 28px; line-height: 1.4; padding: 112px 128px 160px; box-sizing: border-box;
  display: flex; flex-direction: column; gap: 36px; }
section h1, section h2, section h3 { font-family: 'Space Grotesk', Arial, sans-serif;
  color: #14213D; margin: 0; }
section p, section ul, section ol { margin: 0; }
.head { display: flex; flex-direction: column; gap: 12px; }
.eyebrow { font-size: 24px; font-weight: 600; color: #1757AC; letter-spacing: 0.06em;
  text-transform: uppercase; }
.head h2 { font-size: 48px; line-height: 1.12; font-weight: 600; }
.body { display: flex; gap: 64px; align-items: flex-start; flex: 1; min-height: 0;
  animation: rise 0.5s ease-out 0.15s both; }
.stack { flex-direction: column; gap: 36px; align-items: stretch; }
.col { display: flex; flex-direction: column; gap: 28px; flex: 1; min-width: 0; }
.col h3 { font-size: 32px; line-height: 1.2; font-weight: 600; }
.lead { font-size: 32px; line-height: 1.4; color: #14213D; }
.story { font-size: 28px; line-height: 1.45; color: #14213D; border-left: 6px solid #1757AC;
  padding-left: 28px; }
.small { font-size: 24px; line-height: 1.35; }
.fig { object-fit: contain; flex: none; }
.pts { padding-left: 32px; display: flex; flex-direction: column; gap: 14px; }
.pts.lg { font-size: 30px; gap: 18px; }
.stats { display: flex; gap: 48px; }
.stat { flex: 1; display: flex; flex-direction: column; gap: 8px; border-top: 4px solid #1757AC;
  padding-top: 16px; }
.stat .num { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 88px; line-height: 1;
  font-weight: 600; color: #14213D; }
.stat .lbl { font-size: 24px; line-height: 1.3; }
.stat.big .num { font-size: 120px; }
.stat.big .lbl { font-size: 28px; }
.tbl { border-collapse: collapse; font-size: 26px; line-height: 1.3; }
.tbl th { text-align: left; color: #14213D; font-weight: 600; border-bottom: 2px solid #14213D;
  padding: 10px 28px 10px 0; vertical-align: bottom; }
.tbl td { border-bottom: 1px solid #DDE3EC; padding: 12px 28px 12px 0; vertical-align: top; }
.tbl .r { text-align: right; }
.tbl .hl { color: #1757AC; font-weight: 600; }
.tbl.lg { font-size: 30px; }
.tbl.nw2 td:nth-child(2) { white-space: nowrap; }
.tbl.lg td, .tbl.lg th { padding: 16px 36px 16px 0; }
.cards { display: flex; gap: 32px; }
.card { flex: 1; display: flex; flex-direction: column; gap: 14px; background: #F3F6FB;
  border-top: 4px solid #1757AC; padding: 32px 36px; }
.card h3 { font-size: 32px; line-height: 1.2; font-weight: 600; }
.card p { font-size: 28px; line-height: 1.4; }
.card .tag { font-size: 24px; font-weight: 600; color: #1757AC; letter-spacing: 0.06em;
  text-transform: uppercase; }
.card .pts { font-size: 28px; gap: 10px; }
.verdict { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 32px; font-weight: 600;
  color: #FFFFFF; background: #1757AC; padding: 10px 24px; align-self: flex-start; }
.chips { display: flex; gap: 20px; }
.chip { flex: 1; display: flex; gap: 16px; align-items: flex-start; font-size: 24px;
  line-height: 1.3; color: #14213D; }
.chip b { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 32px; line-height: 1;
  color: #1757AC; }
.flow { display: flex; align-items: center; gap: 28px; }
.flow .srcs { display: flex; flex-direction: column; gap: 18px; flex: 1.1; }
.flow .src { border: 2px solid #C9D6EA; padding: 18px 24px; font-size: 24px; line-height: 1.3; }
.flow .src b { display: block; font-size: 28px; color: #14213D; }
.flow .arrow { font-size: 64px; color: #1757AC; line-height: 1; }
.flow .res { flex: 1; background: #1757AC; color: #FFFFFF; padding: 32px; display: flex;
  flex-direction: column; gap: 10px; }
.flow .res .num { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 72px;
  line-height: 1; font-weight: 600; }
.flow .res p { font-size: 26px; line-height: 1.3; }
.chart { display: flex; flex-direction: column; gap: 16px; }
.chart .ttl { font-size: 24px; font-weight: 600; color: #14213D; }
.bars { display: flex; align-items: flex-end; gap: 16px; height: 300px;
  border-bottom: 2px solid #C2C2C2; }
.bar { flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; justify-content: flex-end;
  align-items: center; gap: 6px; height: 100%; }
.bar .v { font-size: 24px; line-height: 1.2; color: #14213D; font-weight: 600;
  white-space: nowrap; text-align: center; }
.bar .b { width: 100%; background: #257DE0; border-radius: 4px 4px 0 0; }
.bar .b.part { background: #FFFFFF; border: 3px dashed #257DE0; border-bottom: none;
  box-sizing: border-box; }
.years { display: flex; gap: 16px; }
.years span { flex: 1 1 0; min-width: 0; text-align: center; font-size: 24px; }
.timeline { display: flex; gap: 6px; }
.timeline .y { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 4px;
  padding: 18px 0; font-size: 24px; }
.timeline .y b { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 30px; }
.y.train { background: #DCE8F8; color: #14213D; }
.y.tune { background: #84B9F3; color: #14213D; }
.y.test { background: #1757AC; color: #FFFFFF; }
.y.fc { background: #FFFFFF; color: #14213D; border: 3px dashed #1757AC; box-sizing: border-box; }
.trio { display: flex; align-items: center; gap: 48px; flex: 1; }
.trio .side { flex: 1; display: flex; flex-direction: column; gap: 28px; }
.person { flex: 1; display: flex; flex-direction: column; gap: 14px; }
.person h3 { font-size: 40px; }
.foot { position: absolute; left: 128px; bottom: 64px; width: 1664px; display: flex;
  justify-content: space-between; font-size: 24px; color: #6B7280; }
.cover { justify-content: center; align-items: center; text-align: center; gap: 44px; }
.cover h1 { font-size: 96px; line-height: 1.08; font-weight: 600; max-width: 1500px; }
.cover .rule { width: 160px; height: 8px; background: #1757AC; }
.cover .team { display: flex; gap: 96px; justify-content: center; }
.cover .team p { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 40px;
  color: #14213D; font-weight: 600; }
.cover .team span { display: block; font-family: 'Inter', Arial, sans-serif; font-size: 24px;
  color: #4A5568; font-weight: 400; }
.cover .course { font-size: 28px; }
.qa h1 { font-size: 120px; line-height: 1; font-weight: 600; }
@keyframes rise { from { opacity: 0; transform: translateY(16px); } }
"""


@dataclass
class Slide:
    id: str
    html: str  # inner content of the <section>
    notes: str
    sources: list[str]
    cls: str = ""
    footer: bool = True


# ── markup helpers (text is escaped; numbers come in already formatted) ─────────


def head(eyebrow: str, title: str) -> str:
    return (f'<div class="head"><p class="eyebrow">{escape(eyebrow)}</p>'
            f"<h2>{escape(title)}</h2></div>")  # fmt: skip


def img(assets: dict[str, Any], name: str, alt: str, w: int, h: int) -> str:
    return (f'<img class="fig" src="{assets[name]["url"]}" alt="{escape(alt)}" '
            f'style="width:{w}px;height:{h}px">')  # fmt: skip


def fit(size: tuple[int, int], max_w: int, max_h: int) -> tuple[int, int]:
    """Largest width x height with the image's aspect ratio inside max_w x max_h."""
    w, h = size
    s = min(max_w / w, max_h / h)
    return int(w * s), int(h * s)


def stat(num: str, label: str, big: bool = False) -> str:
    return (f'<div class="stat{" big" if big else ""}"><p class="num">{escape(num)}</p>'
            f'<p class="lbl">{escape(label)}</p></div>')  # fmt: skip


def bullets(items: list[str], lg: bool = False) -> str:
    return (
        f'<ul class="pts{" lg" if lg else ""}">'
        + "".join(f"<li>{escape(x)}</li>" for x in items)
        + "</ul>"
    )


def card(title: str, text: str = "", tag: str = "", items: list[str] | None = None) -> str:
    return ('<div class="card">' + (f'<p class="tag">{escape(tag)}</p>' if tag else "")
            + f"<h3>{escape(title)}</h3>" + (f"<p>{escape(text)}</p>" if text else "")
            + (bullets(items) if items else "") + "</div>")  # fmt: skip


def table(rows: list[list[str]], header: list[str], right: set[int],
          hl_rows: frozenset[int] | set[int] = frozenset(), lg: bool = False) -> str:  # fmt: skip
    def cell(tag: str, v: str, j: int, i: int) -> str:
        cls = " ".join(c for c in ("r" if j in right else "", "hl" if i in hl_rows else "") if c)
        attr = f' class="{cls}"' if cls else ""
        return f"<{tag}{attr}>{escape(v)}</{tag}>"

    out = [f'<table class="tbl{" lg" if lg else ""}"><tr>']
    out += [cell("th", h, j, -1) for j, h in enumerate(header)]
    out.append("</tr>")
    for i, r in enumerate(rows):
        out.append("<tr>" + "".join(cell("td", v, j, i) for j, v in enumerate(r)) + "</tr>")
    out.append("</table>")
    return "".join(out)


def tc(s: str) -> str:
    """County key (upper case) to a display name."""
    return str(s).title()


def signed_pct(x: float, d: int = 1) -> str:
    return f"{'−' if x < 0 else '+'}{abs(100 * x):.{d}f}%"


def and_list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ── facts used by several slides (all computed) ─────────────────────────────────


def deck_facts(c: Ctx) -> dict[str, Any]:
    cfg = c.config
    m = cfg.models
    f = facts(c)
    wf = c["wf_cases"]
    step = wf["step"].astype(str)
    f["rows_national"] = int(wf.loc[step.str.endswith("all rows"), "rows_in"].sum())
    p = c["panel"]
    f["n_counties"] = p["county_fips"].nunique()
    f["n_years"] = p["crop_year"].nunique()
    f["panel_rows"] = len(p)
    f["cy_min"], f["cy_max"] = int(p["crop_year"].min()), int(p["crop_year"].max())
    cases = c["cases"]
    f["cases_by_cy"] = cases.groupby("crop_year").size()
    # the latest crop year in the data, and how far its cases run
    cy = c["cy"].set_index("crop_year")
    f["latest"] = int(cy.index.max())
    f["latest_partial"] = bool(cy.loc[f["latest"], "truncated"])
    rd = pd.Timestamp(cases.loc[cases["fiscal_year"] == f["latest"], "received_date"].max())
    f["asof"] = f"{rd.day} {rd:%b %Y}"
    # forecast for the year after the forecast origin (the counties with acres, as in report §4.4)
    fc = f["fc"].merge(names(c), on="county_fips")
    models = ["hurdle_glm", "hurdle_gbm", "tweedie_glm", "delta_gbm"]
    fcc = fc.dropna(subset=models)
    f["fc_df"], f["fcc"] = fc, fcc
    f["fc_year"] = int(m.hurdle.forecast_origin or m.test_year) + 1
    f["fc_obs"] = float(fcc["actual"].sum())
    f["fc_tot"] = {mm: float(fcc[mm].sum()) for mm in ["persistence", *models]}
    # labor intensity (H1), last origin, all years up to it
    beta = c["beta"]
    o = int(beta["origin"].max())
    b = beta[(beta["origin"] == o) & (beta["fit"] == "all years <= origin")]
    f["beta_origin"] = o
    f["beta"] = b.assign(
        g=b["feature"].str.replace("fsa_", "").str.replace("_acres", "")
    ).set_index("g")["beta_per_1000_acres"]
    return f


def people(config: Config) -> dict[str, Any]:
    """configs/slides.yaml: course line, team names and task lists (strictly checked)."""
    path = default_config_path().parent / "slides.yaml"
    d = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if set(d) != {"course", "team"}:
        raise ValueError(f"{path}: expected keys course, team; got {sorted(d)}")
    for t in d["team"]:
        if set(t) != {"name", "role", "tasks"} or not t["tasks"]:
            raise ValueError(f"{path}: each team entry needs name, role and tasks")
    return d


# ── slides ──────────────────────────────────────────────────────────────────────

Maker = Callable[[Ctx, dict[str, Any], dict[str, Any]], Slide]


def s_cover(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    ppl = f["people"]
    team = "".join(
        f"<p>{escape(t['name'])}<span>{escape(t['role'])}</span></p>" for t in ppl["team"]
    )
    html = (f"<h1>{escape(TITLE)}</h1>"
            '<div class="rule"></div>'
            f'<div class="team">{team}</div>'
            f'<p class="course">{escape(ppl["course"])}</p>')  # fmt: skip
    notes = ("Opening. We tell this project as the story of one Michigan fruit grower and the "
             "two questions they face each season. Every number in this deck is computed from "
             "the attached data by the pipeline (src/h2a_exposure) and shown in notebooks 01–12; "
             "nothing is typed by hand. Names: configs/slides.yaml.")  # fmt: skip
    return Slide("cover", html, notes, [], cls="cover", footer=False)


def bar_chart(cy: pd.DataFrame) -> str:
    """Certified workers by crop year as HTML bars; the partial last year is a dashed outline."""
    top = float(cy["workers_certified"].max())
    done = cy[cy["truncated"] == 0]
    label_years = {int(done["crop_year"].iloc[0]), int(done["crop_year"].iloc[-1])}
    bars, years = [], []
    for r in cy.itertuples():
        y, w, part = int(r.crop_year), float(r.workers_certified), bool(r.truncated)
        v = escape(n(w)) + ("<br>so far" if part else "") if (y in label_years or part) else ""
        h = max(4, round(250 * w / top))
        bars.append(f'<div class="bar"><span class="v">{v}</span>'
                    f'<div class="b{" part" if part else ""}" style="height:{h}px"></div></div>')  # fmt: skip
        years.append(f"<span>{y}</span>")
    return ('<div class="chart"><p class="ttl">Certified H-2A workers by crop year '
            "(dashed = still being filed)</p>"
            f'<div class="bars">{"".join(bars)}</div><div class="years">{"".join(years)}</div></div>')  # fmt: skip


def s_story(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    y0, y1 = f["cy_first"], f["cy_last"]
    p = c["panel"]
    top = p[p["crop_year"] == y1].nlargest(1, "workers_certified").iloc[0]
    cases = f["cases_by_cy"]
    html = (
        head("The problem", f"Michigan farms brought in {n(f['w_last'])} H-2A guest workers in "
                            f"{y1}, {f['growth']:.1f} times as many as in {y0}")
        + '<div class="body stack">'
        + '<div class="body" style="gap:64px;align-items:center">'
        + f'<p class="story" style="flex:1">Picture a fruit grower in {tc(top.county_key)} County, '
          f"Michigan’s largest H-2A county in {y1}. Each year they ask the U.S. Department of Labor "
          "to certify seasonal guest workers under the H-2A visa program. Two questions decide "
          "their season: <b>how many workers will we need next year</b>, and <b>does our county "
          "rely on H-2A more than its crops explain?</b></p>"
        + f'<div style="flex:1.15">{bar_chart(c["cy"])}</div>'
        + "</div>"
        + '<div class="stats">'
        + stat(n(f["w_last"]), f"guest workers certified for Michigan farm jobs starting in {y1}")
        + stat(n(cases[y1]), f"employer applications certified for {y1}")
        + stat(n(f["n_cases"]), f"applications certified in total, FY{f['fy_min']}–FY{f['fy_max']}")
        + "</div></div>"
    )  # fmt: skip
    notes = (f"The story: one grower, two questions (forecast and reliance). {tc(top.county_key)} "
             f"had {n(top.workers_certified)} certified workers in {y1}. A crop year is the year "
             "the job starts; the last bar is dashed because applications for it are still being "
             "filed. Sources: reports/harmonize/h2a_county_year_summary.csv, "
             "data/interim/h2a/h2a_mi_cases_geo.parquet, data/processed/panel.parquet (notebook 04).")  # fmt: skip
    return Slide("story", html, notes, [f"{SRC['dol']}, FY{f['fy_min']}–FY{f['fy_max']}"])


def s_data(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    cfg = c.config
    fy = cfg.fsa.crop_years
    fsa_wf = c["fsa_wf"]
    fsa_rows = int(
        fsa_wf.loc[fsa_wf["step"].astype(str).str.endswith("Michigan rows"), "rows_out"].sum()
    )
    inv = pd.read_csv(cfg.paths.reports / "discovery" / "nass_file_inventory.csv")
    nass_rows = int(inv.loc[inv["file"] == "nass_census_county_mi.csv", "rows"].iloc[0])
    census = ", ".join(
        str(int(y)) for y in sorted(c["panel"]["nass_census_year"].dropna().unique())
    )
    rows = [
        ["U.S. Department of Labor: H-2A disclosure data", f"FY{f['fy_min']}–FY{f['fy_max']}",
         n(f["rows_national"]), "Certified workers per county and year: what we predict"],
        ["USDA Farm Service Agency: crop acreage", f"{min(fy)}–{max(fy)}", n(fsa_rows),
         "Acres planted in each county, by crop group"],
        ["USDA Census of Agriculture", census, n(nass_rows),
         "County farm labor, wages paid and crop sales"],
        ["U.S. Census Bureau: county boundaries", "2023", n(int(c["bnd"].iloc[0]["value"])),
         "Maps"],
    ]  # fmt: skip
    html = (
        head("The data", f"{len(rows)} public data sources describe who hired, what was planted and each county’s farms")
        + '<div class="body stack">'
        + table(rows, ["Source", "Years", "Rows", "Use"], {2}, lg=True).replace('class="tbl lg"', 'class="tbl lg nw2"')
        + '<p class="story">For our grower: the Labor Department records every certified H-2A '
          "application, the Farm Service Agency records what each county planted, and the Census of "
          "Agriculture describes each county’s farms.</p>"
        + "</div>"
    )  # fmt: skip
    notes = ("Rows: H-2A = all national rows in the disclosure files before filtering to Michigan; "
             "FSA = Michigan rows in the yearly acreage files; Census of Agriculture = Michigan "
             "county rows pulled. Sources: reports/harmonize/h2a_mi_cases_waterfall.csv, "
             "reports/features/fsa_county_year_waterfall.csv, reports/discovery/nass_file_inventory.csv, "
             "reports/geo/boundaries_check.csv, configs/default.yaml.")  # fmt: skip
    return Slide("data", html, notes, [SRC["dol"], SRC["fsa"], SRC["nass"], SRC["bnd"]])


def s_prep(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    j = c["join"]
    dropped = int(j["table_only_dropped"].sum())
    p = c["panel"]
    y = f["cy_last"]
    ex = p[p["crop_year"] == y].nlargest(2, "workers_certified").iloc[1]  # an example county
    chips = [
        "Keep jobs located in Michigan",
        "Keep certified applications",
        "One row per application",
        "Find each job’s county from its address, ZIP or city",
        "Date each job by the year it starts (crop year)",
    ]
    srcs = [
        ("H-2A applications", "workers counted per county and year"),
        ("Crop acreage", "acres per county and year"),
        ("Census of Agriculture", "farm facts per county"),
    ]
    html = (
        head("Preparing the data", "Cleaning, then joining everything into one row per county per year")
        + '<div class="body stack" style="gap:44px">'
        + '<div class="chips">'
        + "".join(f'<div class="chip"><b>{i}</b><span>{escape(t)}</span></div>' for i, t in enumerate(chips, 1))
        + "</div>"
        + '<div class="body" style="gap:56px;align-items:center">'
        + '<div class="flow" style="flex:1.1"><div class="srcs">'
        + "".join(f'<div class="src"><b>{escape(t)}</b>{escape(d)}</div>' for t, d in srcs)
        + '</div><span class="arrow">→</span>'
        + f'<div class="res"><p class="num">{n(f["panel_rows"])}</p>'
          f'<p>rows: {f["n_counties"]} counties × {f["n_years"]} years ({f["cy_min"]}–{f["cy_max"]})</p>'
          f"<p>{dropped} rows lost or duplicated</p></div>"
        + "</div>"
        + '<div class="col">'
        + bullets([
            "Left join: the county-by-year list is the left table, so every county and year is "
            "kept, even with no H-2A workers.",
            f"Joined on two columns: the 5-digit county code (FIPS; {ex.county_fips} is "
            f"{tc(ex.county_key)}) and the crop year.",
            "County names are never used to join: spellings differ between agencies.",
            "Missing data stays blank and is flagged; it is never filled in as zero.",
        ])
        + "</div></div></div>"
    )  # fmt: skip
    notes = ("Each source is reduced to one row per county and year, then left-joined onto the "
             "full list of counties and years, so the row count never changes. Every filter and join "
             "writes a row-count table. Sources: reports/panel/join_diagnostics.csv, "
             "reports/panel/panel_waterfall.csv, reports/harmonize/h2a_mi_cases_waterfall.csv.")  # fmt: skip
    return Slide("prep", html, notes, [SRC["dol"], SRC["fsa"], SRC["nass"]])


def s_where(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    y = f["latest"]
    p = c["panel"]
    py = p[p["crop_year"] == y]
    tot = float(py["workers_certified"].sum())
    users = int((py["workers_certified"] > 0).sum())
    top = py.nlargest(6, "workers_certified")
    share = float(top["workers_certified"].sum()) / tot
    so_far = f" so far (applications received to {f['asof']})" if f["latest_partial"] else ""
    w, h = fit(a["fig11_map_workers_latest.png"]["size"], 760, INNER_H - 150)
    rows = [[tc(r.county_key), n(r.workers_certified)] for r in top.itertuples()]
    html = (
        head(f"Where the workers are · crop year {y}",
             f"{n(tot)} H-2A workers across Michigan, and {pct(share, 0)} of them in six counties")
        + '<div class="trio">'
        + '<div class="side">'
        + stat(n(tot), f"certified H-2A workers in Michigan, crop year {y}{so_far}", big=True)
        + f'<p class="lead">{users} of {len(py)} counties use H-2A workers.</p></div>'
        + img(a, "fig11_map_workers_latest.png", f"Map of certified H-2A workers by county, crop year {y}", w, h)
        + '<div class="side">'
        + stat(pct(share, 0), "of the workers are in six counties", big=True)
        + table(rows, ["County", "Workers"], {1})
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Crop year {y} is the latest year in the data; it is still being filed, so these are "
             f"the applications received to {f['asof']}. Our grower’s county, {tc(top.iloc[0].county_key)}, "
             "leads. Sources: data/processed/panel.parquet (workers_certified), "
             "data/interim/h2a/h2a_mi_cases_geo.parquet (received dates), figure fig11_map_workers_latest.png.")  # fmt: skip
    return Slide("where", html, notes, [f"{SRC['dol']}, FY{y}", SRC["bnd"]])


def s_hypotheses(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    html = (
        head("Hypotheses and assumptions", "What we expected before looking at the results")
        + '<div class="body stack">'
        + '<div class="cards">'
        + card("Fresh fruit and vegetable acres drive a county’s H-2A demand",
               "Crops picked by hand need many workers; field crops and hay need almost none. "
               "Test: workers per 1,000 acres of each crop group.", tag="Hypothesis 1")
        + card("Some counties use more H-2A workers than their crops explain",
               "This extra use is the reliance gap. Test: compare each county’s workers with what "
               "its crops predict, year after year.", tag="Hypothesis 2")
        + "</div>"
        + '<div class="col" style="gap:16px"><h3>Assumptions</h3>'
        + bullets([
            "A job belongs to the year it starts (the crop year), not the government’s fiscal year.",
            "Last season’s workers are a strong guide to next season.",
            "What a county plants is known before the season, so it can be used to forecast.",
        ], lg=True)
        + "</div></div>"
    )  # fmt: skip
    notes = ("Two hypotheses, checked with exploratory analysis on the next two slides. The third "
             "project hypothesis (the first year under the new wage rule) and the wage-rule "
             "scenarios are in the written report, reports/final/report.md.")  # fmt: skip
    return Slide("hypotheses", html, notes, [])


def s_h1(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    bz = f["beta"]
    fr, vg = float(bz["fresh_fruit"]), float(bz["fresh_veg"])
    zero = [GROUP[k].lower() for k in bz.index if bz[k] == 0]
    supported = fr == bz.max() and vg >= bz.drop("fresh_fruit").max()
    w, h = fit(a["fig8_intensity.png"]["size"], 1120, INNER_H - 150)
    html = (
        head("EDA · Hypothesis 1", "H-2A labor is higher in fresh fruit and vegetable production")
        + '<div class="body">'
        + img(a, "fig8_intensity.png", "Certified H-2A workers per 1,000 planted acres, by crop group", w, h)
        + '<div class="col">'
        + stat(n(fr), "H-2A workers per 1,000 acres of fresh fruit")
        + stat(n(vg), "per 1,000 acres of fresh vegetables")
        + f'<p class="small">0 workers per 1,000 acres for {", and for ".join(zero)}.</p>'
        + f'<p class="verdict">{"Hypothesis 1 supported" if supported else "Hypothesis 1 not supported"}</p>'
        + "</div></div>"
    )  # fmt: skip
    notes = ("How it was measured: a regression of each county’s workers on its acres in each crop "
             "group, with no negative values allowed (non-negative least squares), over crop years "
             f"up to {f['beta_origin']}. Source: reports/models/nnls_beta.csv (notebook 08), "
             "figure fig8_intensity.png.")  # fmt: skip
    return Slide("h1", html, notes, [SRC["fsa"], SRC["dol"]])


GROUP = {
    "fresh_fruit": "Fresh fruit",
    "processed_fruit": "Fruit for processing",
    "fresh_veg": "Fresh vegetables",
    "processed_veg": "Vegetables for processing",
    "nursery_hort": "Nursery and greenhouse",
    "field_crop": "Field crops",
    "forage_pasture": "Hay and pasture",
}


def s_h2(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    gp = c["gap"]
    g = gp[gp["model"] == "nnls_loyo"].set_index("county_key")
    both = f["gap_both"]
    rows = [[tc(k), n(g.loc[k, "workers_total"]), n(g.loc[k, "predicted_total"]),
             f"{int(g.loc[k, 'years_positive'])} of {int(g.loc[k, 'years'])}"]
            for k in sorted(both, key=lambda k: -g.loc[k, "mean_residual"])]  # fmt: skip
    outlined = int(g["persistent_gap"].fillna(False).astype(bool).sum())
    w, h = fit(a["fig4_map_gap.png"]["size"], 760, INNER_H - 150)
    html = (
        head("EDA · Hypothesis 2", f"{len(both)} counties use more H-2A workers than their crops explain")
        + '<div class="body">'
        + img(a, "fig4_map_gap.png", "Map of H-2A workers above or below what each county's crops predict", w, h)
        + '<div class="col">'
        + table(rows, ["County", "Workers, all years", "Predicted from crops", "Years above"], {1, 2, 3})
        + f'<p class="small">Red counties use more H-2A workers than their crops predict. The '
          f"{outlined} outlined are above in most years under one model; these {len(both)} are above "
          "under both models we tried.</p>"
        + '<p class="verdict">Hypothesis 2 supported</p>'
        + "</div></div>"
    )  # fmt: skip
    notes = ("A county is flagged when its actual workers exceed the crop-only prediction in most "
             "years (a sign test), under both a linear crop model (each year left out in turn) and "
             "a decision-tree crop model (each county left out in turn). Source: "
             "reports/models/reliance_gap.csv (notebook 11), figure fig4_map_gap.png.")  # fmt: skip
    return Slide("h2", html, notes, [SRC["dol"], SRC["fsa"]])


def s_task(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    k = int(c["k_sel"].loc[c["k_sel"]["chosen"].astype(bool), "k"].iloc[0])
    html = (
        head("Predictive modeling", "Turning the grower’s questions into prediction tasks")
        + '<div class="body" style="gap:56px">'
        + '<div class="col" style="flex:0.85"><h3>What would help to know in advance</h3>'
        + bullets([
            "How many workers each county had last season",
            "What each county is planting this season, by crop group",
            "Each county’s farm labor and wages paid (Census of Agriculture)",
            "Whether the county used H-2A at all last year",
        ], lg=True)
        + "</div>"
        + '<div class="col" style="flex:1.15;gap:24px">'
        + card("How many certified H-2A workers will each county need next season?", tag="Regression")
        + card("Will a county use any H-2A workers next season?", tag="Classification")
        + card(f"Which counties farm alike? ({k} county types found)", tag="Clustering")
        + "</div></div>"
        + '<p class="story">Our grower’s first question (how many?) is a regression; whether their '
          "county uses H-2A at all is a classification.</p>"
    )  # fmt: skip
    notes = ("Regression is the main task (the forecast); classification is the first step of the "
             "two-step models; clustering groups counties into types, described in the written "
             "report. Sources: reports/cluster/k_selection.csv (notebook 12).")  # fmt: skip
    return Slide("task", html, notes, [])


def s_setup(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    m = c.config.models
    cells = []
    for y in range(f["cy_min"], f["fc_year"] + 1):
        role, cls = (("train", "train") if y <= m.train_end else ("tune", "tune") if y == m.val_year
                     else ("test", "test") if y == m.test_year else ("forecast", "fc"))  # fmt: skip
        cells.append(f'<div class="y {cls}"><b>{y}</b><span>{role}</span></div>')
    html = (
        head("Experiment", "Train on the past, then test on years the models never saw")
        + '<div class="body stack" style="gap:40px">'
        + f'<div class="timeline">{"".join(cells)}</div>'
        + '<div class="body" style="gap:64px">'
        + '<div class="col"><h3>Models</h3>'
        + bullets([
            "Benchmarks: same as last year; average of the last 3 years",
            "Acres only: workers per acre of each crop group",
            "Regression and decision-tree models, in one step or two "
            "(first “will the county use H-2A?”, then “how many?”)",
        ])
        + "</div>"
        + '<div class="col"><h3>How we score them</h3>'
        + bullets([
            "Average miss: how many workers per county the forecast is off by (mean absolute error)",
            "A model is only useful if it beats “same as last year”",
            "For “will the county use H-2A?”: how well it ranks users above non-users "
            "(ROC AUC; 1.0 is perfect)",
        ])
        + "</div></div>"
        + '<p class="story">For our grower, a forecast earns trust only if it would have worked in a '
          "year it never saw.</p></div>"
    )  # fmt: skip
    notes = (f"Split by time only, never at random: train up to {m.train_end}, tune on {m.val_year}, "
             f"test on {m.test_year}; the {f['fc_year']} forecast is made from {m.hurdle.forecast_origin}. "
             "Split years come from configs/default.yaml (models.train_end, val_year, test_year).")  # fmt: skip
    return Slide("setup", html, notes, [])


def s_results(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    m = c.config.models
    t = f["test"]
    best = f["best_test"]
    beaten = bool((t.drop("persistence") < t["persistence"]).any())
    clf = c["clf"]
    ct = clf[clf["crop_year"] == m.test_year].set_index("classifier")
    top_feat = str(c["imp"].iloc[0]["feature"])
    w, h = fit(a["fig9_model_mae.png"]["size"], 1080, INNER_H - 150)
    title = ("Last year’s count is still the best forecast of next season" if not beaten
             else "A model beats last year’s count on the test year")  # fmt: skip
    html = (
        head("Results", title)
        + '<div class="body">'
        + img(a, "fig9_model_mae.png", "Average miss per county for each model, tuning and test years", w, h)
        + '<div class="col">'
        + stat(n(t["persistence"], 1), f"workers per county: average miss of “same as last year”, {m.test_year}")
        + stat(n(t[best], 1), f"average miss of the best model ({MODEL[best].lower()})")
        + stat(f"{ct.loc[best, 'roc_auc']:.2f}", "score for “will the county use H-2A?” (ROC AUC, 1.0 is perfect)")
        + f'<p class="small">The most useful input: {FEATURE.get(top_feat, top_feat)}.</p>'
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Test year {m.test_year}, scored on the same counties for every model. The rule "
             f"“used H-2A last year” scores {ct.loc['lag1_any', 'roc_auc']:.2f} on the same question. "
             "Sources: reports/models/backtest.csv, hurdle_backtest.csv, hurdle_classifier.csv, "
             "hurdle_importance.csv (notebooks 08 and 10), figure fig9_model_mae.png.")  # fmt: skip
    return Slide("results", html, notes, [SRC["models"]])


def s_forecast(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    y = f["fc_year"]
    fc = f["fc_df"]  # all counties: the same totals as the map and the story slide
    obs, p = float(fc["actual"].sum()), float(fc["persistence"].sum())
    w, h = fit(a["fig12_forecast_latest.png"]["size"], 1080, INNER_H - 150)
    html = (
        head(f"Forecast for {y}", f"{n(obs)} workers certified for {y} so far, "
                                  f"{signed_pct(obs / p - 1)} versus the forecast")
        + '<div class="body">'
        + img(a, "fig12_forecast_latest.png", f"Forecast and certified workers so far, crop year {y}, largest counties", w, h)
        + '<div class="col">'
        + stat(n(p), f"workers forecast for {y} (same as last year)")
        + stat(n(obs), f"certified so far (applications received to {f['asof']})")
        + f'<p class="small">Applications for {y} jobs filed after {f["asof"]} are not in the data '
          "yet, so the count can still rise.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = ("Counties with crop acres on record, so every model is compared on the same counties. "
             "Sources: data/processed/predictions_hurdle.parquet (notebook 10), "
             "data/interim/h2a/h2a_mi_cases_geo.parquet, figure fig12_forecast_latest.png.")  # fmt: skip
    return Slide("forecast", html, notes, [SRC["models"], f"{SRC['dol']}, FY{y}"])


def s_takeaways(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    t = f["test"]
    bz = f["beta"]
    both = [tc(k) for k in f["gap_both"]]
    nass_years = sorted(int(y) for y in c["panel"]["nass_census_year"].dropna().unique())
    html = (
        head("Back to the grower", "What the data tells our fruit grower")
        + '<div class="body stack" style="gap:32px">'
        + '<div class="cards">'
        + card("Plan from last year’s count",
               f"No model beat it: it missed by {n(t['persistence'], 1)} workers per county in "
               f"{c.config.models.test_year}.", tag="Forecast")
        + card("Fresh fruit and vegetables set the need",
               f"{n(bz['fresh_fruit'])} and {n(bz['fresh_veg'])} workers per 1,000 acres; "
               "field crops need none.", tag="Hypothesis 1")
        + "</div><div class=\"cards\">"
        + card(f"{len(both)} counties rely on H-2A beyond their crops", and_list(both) + ".",
               tag="Hypothesis 2")
        + card("Limits", "", tag="What to watch",
               items=[f"{f['latest']} is still being filed",
                      f"{max(c.config.fsa.crop_years)} acres are an early snapshot, not final",
                      f"Census of Agriculture only for {and_list([str(y) for y in nass_years])}"])
        + "</div></div>"
    )  # fmt: skip
    notes = ("Each line restates a computed result from the earlier slides. Limits: the latest "
             "acreage file is an August snapshot, and early snapshots understate final acres "
             "(reports/features/fsa_snapshot_timing.csv). Full report: reports/final/report.md.")  # fmt: skip
    return Slide("takeaways", html, notes, [SRC["models"]])


def s_team(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    ppl = f["people"]
    t = f["test"]
    bt = c["backtest"]
    acres = float(bt[(bt["rows"] == "common") & (bt["crop_year"] == c.config.models.test_year)
                     & (bt["model"] == "nnls")]["mae"].iloc[0])  # fmt: skip
    dropped = int(c["join"]["table_only_dropped"].sum())
    cols = "".join(
        f'<div class="card person"><p class="tag">{escape(p["role"])}</p><h3>{escape(p["name"])}</h3>'
        + bullets(p["tasks"])
        + "</div>"
        for p in ppl["team"]
    )
    html = (
        head("Learning and task assignments", "Who did what, and what we learned")
        + '<div class="body stack" style="gap:40px">'
        + f'<div class="cards">{cols}</div>'
        + '<div class="col" style="gap:14px"><h3>What we learned</h3>'
        + bullets([
            f"A simple rule is hard to beat: “same as last year” missed by {n(t['persistence'], 1)} "
            f"workers per county; acres alone missed by {n(acres, 1)}.",
            f"Join on codes, not names: all {n(f['panel_rows'])} county-years kept, {dropped} lost.",
            "Blank is not zero: missing data stays blank and flagged.",
        ])
        + "</div></div>"
    )  # fmt: skip
    notes = ("Names and task lists come from configs/slides.yaml. The lessons restate results: "
             "reports/models/backtest.csv, reports/panel/join_diagnostics.csv.")  # fmt: skip
    return Slide("team", html, notes, [])


def s_qa(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    notes = ("Questions and answers. Code, notebooks and the full report are in the repository: "
             "uv run python -m h2a_exposure.run_all rebuilds every output from the raw files.")  # fmt: skip
    return Slide("qa", "<h1>QA</h1>", notes, [], cls="qa", footer=False)


SLIDES: list[Maker] = [
    s_cover, s_story, s_data, s_prep, s_where, s_hypotheses, s_h1, s_h2, s_task, s_setup,
    s_results, s_forecast, s_takeaways, s_team, s_qa,
]  # fmt: skip
SECTIONS = [  # (first slide id, one sentence)
    ("cover", "The grower, the problem and the data."),
    ("hypotheses", "Hypotheses checked with exploratory analysis."),
    ("task", "Predictive modeling: the task, the experiment and the results."),
    ("takeaways", "What it means, who did what, and questions."),
]


# ── build ───────────────────────────────────────────────────────────────────────


def load_assets(config: Config, preview: bool = False) -> dict[str, Any]:
    """Asset urls, checked against the figures on disk (the uploaded file must be the current one).

    With preview=True every figure is served from its local file instead (no check), to look at
    the slides before uploading.
    """
    from PIL import Image

    out = config.paths.reports / "final" / "slides"
    spec = json.loads((out / "assets.json").read_text(encoding="utf-8"))
    figs = config.paths.reports / "figures"
    assets: dict[str, Any] = {}
    names_ = sorted(p.name for p in figs.glob("*.png")) if preview else list(spec["figures"])
    for name in names_:
        p = figs / name
        if preview:
            url = p.resolve().as_uri()
        else:
            v = spec["figures"][name]
            got = sha256_file(p)
            if got != v["sha256"]:
                raise ValueError(f"{name} changed since it was uploaded to the deck "
                                 f"({got[:12]} != {v['sha256'][:12]}): re-upload it and update assets.json")  # fmt: skip
            url = v["url"]
        with Image.open(p) as im:
            assets[name] = {"url": url, "size": im.size}
    return assets


def render(s: Slide, page: int, total: int) -> str:
    foot = ""
    if s.footer:
        src = "Source: " + "; ".join(s.sources) if s.sources else ""
        foot = f'<div class="foot"><span>{escape(src)}</span><span>{page} / {total}</span></div>'
    cls = f' class="{s.cls}"' if s.cls else ""
    notes = escape(s.notes)
    return f'<section id="{s.id}"{cls}>\n{s.html}\n{foot}\n<aside>{notes}</aside>\n</section>\n'


def deck_index(slides: list[Slide], now: str) -> dict[str, Any]:
    ids = [s.id for s in slides]
    return {
        "v": 5,
        "createdOnFiles": {"v": 1, "at": now},
        "lists": "css",
        "format": {"v": 1, "shared": ["project/deck.css"]},
        "title": TITLE,
        "cover": ids[0],
        "order": ids,
        "sections": {
            f"s{i}": {"description": d, "start": sid}
            for i, (sid, d) in enumerate(SECTIONS, 1)
            if sid in ids
        },
        "faces": {
            k: {"family": fam, "href": f"https://fonts.googleapis.com/css2?{q}&display=swap"}
            for k, (fam, q) in FONTS.items()
        },
        "designSystems": [],
    }


def run(config: Config, preview: bool = False) -> Path:
    c = load(config)
    assets = load_assets(config, preview)
    f = deck_facts(c)
    f["people"] = people(config)
    slides = [mk(c, f, assets) for mk in SLIDES]
    ids = [s.id for s in slides]
    assert len(ids) == len(set(ids)), "slide ids must be unique"
    assert len(ids) <= MAX_SLIDES, f"{len(ids)} slides; at most {MAX_SLIDES}"
    out = config.paths.reports / "final" / "slides" / "project"
    (out / "slides").mkdir(parents=True, exist_ok=True)
    for old in (out / "slides").glob("*.html"):
        if old.stem not in ids:
            old.unlink()
    idx_path = out / "deck.json"
    # keep the creation time of an existing deck index (the deck was created once)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if idx_path.exists():
        now = json.loads(idx_path.read_text(encoding="utf-8"))["createdOnFiles"]["at"]
    idx_path.write_text(json.dumps(deck_index(slides, now), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")  # fmt: skip
    (out / "deck.css").write_text(CSS, encoding="utf-8")
    for i, s in enumerate(slides, 1):
        (out / "slides" / f"{s.id}.html").write_text(render(s, i, len(slides)), encoding="utf-8")
    log.info(
        "wrote %d slides to %s%s", len(slides), out, " (preview: local figures)" if preview else ""
    )
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate the slide deck from the outputs (E10-3)")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--preview", action="store_true",
                        help="use the local figure files (no upload check), for a look before uploading")  # fmt: skip
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()), preview=args.preview)


if __name__ == "__main__":
    main()
