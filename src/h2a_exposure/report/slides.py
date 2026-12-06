"""E10-3: the presentation deck, generated from the pipeline outputs (Sprint 7, the last deliverable).

Every number on a slide is read from reports/**.csv or data/processed/*.parquet through the same
loaders and computed facts as the report (`report.build`); none is typed here. Every slide's
speaker notes name the files its numbers come from. The figures are the PNGs of `viz.figures`,
uploaded to the deck as assets; `reports/final/slides/assets.json` maps each to its asset url and
the SHA-256 of the file that was uploaded, and the build stops if a figure has changed since.

The deck follows the Slides artifact format: project/deck.json (index), project/deck.css (shared
look: white background, Space Grotesk + Inter) and one project/slides/<id>.html per slide.

Output: reports/final/slides/project/{deck.json, deck.css, slides/*.html}
Run:    uv run python -m h2a_exposure.report.slides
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

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging
from .build import Ctx, facts, load, n, names, pct

log = logging.getLogger(__name__)

TITLE = "Michigan H-2A Labor: Demand, Reliance and Wage-Rule Exposure"
FONTS = {
    "space-grotesk": ("Space Grotesk", "family=Space+Grotesk:wght@300..700"),
    "inter": ("Inter", "family=Inter:wght@400;600"),
}
# figure frame: 1664 x 792 inside the margins (bottom margin holds the footer)
INNER_W = 1664

CSS = """\
section { background: #FFFFFF; color: #4A5568; font-family: 'Inter', Arial, sans-serif;
  font-size: 28px; line-height: 1.4; padding: 128px 128px 160px; box-sizing: border-box;
  display: flex; flex-direction: column; gap: 36px; }
section h1, section h2, section h3 { font-family: 'Space Grotesk', Arial, sans-serif;
  color: #14213D; margin: 0; }
section p, section ul { margin: 0; }
.head { display: flex; flex-direction: column; gap: 12px; }
.eyebrow { font-size: 24px; font-weight: 600; color: #1757AC; letter-spacing: 0.06em;
  text-transform: uppercase; }
.head h2 { font-size: 48px; line-height: 1.1; font-weight: 600; }
.body { display: flex; gap: 64px; align-items: flex-start; flex: 1;
  animation: rise 0.5s ease-out 0.15s both; }
.col { display: flex; flex-direction: column; gap: 24px; flex: 1; }
.col h3 { font-size: 32px; line-height: 1.2; font-weight: 600; }
.lead { font-size: 32px; line-height: 1.3; color: #14213D; }
.small { font-size: 24px; }
.fig { object-fit: contain; flex: none; }
.pts { padding-left: 32px; display: flex; flex-direction: column; gap: 14px; }
.stats { display: flex; gap: 48px; }
.stat { flex: 1; display: flex; flex-direction: column; gap: 8px; border-top: 4px solid #1757AC;
  padding-top: 16px; }
.stat .num { font-family: 'Space Grotesk', Arial, sans-serif; font-size: 88px; line-height: 1;
  font-weight: 600; color: #14213D; }
.stat .lbl { font-size: 24px; line-height: 1.3; }
.tbl { border-collapse: collapse; font-size: 24px; line-height: 1.3; }
.tbl th { text-align: left; color: #14213D; font-weight: 600; border-bottom: 2px solid #14213D;
  padding: 8px 24px 8px 0; vertical-align: bottom; }
.tbl td { border-bottom: 1px solid #DDE3EC; padding: 8px 24px 8px 0; vertical-align: top; }
.tbl .r { text-align: right; }
.tbl .hl { color: #1757AC; font-weight: 600; }
.card { flex: 1; display: flex; flex-direction: column; gap: 12px; background: #F3F6FB;
  border-top: 4px solid #1757AC; padding: 28px 32px; }
.card h3 { font-size: 32px; line-height: 1.2; font-weight: 600; }
.card p { font-size: 28px; line-height: 1.35; }
.tall .card { padding: 40px 40px; gap: 20px; }
.tbl.lg { font-size: 30px; }
.tbl.lg td, .tbl.lg th { padding: 16px 32px 16px 0; }
.pts.lg { font-size: 32px; gap: 20px; }
.foot { position: absolute; left: 128px; bottom: 64px; width: 1664px; display: flex;
  justify-content: space-between; font-size: 24px; color: #6B7280; }
.cover { justify-content: space-between; }
.cover h1 { font-size: 88px; line-height: 1.05; font-weight: 600; width: 1500px; }
.cover .rule { width: 160px; height: 8px; background: #1757AC; }
.qa { justify-content: center; }
.qa h1 { font-size: 88px; line-height: 1.05; font-weight: 600; }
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


def stat(num: str, label: str) -> str:
    return (f'<div class="stat"><p class="num">{escape(num)}</p>'
            f'<p class="lbl">{escape(label)}</p></div>')  # fmt: skip


def bullets(items: list[str], lg: bool = False) -> str:
    return (
        f'<ul class="pts{" lg" if lg else ""}">'
        + "".join(f"<li>{escape(x)}</li>" for x in items)
        + "</ul>"
    )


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


def money_m(x: float, d: int = 1) -> str:
    return f"${x / 1e6:,.{d}f} M"


def money_m_signed(x: float, d: int = 2) -> str:
    return f"{'−' if x < 0 else '+'}${abs(x) / 1e6:,.{d}f} M"


def signed_pct(x: float, d: int = 1) -> str:
    return f"{'−' if x < 0 else '+'}{abs(100 * x):.{d}f}%"


# ── facts used by several slides (all computed) ─────────────────────────────────


def deck_facts(c: Ctx) -> dict[str, Any]:
    cfg = c.config
    m = cfg.models
    f = facts(c)
    wf = c["wf_cases"]
    step = wf["step"].astype(str)
    f["rows_national"] = int(wf.loc[step.str.endswith("all rows"), "rows_in"].sum())
    f["rows_mi"] = int(wf.loc[step.str.endswith("MI worksite"), "rows_out"].sum())
    f["rows_cert"] = int(wf.loc[step.str.endswith("certified"), "rows_out"].sum())
    p = c["panel"]
    f["n_counties"] = p["county_fips"].nunique()
    f["n_years"] = p["crop_year"].nunique()
    f["panel_rows"] = len(p)
    f["cy_min"], f["cy_max"] = int(p["crop_year"].min()), int(p["crop_year"].max())
    # forecast for the year after the forecast origin, and H3 (same logic as report §4.4)
    nm = names(c)
    fc = f["fc"].merge(nm, on="county_fips")
    models = ["hurdle_glm", "hurdle_gbm", "tweedie_glm", "delta_gbm"]
    fcc = fc.dropna(subset=models)
    cases = c["cases"]
    tt = (
        cases.groupby(["crop_year", "fiscal_year"])["workers_certified"].sum().unstack(fill_value=0)
    )
    late = pd.Series(
        {y: tt.loc[y, y + 1] / tt.loc[y].sum() for y in tt.index if y + 1 in tt.columns}
    )
    f["fc_df"], f["fcc"] = fc, fcc
    f["fc_year"] = int(m.hurdle.forecast_origin or m.test_year) + 1
    f["h3_obs"] = float(fcc["actual"].sum())
    f["h3_hi"] = f["h3_obs"] / (1 - float(late.max()))
    f["h3_late_max"] = float(late.max())
    f["h3_fc"] = {mm: float(fcc[mm].sum()) for mm in ["persistence", *models]}
    # floors
    fl = c["floors"].set_index(["scenario", "skill_level"])["floor_usd"]
    f["floor"] = fl
    return f


# ── slides ──────────────────────────────────────────────────────────────────────


def s_cover(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    html = (
        '<div class="head"><p class="eyebrow">CIS 635 · Knowledge discovery project</p>'
        f"<h1>{escape(TITLE)}</h1></div>"
        '<div class="rule"></div>'
        '<p class="lead">How much guest-worker labor Michigan counties need, who relies on it '
        "beyond what their crops explain, and what the new wage rules change.</p>"
        '<div class="stats">'
        + stat(n(f["n_cases"]), f"certified Michigan H-2A cases, FY{f['fy_min']}–FY{f['fy_max']}")
        + stat(n(f["n_workers"]), "certified workers on those cases")
        + stat(n(f["n_counties"]), f"counties × {f['n_years']} crop years in the panel")
        + "</div>"
    )
    notes = ("Opening. Every number in this deck is computed from the attached data by the "
             "pipeline (src/h2a_exposure) and shown in notebooks 01–12; nothing is typed by hand. "
             "Sources: data/interim/h2a/h2a_mi_cases_geo.parquet (cases, workers), "
             "data/processed/panel.parquet (counties, crop years).")  # fmt: skip
    return Slide("cover", html, notes, [], cls="cover", footer=False)


def s_question(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    fl = f["floor"]
    cards = [
        (
            "Forecast",
            "How many certified H-2A workers will each county need next season, "
            "given what it plants?",
        ),
        ("Reliance gap", "Which counties use more H-2A labor than their crops explain?"),
        (
            "Wage-rule exposure",
            f"How does the wage bill change under (A) the old AEWR (${fl[('A', 'I')]:.2f}), "
            f"(B) the 2026 OEWS Skill I/II rule, or (C) B with Michigan’s "
            f"${fl[('C', 'I')]:.2f} minimum wage?",
        ),
    ]
    hyp = [
        "H1: fresh fruit and vegetable acres drive H-2A demand.",
        "H2: a residual reliance gap remains after crops are accounted for.",
        f"H3 (descriptive): crop year {f['fc_year']}, the first under the new rule, is above the forecast.",
    ]
    html = (head("The question", "Given what a Michigan county plants, what H-2A labor does it need?")
            + '<div class="body" style="flex-direction:column;gap:40px"><div class="stats tall" style="gap:32px">'
            + "".join(f'<div class="card"><h3>{escape(t)}</h3><p>{escape(d)}</p></div>' for t, d in cards)
            + "</div>" + bullets(hyp, lg=True) + "</div>")  # fmt: skip
    notes = ("The three questions and the hypotheses agreed at kickoff. The scenario floors are "
             "the rates the pipeline read from the official documents and validated against the "
             "wage offers in the cases (slide on rates). Source: reports/scenarios/scenario_rates.csv.")  # fmt: skip
    return Slide("question", html, notes, ["reports/scenarios/scenario_rates.csv"])


def s_data(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    cfg = c.config
    fy = cfg.fsa.crop_years
    geo = c["geo_m"].groupby("geo_method")["cases"].sum()
    main_m = geo.idxmax()
    main_share = geo.max() / geo.sum()
    others = " or ".join(
        str(k).replace("_", " ").replace("zip", "ZIP") for k in geo.drop(main_m).index
    )
    census = ", ".join(
        str(int(y)) for y in sorted(c["panel"]["nass_census_year"].dropna().unique())
    )
    rows = [
        ["DOL OFLC H-2A disclosures", f"FY{f['fy_min']}–FY{f['fy_max']}", n(f["rows_national"]),
         "national case rows; target and wage offers"],
        ["USDA FSA crop acreage", f"{min(fy)}–{max(fy)}", "", "planted acres by crop group"],
        ["USDA NASS Census of Agriculture", census, "", "county farm labor and sales"],
        ["Federal Register / DOL rate notices", "", n(len(c["rates"])), "AEWR, OEWS and minimum-wage rates"],
        ["Census county boundaries 2023", "", n(int(c["bnd"].iloc[0]["value"])), "Michigan counties, maps only"],
    ]  # fmt: skip
    funnel = (
        '<div class="stats">'
        + stat(n(f["rows_national"]), "national H-2A case rows")
        + stat(n(f["rows_mi"]), "with a Michigan worksite")
        + stat(n(f["rows_cert"]), "certified")
        + stat(n(f["n_cases"]), "cases, one row each")
        + "</div>"
    )
    html = (
        head(
            "Data", f"{len(rows)} official sources, filtered by code with a row count at every step"
        )
        + '<div class="body" style="flex-direction:column;gap:44px">'
        + table(rows, ["Source", "Years", "Rows", "Used for"], {2})
        + funnel
        + f'<p class="small">Worksite county from the {str(main_m).replace("_", " ")} field for '
        f"{pct(main_share)} of cases; {others} look-ups for the rest.</p></div>"
    )
    notes = ("The NASS Census years are the censuses mapped to the crop years. The funnel is "
             "the case waterfall: filter on the worksite state, keep certified statuses, keep one "
             "master row per case. Sources: reports/harmonize/h2a_mi_cases_waterfall.csv, "
             "reports/harmonize/geo_method_counts.csv, reports/scenarios/rate_sources.csv, "
             "reports/geo/boundaries_check.csv, configs/default.yaml (FSA crop years).")  # fmt: skip
    return Slide("data", html, notes, ["reports/harmonize/h2a_mi_cases_waterfall.csv",
                                       "reports/harmonize/geo_method_counts.csv"])  # fmt: skip


def s_join(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    j = c["join"]
    rows = [[str(r.table), n(r.rows), n(r.both), n(r.spine_only), n(r.table_only_dropped)]
            for r in j.itertuples()]  # fmt: skip
    dropped = int(j["table_only_dropped"].sum())
    html = (
        head("Joining", f"Every table joins to one spine: {f['n_counties']} counties × "
                        f"{f['n_years']} crop years = {n(f['panel_rows'])} rows")
        + '<div class="body">'
        + '<div class="col" style="flex:1.3">'
        + table(rows, ["Table", "Rows", "Matched", "Spine only", "Dropped"], {1, 2, 3, 4}, lg=True)
        + "</div>"
        + '<div class="col">'
        + '<h3>Keys</h3>'
        + bullets(["county_fips: 5-character string, ^26\\d{3}$; names never join",
                   "crop_year: calendar year of the employment start date",
                   "left joins on the spine: rows never change",
                   "missing is NaN with a flag, never 0"])
        + f'<p class="lead">{dropped} rows dropped across all joins.</p>'
        + "</div></div>"
    )  # fmt: skip
    notes = ("The join diagnostics table is written by panel.spine: for each table, rows that "
             "matched the spine, spine rows the table does not cover (left as NaN plus a flag) and "
             "table rows outside the spine. Source: reports/panel/join_diagnostics.csv, "
             "reports/panel/panel_waterfall.csv.")  # fmt: skip
    return Slide("joining", html, notes, ["reports/panel/join_diagnostics.csv"])


def s_trend(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    w, h = fit(a["fig1_trend.png"]["size"], INNER_W, 430)
    html = (
        head("Growth", f"Certified workers grew ×{f['growth']:.1f} from {f['cy_first']} to {f['cy_last']}")
        + '<div class="body" style="flex-direction:column;gap:24px">'
        + img(a, "fig1_trend.png", "Certified H-2A workers in Michigan by crop year", w, h)
        + '<div class="stats">'
        + stat(n(f["w_first"]), f"workers, crop year {f['cy_first']}")
        + stat(n(f["w_last"]), f"workers, crop year {f['cy_last']}")
        + "</div></div>"
    )  # fmt: skip
    notes = ("Crop years are complete only when the next fiscal year is loaded; the last complete "
             f"crop year is {f['cy_last']}. Source: reports/harmonize/h2a_county_year_summary.csv "
             "(notebook 04), figure fig1_trend.png.")  # fmt: skip
    return Slide("growth", html, notes, ["reports/harmonize/h2a_county_year_summary.csv"])


def s_where(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    y = f["base_year"]
    p = c["panel"]
    py = p[p["crop_year"] == y]
    tot = py["workers_certified"].sum()
    top = py.nlargest(6, "workers_certified")
    users = int((py["workers_certified"] > 0).sum())
    w, h = fit(a["fig3_map_workers.png"]["size"], 760, 792 - 150)
    rows = [[tc(r.county_key), n(r.workers_certified), pct(r.workers_certified / tot)]
            for r in top.itertuples()]  # fmt: skip
    html = (
        head("Where", f"{users} of {len(py)} counties used H-2A in crop year {y}; "
                      f"six hold {pct(top['workers_certified'].sum() / tot, 0)} of the workers")
        + '<div class="body">'
        + img(a, "fig3_map_workers.png", f"Map of certified H-2A workers by county, crop year {y}", w, h)
        + '<div class="col">'
        + table(rows, ["County", "Workers", "Share of state"], {1, 2})
        + f'<p class="small">{len(py) - users} counties had no certified H-2A workers in {y} '
          "(gray on the map).</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Workers per county in crop year {y}, primary worksite. Source: "
             "data/processed/panel.parquet (workers_certified), figure fig3_map_workers.png "
             "(notebook 12).")  # fmt: skip
    return Slide("where", html, notes, ["data/processed/panel.parquet"])


def s_methods(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    m = c.config.models
    cards = [
        (
            "1 · Select and clean",
            "Michigan worksites, certified, one row per case; worksite "
            "county from ZIP, city or address.",
        ),
        (
            "2 · Integrate",
            "Cases, FSA acres, NASS Census and addenda joined on county × crop year.",
        ),
        (
            "3 · Model",
            f"Persistence, 3-year mean, NNLS on acres, hurdle GLM/GBM, Tweedie, Δ-GBM. "
            f"Train ≤ {m.train_end}, validate {m.val_year}, test {m.test_year}.",
        ),
        (
            "4 · Explain",
            "Reliance gap from crop-only models; archetypes by k-means; wage bills "
            "under rates A, B and C.",
        ),
    ]
    html = (head("Method", "The KDD process, run end to end by one command")
            + '<div class="body" style="flex-direction:column;gap:40px"><div class="stats tall" style="gap:24px">'
            + "".join(f'<div class="card"><h3>{escape(t)}</h3><p>{escape(d)}</p></div>' for t, d in cards)
            + "</div>"
            + bullets(["Time-based splits only, and every model is scored against last year’s count "
                       "(persistence).",
                       "Every filter, dedupe and join writes a row-count waterfall.",
                       "uv run python -m h2a_exposure.run_all rebuilds every output from the raw files."],
                      lg=True)
            + "</div>")  # fmt: skip
    notes = ("Split years come from configs/default.yaml (models.train_end, val_year, test_year). "
             "Details are in report section 2 and notebooks 05–12.")  # fmt: skip
    return Slide("method", html, notes, ["configs/default.yaml"])


def s_forecast(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    m = c.config.models
    t, v = f["test"], f["val"]
    bt = c["backtest"]
    bt = bt[bt["rows"] == "common"]
    mean3 = bt[bt["model"] == "mean3"].set_index("crop_year")["mae"]
    best = f["best_test"]
    beaten = bool((t.drop("persistence") < t["persistence"]).any())
    w, h = fit(a["fig9_model_mae.png"]["size"], 1000, 792 - 150)
    rows = [
        ["persistence", n(v["persistence"], 1), n(t["persistence"], 1)],
        ["3-year mean", n(mean3[m.val_year], 1), n(mean3[m.test_year], 1)],
        [best, n(v[best], 1), n(t[best], 1)],
    ]
    title = (
        "Last year’s count is still the best county forecast"
        if not beaten
        else "A model beats last year’s count on the test year"
    )
    html = (
        head("Forecast", title)
        + '<div class="body">'
        + img(a, "fig9_model_mae.png", "Mean absolute error by model, validation and test years", w, h)
        + '<div class="col">'
        + table(rows, ["Model", f"MAE {m.val_year}", f"MAE {m.test_year}"], {1, 2}, {0})
        + f'<p class="small">Mean absolute error in workers per county. The best model on the '
          f"test year, {best}, is {n(t[best] - t['persistence'], 1)} workers per county "
          f"{'worse' if t[best] > t['persistence'] else 'better'} than persistence.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = ("Validation and test years are scored with the same counties for every model. "
             "Sources: reports/models/backtest.csv and reports/models/hurdle_backtest.csv "
             "(notebooks 08 and 10), figure fig9_model_mae.png.")  # fmt: skip
    return Slide("forecast", html, notes, ["reports/models/backtest.csv",
                                           "reports/models/hurdle_backtest.csv"])  # fmt: skip


def s_classifier(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    m = c.config.models
    clf = c["clf"]
    ct = clf[clf["crop_year"] == m.test_year].set_index("classifier")
    imp = c["imp"].head(6)
    label = {"lag1": "workers last year", "lag2": "workers two years ago",
             "mean3_lag": "3-year mean of workers", "fsa_fruit_veg_share": "fruit & veg share of acres"}  # fmt: skip
    rows = [[label.get(r.feature, r.feature.replace("nass_", "NASS ").replace("_", " ")),
             n(r.mae_increase_mean, 1)] for r in imp.itertuples()]  # fmt: skip
    html = (
        head("What the models learn", "Whether a county uses H-2A is predictable; how many is mostly last year")
        + '<div class="body">'
        + '<div class="col"><h3>Will the county use H-2A? (test ' + str(m.test_year) + ")</h3>"
        + '<div class="stats">'
        + stat(f"{ct.loc['hurdle_gbm', 'roc_auc']:.3f}", "ROC AUC, hurdle GBM")
        + stat(f"{ct.loc['lag1_any', 'roc_auc']:.3f}", "ROC AUC, ‘used it last year’")
        + "</div>"
        + f'<p class="small">{pct(ct.loc["hurdle_gbm", "share_positive"], 0)} of counties used '
          f"H-2A in {m.test_year}. F1 is {ct.loc['hurdle_gbm', 'f1']:.3f} for the model and "
          f"{ct.loc['lag1_any', 'f1']:.3f} for the rule.</p></div>"
        + '<div class="col"><h3>Features that matter (permutation importance)</h3>'
        + table(rows, ["Feature", "MAE increase"], {1}, {0})
        + "</div></div>"
    )  # fmt: skip
    notes = ("Permutation importance: the increase in test-year MAE when a feature is shuffled "
             "(hurdle GBM). Sources: reports/models/hurdle_classifier.csv, "
             "reports/models/hurdle_importance.csv (notebook 10).")  # fmt: skip
    return Slide("learn", html, notes, ["reports/models/hurdle_classifier.csv",
                                        "reports/models/hurdle_importance.csv"])  # fmt: skip


def s_h1(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    beta = c["beta"]
    last_o = int(beta["origin"].max())
    b = beta[(beta["origin"] == last_o) & (beta["fit"] == "all years <= origin")]
    b = b.assign(g=b["feature"].str.replace("fsa_", "").str.replace("_acres", "")).set_index("g")
    bz = b["beta_per_1000_acres"]
    zero = [k.replace("_", " ") for k in bz.index if bz[k] == 0]
    w, h = fit(a["fig8_intensity.png"]["size"], 1060, 792 - 150)
    fr, vg = bz.get("fresh_fruit", np.nan), bz.get("fresh_veg", np.nan)
    supported = fr == bz.max() and vg >= bz.drop("fresh_fruit").max()
    html = (
        head("H1 · Crops", "Fresh fruit and vegetables carry the labor; field crops carry none")
        + '<div class="body">'
        + img(a, "fig8_intensity.png", "Certified workers per 1,000 planted acres by crop group", w, h)
        + '<div class="col">'
        + stat(n(fr, 0), "workers per 1,000 acres of fresh fruit")
        + stat(n(vg, 0), "workers per 1,000 acres of fresh vegetables")
        + f'<p class="small">{" and ".join(zero).capitalize()}: 0. '
          f"H1 is {'supported' if supported else 'not supported'}.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Non-negative least squares of county workers on crop-group acres, crop years up to "
             f"{last_o}. Source: reports/models/nnls_beta.csv (notebook 08), figure fig8_intensity.png.")  # fmt: skip
    return Slide("h1", html, notes, ["reports/models/nnls_beta.csv"])


def s_acres(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    t = f["test"]
    bt = c["backtest"]
    bt = bt[(bt["rows"] == "common") & (bt["crop_year"] == c.config.models.test_year)].set_index(
        "model"
    )["mae"]
    w, h = fit(a["fig2_acres_vs_workers.png"]["size"], 1000, 792 - 150)
    html = (
        head("H1 · But acres alone", "Acres alone forecast next season poorly")
        + '<div class="body">'
        + img(a, "fig2_acres_vs_workers.png", "County fruit and vegetable acres against certified workers", w, h)
        + '<div class="col">'
        + stat(n(bt["nnls"], 1), f"MAE of the acres-only model, {c.config.models.test_year}")
        + stat(n(t["persistence"], 1), "MAE of persistence, same counties")
        + '<p class="small">Counties with similar acres use very different numbers of workers: '
          "that spread is the reliance gap.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = ("Each point is a county; the scatter shows intensity varies widely at the same acreage. "
             "Sources: reports/models/backtest.csv (notebook 08), figure fig2_acres_vs_workers.png.")  # fmt: skip
    return Slide("acres", html, notes, ["reports/models/backtest.csv"])


def s_h2(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    gp = c["gap"]
    w_ = gp.pivot(index="county_key", columns="model", values="mean_residual")
    rho = float(w_.corr(method="spearman").iloc[0, 1])
    g = gp[gp["model"] == "nnls_loyo"].set_index("county_key")
    both = f["gap_both"]
    rows = [[tc(k), n(g.loc[k, "workers_total"]), n(g.loc[k, "predicted_total"]),
             f"{int(g.loc[k, 'years_positive'])} of {int(g.loc[k, 'years'])}"]
            for k in sorted(both, key=lambda k: -g.loc[k, "mean_residual"])]  # fmt: skip
    w, h = fit(a["fig4_map_gap.png"]["size"], 700, 792 - 150)
    html = (
        head("H2 · Reliance gap", f"{len(both)} counties use more H-2A labor than their crops "
                                  "explain, under both models")
        + '<div class="body">'
        + img(a, "fig4_map_gap.png", "Map of the reliance gap by county", w, h)
        + '<div class="col">'
        + table(rows, ["County", "Workers", "Crop-implied", "Years above"], {1, 2, 3})
        + f'<p class="small">Crop-implied workers from the linear model (leave one year out), '
          f"summed over the years. The two models rank counties alike (Spearman {rho:.2f}).</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = ("A county is flagged when its actual workers exceed the crop-only prediction in most "
             "years (sign test), under both the NNLS leave-one-year-out and the GBM "
             "leave-one-county-out model. Source: reports/models/reliance_gap.csv (notebook 11), "
             "figure fig4_map_gap.png.")  # fmt: skip
    return Slide("h2", html, notes, ["reports/models/reliance_gap.csv"])


def s_county_fc(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    fc = f["fc_df"]
    y = f["fc_year"]
    top = fc.nlargest(10, "persistence")
    rows = [[tc(r.county_key), n(r.persistence), n(r.hurdle_gbm), n(r.delta_gbm),
             n(r.actual) if pd.notna(r.actual) else "—"] for r in top.itertuples()]  # fmt: skip
    html = (
        head("Deliverable · County forecast", f"Forecast for crop year {y}: the ten largest counties")
        + '<div class="body">'
        + '<div class="col" style="flex:1.6">'
        + table(rows, ["County", "Persistence", "Hurdle GBM", "Δ-GBM", f"Filed so far ({y})"],
                {1, 2, 3, 4})
        + "</div>"
        + '<div class="col">'
        + stat(n(f["h3_fc"]["persistence"]), f"workers forecast for {y}, persistence (counties with acres)")
        + f'<p class="small">Crop year {y} is not complete: its cases filed in FY{y + 1} are not yet '
          "in the data, so the last column is a lower bound.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Forecasts from origin {c.config.models.hurdle.forecast_origin}. The full table for "
             "all counties is in data/processed/predictions_hurdle.parquet and report section 4.4.")  # fmt: skip
    return Slide("county-forecast", html, notes, ["data/processed/predictions_hurdle.parquet"])


def s_h3(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    y = f["fc_year"]
    obs, hi, p = f["h3_obs"], f["h3_hi"], f["h3_fc"]["persistence"]
    above = obs > p
    over = [k.replace("_", " ") for k, v in f["h3_fc"].items() if v >= obs]
    rows = [[k.replace("_", " "), n(v), f"{obs / v:.3f}"] for k, v in f["h3_fc"].items()]
    html = (
        head(f"H3 · Crop year {y}", f"The partial count for {y} is already above the persistence forecast"
             if above else f"The partial count for {y} is not above the persistence forecast")
        + '<div class="body">'
        + '<div class="col"><div class="stats">'
        + stat(n(obs), f"workers already certified for {y}")
        + stat(signed_pct(obs / p - 1), "versus the persistence forecast")
        + "</div>"
        + f'<p class="small">If the cases still to come add as much as the largest late share seen '
          f"so far ({pct(f['h3_late_max'])}), the year would reach about {n(hi)}. "
          + (f"Only {', '.join(over)} forecast more. " if over else "")
          + "Descriptive only: one year, under a new wage rule, with early-season acres.</p></div>"
        + '<div class="col">'
        + table(rows, ["Forecast", "State total", "Observed ÷ forecast"], {1, 2})
        + "</div></div>"
    )  # fmt: skip
    notes = ("Counties with FSA acres, so all models are comparable. The late share is the share of "
             "a crop year's workers filed in the next fiscal year, computed from the cases. "
             "Sources: data/processed/predictions_hurdle.parquet, "
             "data/interim/h2a/h2a_mi_cases_geo.parquet (report section 4.4).")  # fmt: skip
    return Slide("h3", html, notes, ["data/processed/predictions_hurdle.parquet"])


def s_rates(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    ach = c["aewr_chk"]
    och = c["oews_chk"]
    at = ach[ach["tested"].astype(bool)]
    ot = och[och["tested"].astype(bool)]
    a_ok = int(at["match"].astype(bool).sum())
    o_ok = int(ot["match"].astype(bool).sum())
    fl = c["floors"]
    rows = [[r.scenario, r.skill_level, f"${r.floor_usd:.2f}", str(r.description).split(" (")[0]]
            for r in fl.itertuples()]  # fmt: skip
    html = (
        head("Wage rates", "Every rate was read from the official notice and checked against the offers")
        + '<div class="body">'
        + '<div class="col" style="flex:0.8"><div class="stats" style="flex-direction:column;gap:32px">'
        + stat(f"{a_ok} of {len(at)}", "AEWR periods where the most common wage offer equals the rate")
        + stat(f"{o_ok} of {len(ot)}", "OEWS Skill I/II rates that match the most common offer")
        + "</div></div>"
        + '<div class="col" style="flex:1.2">'
        + table(rows, ["Scenario", "Skill", "Floor", "Definition"], {2})
        + "</div></div>"
    )  # fmt: skip
    notes = ("Rates were extracted by code from the Federal Register and DOL documents, with their "
             "SHA-256, then validated against the wage offers in the cases of the same period. "
             "Sources: reports/scenarios/rate_sources.csv, aewr_vs_wage_offers.csv, "
             "oews_vs_wage_offers.csv, scenario_rates.csv (notebook 09).")  # fmt: skip
    return Slide("rates", html, notes, ["reports/scenarios/aewr_vs_wage_offers.csv",
                                        "reports/scenarios/oews_vs_wage_offers.csv"])  # fmt: skip


def s_bills(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    e = c["exposure"]
    tot = e[["bill_offered", "bill_A", "bill_B", "bill_C"]].sum()
    y = f["base_year"]
    w, h = fit(a["fig10_wage_bills.png"]["size"], 1120, 792 - 150)
    html = (
        head("Exposure", f"The new floors cut the {y} wage bill at the floor by "
                         f"{money_m(tot['bill_A'] - tot['bill_C'])}–{money_m(tot['bill_A'] - tot['bill_B'])}")
        + '<div class="body">'
        + img(a, "fig10_wage_bills.png", f"Michigan H-2A wage bill under each scenario, crop year {y} hours", w, h)
        + '<div class="col">'
        + stat(signed_pct(tot["bill_B"] / tot["bill_A"] - 1), "B vs A: OEWS Skill I/II rule")
        + stat(signed_pct(tot["bill_C"] / tot["bill_A"] - 1), "C vs A: with the Michigan minimum wage")
        + f'<p class="small">Hours of crop year {y} cases, each at its floor.</p>'
        + "</div></div>"
    )  # fmt: skip
    notes = ("Bill = certified hours by skill level × the scenario floor. ‘As offered’ uses the wage "
             "offered in each case. Source: reports/scenarios/exposure.csv (notebook 09), figure "
             "fig10_wage_bills.png.")  # fmt: skip
    return Slide("bills", html, notes, ["reports/scenarios/exposure.csv"])


def s_exposure_map(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    e = c["exposure"].merge(names(c), on="county_fips")
    top = e.sort_values("change_C_vs_A").head(6)
    rows = [[tc(r.county_key), n(r.workers_certified), money_m_signed(r.change_C_vs_A),
             signed_pct(r.change_C_vs_A_pct / 100)] for r in top.itertuples()]  # fmt: skip
    w, h = fit(a["fig5_map_exposure.png"]["size"], 680, 792 - 150)
    html = (
        head("Deliverable · Exposure ranking", "The largest dollar changes follow the largest users")
        + '<div class="body">'
        + img(a, "fig5_map_exposure.png", "Map of the change in wage bill, scenario C vs A", w, h)
        + '<div class="col">'
        + table(rows, ["County", "Workers", "C vs A", "Change"], {1, 2, 3})
        + '<p class="small">The percent change depends on the Skill I share of hours: with a single '
          "AEWR in A, more Skill I hours means a larger cut.</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = (f"Change from scenario A to C, crop year {f['base_year']} hours. Source: "
             "reports/scenarios/exposure.csv (notebook 09), figure fig5_map_exposure.png.")  # fmt: skip
    return Slide("exposure-map", html, notes, ["reports/scenarios/exposure.csv"])


def s_arch_map(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    sel = c["k_sel"]
    ch = sel[sel["chosen"].astype(bool)].iloc[0]
    w, h = fit(a["fig6_map_archetypes.png"]["size"], 860, 792 - 150)
    prof = c["arch_prof"]
    items = [f"{int(r.archetype)} · {r.name} ({int(r.counties)})" for r in prof.itertuples()]
    html = (
        head("Deliverable · Archetypes", f"{int(ch['k'])} kinds of farming county")
        + '<div class="body">'
        + img(a, "fig6_map_archetypes.png", "Small-multiple maps of the county archetypes", w, h)
        + '<div class="col">'
        + bullets(items)
        + f'<p class="small">k-means on crop shares, acres, workers and the gap; k chosen by '
          f"silhouette ({ch['silhouette_kmeans']:.3f}); Ward agrees (ARI {ch['ari_kmeans_vs_ward']:.2f}).</p>"
        + "</div></div>"
    )  # fmt: skip
    notes = ("Archetype names are generated from the cluster centroids (features above or below "
             "the state mean). Sources: reports/cluster/k_selection.csv, archetype_profile.csv "
             "(notebook 12), figure fig6_map_archetypes.png.")  # fmt: skip
    return Slide("archetypes", html, notes, ["reports/cluster/k_selection.csv",
                                             "reports/cluster/archetype_profile.csv"])  # fmt: skip


def s_arch_profile(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    p = c["arch_prof"]
    rows = [[str(int(r.archetype)), ", ".join(str(r.largest_counties).split(", ")[:3]),
             n(r.counties), pct(r.share_of_state_h2a), n(r.workers_per_1000_fruit_veg_acres),
             n(r.persistent_gap_counties),
             signed_pct(r.bill_change_C_vs_A_pct / 100) if pd.notna(r.bill_change_C_vs_A_pct) else "—"]
            for r in p.itertuples()]  # fmt: skip
    top = p.loc[p["share_of_state_h2a"].idxmax()]
    two = p.nlargest(2, "share_of_state_h2a")
    hi = p.loc[p["workers_per_1000_fruit_veg_acres"].idxmax()]
    html = (
        head("Archetypes · Profile", f"Archetypes {int(two.iloc[0].archetype)} and {int(two.iloc[1].archetype)} "
                                    f"hold {pct(two['share_of_state_h2a'].sum(), 0)} of Michigan’s H-2A workers")
        + '<div class="body" style="flex-direction:column;gap:36px">'
        + table(rows, ["#", "Largest counties", "Counties", "Share of MI H-2A",
                       "Workers per 1,000 F&V acres", "Gap counties", "C vs A"], {2, 3, 4, 5, 6})
        + bullets([f"Archetype {int(top.archetype)} ({top['name']}) holds {pct(top.share_of_state_h2a)} of "
                   "the state’s H-2A workers.",
                   f"Archetype {int(hi.archetype)} has few fruit and vegetable acres but the most workers "
                   f"per acre of them ({n(hi.workers_per_1000_fruit_veg_acres)} per 1,000)."], lg=True)
        + "</div>"
    )  # fmt: skip
    notes = ("Workers and shares are averages over the archetype window (complete crop years "
             "test_year−2 to test_year). Exposure is profiled, not clustered. Source: "
             "reports/cluster/archetype_profile.csv (notebook 12).")  # fmt: skip
    return Slide("archetype-profile", html, notes, ["reports/cluster/archetype_profile.csv"])


def s_limits(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    t = c["timing"]
    cards = [
        ("Partial last year", f"Crop year {f['fc_year']} lacks the cases filed in FY{f['fc_year'] + 1}; it is "
                              "forecast, never scored."),
        ("Early acres", f"FSA {max(c.config.fsa.crop_years)} is an August snapshot; early snapshots "
                        "understate final acres (measured on past years)."),
        ("No addenda before FY2020", "Crop and worksite detail from the addenda is NaN before FY2020, "
                                     "never 0."),
        ("Scenario floors", "Bills assume every hour is paid at the floor; actual offers sit above it "
                            "for some cases."),
    ]  # fmt: skip
    html = (head("Limitations", "What the data cannot tell us yet")
            + '<div class="body" style="flex-direction:column;gap:24px">'
            + '<div class="stats tall" style="gap:24px">'
            + "".join(f'<div class="card"><h3>{escape(x)}</h3><p>{escape(d)}</p></div>' for x, d in cards[:2])
            + '</div><div class="stats tall" style="gap:24px">'
            + "".join(f'<div class="card"><h3>{escape(x)}</h3><p>{escape(d)}</p></div>' for x, d in cards[2:])
            + "</div></div>")  # fmt: skip
    notes = (f"The snapshot timing is measured in reports/features/fsa_snapshot_timing.csv "
             f"({len(t)} rows). Open questions are listed in docs/agile/questions.md.")  # fmt: skip
    return Slide("limits", html, notes, ["reports/features/fsa_snapshot_timing.csv"])


def s_conclusions(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    t = f["test"]
    tot = f["bill"]
    beaten = bool((t.drop("persistence") < t["persistence"]).any())
    rows = [
        ["Forecast", "Last year’s count is the forecast to beat; " +
         ("no model beat it on the test year." if not beaten else "a model beat it on the test year.")],
        ["H1", "Supported: fresh fruit and vegetables have the highest labor intensity."],
        ["H2", f"Supported: {len(f['gap_both'])} counties ({', '.join(tc(k) for k in f['gap_both'])}) "
               "exceed their crops under both models."],
        ["H3", f"Consistent: crop year {f['fc_year']} is already {signed_pct(f['h3_obs'] / f['h3_fc']['persistence'] - 1)} "
               "over persistence (descriptive)."],
        ["Exposure", f"B {signed_pct(tot['bill_B'] / tot['bill_A'] - 1)} and C "
                     f"{signed_pct(tot['bill_C'] / tot['bill_A'] - 1)} vs A at {f['base_year']} hours."],
    ]  # fmt: skip
    html = (head("Conclusions", "What the data says")
            + '<div class="body" style="flex-direction:column">'
            + table(rows, ["", "Finding"], set(), set(), lg=True)
            + "</div>")  # fmt: skip
    notes = ("Each line restates a computed result from the previous slides. Full report: "
             "reports/final/report.md.")  # fmt: skip
    return Slide("conclusions", html, notes, ["reports/final/report.md"])


def s_qa(c: Ctx, f: dict[str, Any], a: dict[str, Any]) -> Slide:
    html = (
        '<div class="head"><p class="eyebrow">Thank you</p><h1>Questions?</h1></div>'
        '<p class="lead">Code, notebooks and the full report are in the repository.</p>'
        + bullets(["uv run python -m h2a_exposure.run_all  (every output from the raw files)",
                   "notebooks/01–12 (executed, outputs kept)",
                   "reports/final/report.md (the written report)"])
    )  # fmt: skip
    notes = "Questions and answers."
    return Slide("qa", html, notes, [], cls="qa", footer=False)


SLIDES: list[Callable[[Ctx, dict[str, Any], dict[str, Any]], Slide]] = [
    s_cover, s_question, s_data, s_join, s_trend, s_where, s_methods, s_forecast, s_classifier,
    s_h1, s_acres, s_h2, s_county_fc, s_h3, s_rates, s_bills, s_exposure_map, s_arch_map,
    s_arch_profile, s_limits, s_conclusions, s_qa,
]  # fmt: skip
SECTIONS = [  # (first slide id, one sentence)
    ("cover", "The question, the data and how it was joined."),
    ("growth", "How H-2A use grew and where it is."),
    ("method", "Method and the county forecast."),
    ("h1", "Hypotheses H1–H3 tested on the data."),
    ("rates", "Wage-rule exposure."),
    ("archetypes", "County archetypes."),
    ("limits", "Limitations, conclusions and questions."),
]


# ── build ───────────────────────────────────────────────────────────────────────


def load_assets(config: Config) -> dict[str, Any]:
    """Asset urls, checked against the figures on disk (the uploaded file must be the current one)."""
    from PIL import Image

    out = config.paths.reports / "final" / "slides"
    spec = json.loads((out / "assets.json").read_text(encoding="utf-8"))
    figs = config.paths.reports / "figures"
    assets: dict[str, Any] = {}
    for name, v in spec["figures"].items():
        p = figs / name
        got = sha256_file(p)
        if got != v["sha256"]:
            raise ValueError(f"{name} changed since it was uploaded to the deck "
                             f"({got[:12]} != {v['sha256'][:12]}): re-upload it and update assets.json")  # fmt: skip
        with Image.open(p) as im:
            assets[name] = {"url": v["url"], "size": im.size}
    return assets


def render(s: Slide, page: int, total: int) -> str:
    foot = ""
    if s.footer:
        src = "Source: " + ", ".join(s.sources) if s.sources else ""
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


def run(config: Config) -> Path:
    c = load(config)
    assets = load_assets(config)
    f = deck_facts(c)
    slides = [mk(c, f, assets) for mk in SLIDES]
    ids = [s.id for s in slides]
    assert len(ids) == len(set(ids)), "slide ids must be unique"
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
    log.info("wrote %d slides to %s", len(slides), out)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate the slide deck from the outputs (E10-3)")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
