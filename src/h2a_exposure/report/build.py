"""Project report, built section by section from the pipeline outputs (E10, incremental report).

No number is typed into this file: every figure in the text and tables is read from the files
the pipeline writes (reports/**.csv, data/processed, data/interim) when the report is built.
The narrative explains the steps; the numbers come from the data in the same run.

Sections (build any subset with --sections; default all, in order):
  1  title and introduction
  2  methodology (KDD process, keys, models, evaluation design)
  3  data analysis (ingestion, preprocessing, joining, training set-up)
  4  results and interpretation (forecast, H1, H2, H3, wage-bill exposure, limitations)

Output: reports/final/report.md
Run:    uv run python -m h2a_exposure.report.build [--sections 1,2,3,4]
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)


# ── context: everything the report reads ──────────────────────────────────────


@dataclass
class Ctx:
    config: Config
    t: dict[str, pd.DataFrame] = field(default_factory=dict)

    def __getitem__(self, k: str) -> pd.DataFrame:
        return self.t[k]


FILES = {
    "manifest": ("manifest", None),
    "wf_cases": ("reports", "harmonize/h2a_mi_cases_waterfall.csv"),
    "cy": ("reports", "harmonize/h2a_county_year_summary.csv"),
    "geo_m": ("reports", "harmonize/geo_method_counts.csv"),
    "geo_v": ("reports", "harmonize/geo_lookup_validation.csv"),
    "housing_wf": ("reports", "harmonize/h2a_housing_waterfall.csv"),
    "fsa_wf": ("reports", "features/fsa_county_year_waterfall.csv"),
    "fsa_tot": ("reports", "features/fsa_group_totals.csv"),
    "timing": ("reports", "features/fsa_snapshot_timing.csv"),
    "nass_cov": ("reports", "features/nass_feature_coverage.csv"),
    "addenda_wf": ("reports", "features/addenda_waterfall.csv"),
    "join": ("reports", "panel/join_diagnostics.csv"),
    "panel_wf": ("reports", "panel/panel_waterfall.csv"),
    "panel_cols": ("reports", "panel/panel_columns.csv"),
    "backtest": ("reports", "models/backtest.csv"),
    "beta": ("reports", "models/nnls_beta.csv"),
    "hurdle": ("reports", "models/hurdle_backtest.csv"),
    "clf": ("reports", "models/hurdle_classifier.csv"),
    "imp": ("reports", "models/hurdle_importance.csv"),
    "gap": ("reports", "models/reliance_gap.csv"),
    "rates": ("reports", "scenarios/rate_sources.csv"),
    "cross": ("reports", "scenarios/rate_cross_checks.csv"),
    "aewr_chk": ("reports", "scenarios/aewr_vs_wage_offers.csv"),
    "oews_chk": ("reports", "scenarios/oews_vs_wage_offers.csv"),
    "floors": ("reports", "scenarios/scenario_rates.csv"),
    "exposure": ("reports", "scenarios/exposure.csv"),
    "bnd": ("reports", "geo/boundaries_check.csv"),
    "k_sel": ("reports", "cluster/k_selection.csv"),
    "arch_prof": ("reports", "cluster/archetype_profile.csv"),
    "arch_cent": ("reports", "cluster/archetype_centroids.csv"),
    "arch_feat": ("reports", "cluster/archetype_features.csv"),
}


def load(config: Config) -> Ctx:
    c = Ctx(config)
    for k, (base, rel) in FILES.items():
        path = config.paths.manifest if base == "manifest" else config.paths.reports / str(rel)
        c.t[k] = pd.read_csv(path, dtype={"county_fips": str, "fiscal_or_crop_year": str})
    c.t["panel"] = pd.read_parquet(config.paths.processed / "panel.parquet")
    c.t["cases"] = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet")
    c.t["pred"] = pd.read_parquet(config.paths.processed / "predictions_hurdle.parquet")
    return c


# ── formatting ────────────────────────────────────────────────────────────────


def n(x: Any, d: int = 0) -> str:
    """Thousands separator, d decimals."""
    return f"{float(x):,.{d}f}"


def pct(x: Any, d: int = 1) -> str:
    return f"{100 * float(x):.{d}f}%"


YEARISH = ("year", "origin")  # substrings
YEAR_COLS = {"predicts", "from", "to", "rank", "origin t"}  # exact names


def _cell(v: Any, col: str, floatfmt: str) -> str:
    if v is None or v is pd.NA or (isinstance(v, (float, np.floating)) and np.isnan(v)):
        return "—"
    if isinstance(v, (bool, np.bool_)):
        return "yes" if v else "no"
    year = col.lower() in YEAR_COLS or any(k in col.lower() for k in YEARISH)
    if isinstance(v, (int, np.integer)):
        return str(int(v)) if year else f"{int(v):,}"
    if isinstance(v, (float, np.floating)):
        if year and float(v).is_integer():
            return str(int(v))
        return format(float(v), floatfmt)
    return str(v)


def table(df: pd.DataFrame, floatfmt: str = ",.1f") -> str:
    """Markdown table with every cell formatted here (years without separators, whole-number
    floats as integers, flags as yes/no/not tested) and numbers right-aligned."""
    d = df.copy()
    if "match" in d.columns and pd.api.types.is_float_dtype(d["match"]):
        d["match"] = d["match"].map({1.0: True, 0.0: False})
    if "match" in d.columns:
        d["match"] = d["match"].map(lambda x: "not tested" if x is None or pd.isna(x) else x)
    for col in d.columns:
        whole = pd.api.types.is_float_dtype(d[col]) and (d[col].dropna() % 1 == 0).all()
        f = ",.0f" if whole else floatfmt
        d[col] = [_cell(v, str(col), f) for v in d[col]]
    align = ["right" if pd.api.types.is_numeric_dtype(df[col]) else "left" for col in df.columns]
    return str(d.to_markdown(index=False, disable_numparse=True, colalign=align))


def figure(name: str, caption: str) -> str:
    """Markdown image link relative to reports/final/report.md (figures: viz.figures)."""
    return f"![{caption}](../figures/{name})\n\n*{caption}*"


def names(c: Ctx) -> pd.DataFrame:
    return c["panel"][["county_fips", "county_key"]].drop_duplicates()


def title_case(s: pd.Series) -> pd.Series:
    return s.str.title()


# ── shared computed facts ─────────────────────────────────────────────────────


def facts(c: Ctx) -> dict[str, Any]:
    m = c.config.models
    cases, cy = c["cases"], c["cy"]
    complete = cy[cy["truncated"] == 0]
    first, last = complete.iloc[0], complete.iloc[-1]
    hb = c["hurdle"]
    test = hb[hb["crop_year"] == m.test_year].set_index("model")["mae"]
    val = hb[hb["crop_year"] == m.val_year].set_index("model")["mae"]
    gp = c["gap"]
    pers = gp[gp["persistent_gap"]].groupby("model")["county_key"].apply(set)
    both = sorted(pers.get("nnls_loyo", set()) & pers.get("gbm_loco", set()))
    e = c["exposure"]
    tot = e[["bill_A", "bill_B", "bill_C"]].sum()
    fc = c["pred"][c["pred"]["origin"] == m.hurdle.forecast_origin]
    return {
        "fy_min": int(cases["fiscal_year"].min()),
        "fy_max": int(cases["fiscal_year"].max()),
        "n_cases": len(cases),
        "n_workers": int(cases["workers_certified"].sum()),
        "cy_first": int(first["crop_year"]),
        "cy_last": int(last["crop_year"]),
        "w_first": int(first["workers_certified"]),
        "w_last": int(last["workers_certified"]),
        "growth": float(last["workers_certified"] / first["workers_certified"]),
        "test": test,
        "val": val,
        "best_test": test.drop("persistence").idxmin(),
        "best_val": val.drop("persistence").idxmin(),
        "gap_both": both,
        "bill": tot,
        "base_year": int(e["crop_year"].iloc[0]),
        "fc": fc,
    }


# ── section 1: title and introduction ─────────────────────────────────────────


def s1_intro(c: Ctx) -> str:
    f = facts(c)
    m = c.config.models
    tb = f["test"]
    r = c["rates"]
    oews_from = str(r.loc[r["rate_type"] == "OEWS", "effective_date"].min())
    mw = r[r["rate_type"] == "MI_MIN_WAGE"].sort_values("effective_date").iloc[-1]
    beta = c["beta"]
    b = beta[(beta["origin"] == beta["origin"].max()) & (beta["fit"] == "all years <= origin")]
    b = b.set_index("feature")["beta_per_1000_acres"]
    fv = [k for k in b.index if any(t in k for t in ("fruit", "veg"))]
    h1 = bool((b[fv] > 0).all())
    zero = [k.replace("fsa_", "").replace("_acres", "") for k in b.index if b[k] == 0]
    lines = [
        "# Forecasting Michigan's H-2A Guest-Worker Demand, Reliance and Wage-Rule Exposure",
        "",
        "*County-level evidence from DOL H-2A disclosures, USDA FSA crop acreage and the NASS "
        "Census of Agriculture. CIS-635 KDD project. Every number in this report is computed by "
        "code from the attached data when the report is built "
        "(`uv run python -m h2a_exposure.report.build`); the notebooks in `notebooks/` show each "
        "step with its outputs.*",
        "",
        "## 1. Introduction",
        "",
        "Michigan's fruit, vegetable and nursery growers increasingly hire seasonal workers through "
        "the federal H-2A guest-worker program. In the attached DOL disclosure files, Michigan's "
        f"certified H-2A workers grew from {n(f['w_first'])} in crop year {f['cy_first']} to "
        f"{n(f['w_last'])} in {f['cy_last']} (x{f['growth']:.1f}). Because H-2A wages are set by "
        "federal rule (the Adverse Effect Wage Rate, AEWR), a change of rule changes the wage bill "
        "of every county that relies on the program. The rule changed on "
        f"{oews_from}: the USDA-survey (FLS) based AEWR was replaced by an OEWS-based rate with two "
        f"skill levels, and Michigan's minimum wage rises to ${mw['wage_usd']:.2f} on "
        f"{mw['effective_date']} (rates read from the official documents, section 2.5).",
        "",
        "**Business question.** Given what a Michigan county plants:",
        "",
        "1. how much H-2A labor will it need next season (county forecast)?",
        "2. which counties use more H-2A labor than their crops explain (the **reliance gap**)?",
        "3. how much would their H-2A wage bill change under (A) the old FLS-based AEWR, (B) the "
        "2026 OEWS Skill I/II rule, or (C) B with Michigan's $15.00 minimum wage from 2027?",
        "",
        "**Hypotheses.** H1: fruit and vegetable acres drive H-2A demand. H2: a residual reliance "
        "gap exists after crops are accounted for. H3 (descriptive): crop year 2026, the first "
        "season under the new rule, is above the forecast.",
        "",
        "**Data.** Three sources are joined on a county × crop-year key: "
        f"{f['n_cases']:,} Michigan certified H-2A cases (FY{f['fy_min']}–FY{f['fy_max']}, "
        f"{n(f['n_workers'])} certified worker-slots), FSA planted acres per county and crop for "
        f"crop years {min(c.config.fsa.crop_years)}–{max(c.config.fsa.crop_years)}, and NASS Census "
        "of Agriculture county values (2017, 2022). Official wage-rate documents (Federal Register, "
        "DOL, Michigan statute) supply the scenario rates; they are checked against the wage offers "
        "in the H-2A data.",
        "",
        "**Headline findings** (details in section 4):",
        "",
        f"- **Forecast:** on the held-out test year {m.test_year}, last year's count (persistence) "
        f"has a mean absolute error of {tb['persistence']:.1f} workers per county; the best model "
        f"({f['best_test']}) has {tb[f['best_test']]:.1f}. No model beats persistence, so the "
        "county forecast is persistence; the models add information on *whether* a county uses "
        "H-2A at all and on what drives the level.",
        f"- **H1 {'supported' if h1 else 'NOT supported'}:** the revealed labor intensity "
        f"(workers per 1,000 planted acres) is {'positive' if h1 else 'not positive'} for every "
        f"fruit and vegetable group and zero for {', '.join(zero) or 'no group'}.",
        f"- **H2 supported:** {len(f['gap_both'])} counties use more H-2A labor than their crops "
        f"explain in almost every year under both crop-only models: "
        f"{', '.join(s.title() for s in f['gap_both'])}.",
        f"- **Exposure:** on the {f['base_year']} hours, the state H-2A wage bill at the floor is "
        f"${f['bill']['bill_A'] / 1e6:,.1f} M under A, ${f['bill']['bill_B'] / 1e6:,.1f} M under B "
        f"({pct(f['bill']['bill_B'] / f['bill']['bill_A'] - 1)}) and "
        f"${f['bill']['bill_C'] / 1e6:,.1f} M under C "
        f"({pct(f['bill']['bill_C'] / f['bill']['bill_A'] - 1)}): the new rule lowers the floor, "
        "most where entry-level (Skill I) hours dominate.",
        f"- **Archetypes:** {int(c['k_sel'].loc[c['k_sel']['chosen'].astype(bool), 'k'].iloc[0])} "
        "county archetypes from crop mix, H-2A use and the reliance gap (section 4.6, maps in "
        "figures 2, 4, 5 and 7).",
    ]
    return "\n".join(lines)


# ── section 2: methodology ────────────────────────────────────────────────────


def s2_methods(c: Ctx) -> str:
    cfg = c.config
    m, h, g = cfg.models, cfg.models.hurdle, cfg.models.gap
    gbm = h.gbm
    return "\n".join(
        [
            "## 2. Methodology",
            "",
            "### 2.1 KDD process",
            "",
            "The project follows the KDD process; each step is a pure, tested function with a thin "
            "`run(config)` and a numbered notebook that executes it on the data:",
            "",
            "| KDD step | What was done | Code | Notebook |",
            "|---|---|---|---|",
            "| Selection | Register and hash every raw file; select one file per source and year | `data/stage_raw.py`, `data/verify.py` | 01 |",
            "| Pre-processing | Harmonize H-2A columns across eras; Michigan + certified filter; one row per case; worksite → county | `harmonize/h2a.py`, `geo/geocode.py` | 02, 03 |",
            "| Transformation | County × crop-year target; FSA crop-group acres; NASS Census features; addenda features; the panel join | `harmonize/county_year.py`, `features/*`, `panel/spine.py` | 04–07 |",
            "| Data mining | Baselines, NNLS intensity, hurdle models, reliance-gap models | `models/*` | 08, 10, 11 |",
            "| Interpretation / evaluation | Rolling-origin backtest, permutation importance, gap ranking, wage-bill scenarios | `models/*`, `scenarios/*` | 08–11 |",
            "",
            "### 2.2 Keys and unit of analysis",
            "",
            "- **Geography:** the 5-character county FIPS code (`26` + 3 digits). County names never "
            "join: they are converted to FIPS first.",
            "- **Time:** `crop_year` = the calendar year in which the H-2A job starts (not the DOL "
            "fiscal year, which runs October–September). A crop year *y* gathers cases from the FY "
            "*y* and FY *y+1* files, so it is complete only when both are loaded; the last crop year "
            "is flagged `h2a_year_truncated`.",
            f"- **Unit:** one row per county × crop year: 83 counties × "
            f"{len(cfg.fsa.crop_years)} crop years ({min(cfg.fsa.crop_years)}–"
            f"{max(cfg.fsa.crop_years)}) = {83 * len(cfg.fsa.crop_years)} rows (the *spine*).",
            f"- **Target:** `{m.target}`, the number of H-2A workers certified by DOL for jobs "
            "whose primary worksite is in the county and that start in the crop year.",
            "",
            "### 2.3 Forecast models (next season)",
            "",
            "Every model is fitted only on crop years ≤ *t* (the origin) and predicts *t + 1* "
            "(rolling origin, time-based; no random split):",
            "",
            "| Model | Prediction for county *c*, year *t + 1* | Role |",
            "|---|---|---|",
            "| persistence | *y*(*c*, *t*) | the naive baseline every model must beat |",
            "| mean3 | mean of *y*(*c*, *t−2 … t*) | smoother naive baseline |",
            "| nnls | Σ<sub>g</sub> β<sub>g</sub> · acres<sub>g</sub>(*c*, *t+1*) / 1,000, β ≥ 0, no intercept | revealed labor intensity per crop group (H1) |",
            "| hurdle_glm | P(*y* > 0) from logistic regression × E[*y* \\| *y* > 0] from linear regression on log(1 + *y*) with Duan smearing | two-part model for many zero counties |",
            "| hurdle_gbm | the same two parts with gradient-boosted trees (classifier; Poisson-loss regressor) | non-linear hurdle |",
            f"| tweedie_glm | one-part Tweedie GLM, log link, power {h.tweedie_power} | zeros and amounts in one distribution |",
            "| delta_gbm | *y*(*c*, *t*) + a gradient-boosted correction learned on *y*(*t+1*) − *y*(*t*) | can a model improve on persistence? |",
            "",
            "**Features** (for a row of crop year *r*, all known when forecasting *r* from *r − 1*): "
            "lagged workers *y*(*r−1*), *y*(*r−2*), the 3-year mean of lags and an any-use flag; the "
            f"FSA planted acres of crop year *r* by crop group ({', '.join(h.plant_features)}); and, "
            f"for the tree models, NASS Census values ({', '.join(h.census_features)}). Nothing is "
            "imputed: the tree models take missing values natively; the GLMs use only fully "
            "observed columns on log(1 + x) scale, standardized.",
            "",
            f"**Gradient boosting settings** (scikit-learn `HistGradientBoosting*`, from "
            f"`configs/default.yaml`): {gbm.max_iter} iterations, learning rate {gbm.learning_rate}, "
            f"at most {gbm.max_leaf_nodes} leaves per tree, at least {gbm.min_samples_leaf} rows "
            f"per leaf, L2 penalty {gbm.l2_regularization}, random state {h.random_state}. The "
            "settings are deliberately small: there are only about 80 counties per year.",
            "",
            "**Evaluation.** Origins "
            f"{min(m.backtest_origins)}–{max(m.backtest_origins)}; target years ≤ {m.train_end} are "
            f"backtest, {m.val_year} is validation (model choice) and {m.test_year} is the test year "
            "(reported once). Metrics: mean absolute error (MAE, workers per county), RMSE, MAE on "
            "counties that use H-2A, total error in % of the state total, and Spearman rank "
            "correlation. All models are scored on the same counties (those with FSA acres). The "
            "any-use stage is scored with ROC-AUC, PR-AUC and F1 (probability ≥ 0.5) against the "
            'naive classifier "used H-2A last year".',
            "",
            f"**Permutation importance.** hurdle_gbm is fitted on crop years < {m.test_year} and "
            f"scored on {m.test_year}; each feature is shuffled across counties "
            f"{h.permutation_repeats} times and the mean rise in MAE is its importance.",
            "",
            "### 2.4 Reliance gap (H2)",
            "",
            "The gap is what a county uses beyond what its **crops** explain, so the models use "
            "crop structure only (no lagged workers and no labor columns, which would explain the "
            "reliance away), on complete crop years and FSA counties:",
            "",
            "- **nnls_loyo:** workers ~ planted acres by crop group with non-negative slopes, "
            "leave one year out (fit on the other years, predict the held-out year). Seven "
            "non-negative slopes cannot memorise a county, so holding out a year is enough.",
            "- **gbm_loco:** gradient boosting (Poisson loss) on acres + NASS crop-sales values "
            f"({', '.join(g.census_features)}) + crop year, leave one **county** out: a flexible "
            "model trained on a county's other years would learn its level and hide the gap.",
            "",
            "H-2A grew several-fold over the window, so each year's predictions are scaled to that "
            "year's state total; the residual (actual − scaled prediction) is the county's departure "
            "from its crop-implied share. Per county: mean residual (workers per year), gap ratio "
            "(Σ actual / Σ predicted), years with a positive residual and a one-sided sign test. "
            f"`persistent_gap` = positive in ≥ {g.min_years_positive} years and p < "
            f"{g.sign_test_alpha}. The sign test treats years as independent, which they are not, "
            "so it is a screen rather than a formal test.",
            "",
            "### 2.5 Wage-bill exposure (scenarios A, B, C)",
            "",
            "Hours of the base crop year (the last complete one) are split by skill level: Skill I "
            "= the job order requires fewer than "
            f"{cfg.h2a.skill_ii_min_experience_months} months of experience, Skill II otherwise. "
            "Wage bill = Skill I hours × Skill I floor + Skill II hours × Skill II floor, with every "
            "certified hour paid at the floor (so the comparison isolates the rule; offers above the "
            "floor are reported separately). Floors: A = FLS AEWR in force in 2025; B = OEWS "
            "Skill I / II rates in force on 2026-08-03; C = B with each floor raised to Michigan's "
            "minimum wage in force on 2027-01-01. Change is reported in dollars, percent and as a "
            "share of the county's NASS hired-labor expense.",
            "",
            "**Rates are not typed in.** `scenarios/rate_sources.py` reads each rate from saved "
            "official documents (annual Federal Register AEWR notices, the October 2025 interim "
            "final rule, the DOL FLAG workbook, MCL 408.934). They are validated against the data "
            "in the same run: every AEWR period must equal the most frequent hourly wage offered by "
            "Michigan certified cases starting in that period, and every OEWS period (with enough "
            "cases) must equal the most frequent offer of cases *filed* in that period at that skill "
            "level. A disagreement stops the run.",
            "",
            "### 2.6 County archetypes (unsupervised)",
            "",
            f"Counties with FSA acres are described by the mean over the last "
            f"{cfg.cluster.window_years} complete crop years of: the share of planted acres in each "
            f"crop group ({', '.join(cfg.cluster.share_groups)}), log(1 + fruit and vegetable "
            "acres), log(1 + certified H-2A workers), and asinh of the county's reliance gap "
            f"({cfg.cluster.gap_model}, section 2.4; asinh keeps the sign and compresses the few "
            "very large gaps). Features are standardised to z-scores. k-means "
            f"({cfg.cluster.n_init} random starts) and Ward hierarchical clustering are fitted for "
            f"k = 2 … {cfg.cluster.k_max}; k is the highest mean silhouette among "
            f"k = {cfg.cluster.k_min} … {cfg.cluster.k_max} (k = 2 is reported but only separates "
            "H-2A from non-H-2A counties). The two methods are compared with the adjusted Rand index "
            "(ARI). Each archetype is named by code from its centroid: the features with "
            f"|z| ≥ {cfg.cluster.label_z} (at most three). Wage-bill exposure is *described* per "
            "archetype, not used to form them: a county with no H-2A hours has no percent change, "
            "and inventing one would be imputation.",
        ]
    )


# ── section 3: data analysis ──────────────────────────────────────────────────


def s3_data(c: Ctx) -> str:
    cfg = c.config
    man = c["manifest"]
    used = man[man["selected"].astype(str).str.lower() == "true"]
    inv = (
        used.groupby("kind")
        .agg(
            files=("dest_path", "size"),
            first_year=("fiscal_or_crop_year", "min"),
            last_year=("fiscal_or_crop_year", "max"),
            size_mb=("size_bytes", lambda s: s.sum() / 1e6),
        )
        .reset_index()
    )
    inv = inv[inv["kind"].isin(
        ["h2a_main", "h2a_addendum_a", "h2a_addendum_b_employment", "h2a_addendum_b_housing",
         "fsa_snapshot", "nass"]
    )]  # fmt: skip

    # H-2A funnel per fiscal year
    wf = c["wf_cases"].dropna(subset=["fiscal_year"]).copy()
    wf["fy"] = wf["fiscal_year"].astype(int)
    wf["stage"] = wf["step"].str.replace(r"^FY\d{4} ", "", regex=True)
    fun = wf.pivot_table(index="fy", columns="stage", values="rows_out", aggfunc="first")
    fun = fun[["all rows", "MI worksite", "certified", "one row per case"]].reset_index()
    fun.columns = ["fiscal year", "national rows", "Michigan worksite", "certified", "cases"]
    cases = c["cases"]
    fun["certified workers"] = fun["fiscal year"].map(
        cases.groupby("fiscal_year")["workers_certified"].sum()
    )

    gm = c["geo_m"].groupby("geo_method")[["cases", "workers"]].sum()
    gm["share of cases"] = gm["cases"] / gm["cases"].sum()
    gm = gm.reset_index().sort_values("cases", ascending=False)
    gv = c["geo_v"]
    conflicts = int(cases["geo_conflict"].sum())

    cy = c["cy"].copy()
    cy["truncated"] = cy["truncated"].map({0: "", 1: "yes"})

    # FSA
    tot = c["fsa_tot"].set_index("crop_year")
    fv_cols = [x for x in ["FRESH_FRUIT", "PROCESSED_FRUIT", "FRESH_VEG", "PROCESSED_VEG",
                           "NURSERY_HORT", "FIELD_CROP"] if x in tot.columns]  # fmt: skip
    fsa_t = (tot[fv_cols] / 1000).round(1).reset_index()
    timing = c["timing"]
    ratio = timing.pivot_table(index="crop_group", columns="crop_year", values="august_over_final")
    fv_ratio = ratio.loc[[g for g in ["FRESH_FRUIT", "FRESH_VEG", "PROCESSED_VEG", "FIELD_CROP"]
                          if g in ratio.index]]  # fmt: skip
    rat_t = fv_ratio.T.reset_index().rename(columns={"crop_year": "crop year"})
    fsa_wf = c["fsa_wf"]
    mi_rows = fsa_wf[fsa_wf["step"].str.endswith("Michigan rows")]

    # NASS
    cov = c["nass_cov"]
    cov_t = cov.pivot_table(index="feature", columns="census_year", values="counties_with_value")
    cov_t = cov_t.reset_index()
    cov_t.columns = ["feature", *[f"counties with value {y}" for y in cov_t.columns[1:]]]

    # joining
    panel = c["panel"]
    j = c["join"].rename(columns={
        "table": "source table", "rows": "rows", "both": "matched on key",
        "spine_only": "spine rows without a source row", "table_only_dropped": "source rows not on spine"})  # fmt: skip
    pw = c["panel_wf"][["step", "rows_in", "rows_out", "reason"]]
    pc = c["panel_cols"]
    miss = (
        pc[~pc["source"].isin(["key"])]
        .groupby("source")
        .agg(columns=("column", "size"), mean_missing_share=("missing_share", "mean"))
        .reset_index()
        .sort_values("columns", ascending=False)
    )
    w_panel = int(panel["workers_certified"].sum())
    w_cases = int(cases["workers_certified"].sum())
    fsa_missing = panel[panel["fsa_missing_county"] == 1]
    miss_c = (
        fsa_missing.groupby("county_key")["crop_year"].agg(["min", "max", "size"]).reset_index()
    )

    # training set-up
    m = cfg.models
    eval_rows = []
    for o in [*m.backtest_origins, m.hurdle.forecast_origin]:
        if o is None:
            continue
        tr = panel[(panel["crop_year"] <= o) & (panel["fsa_missing_county"] == 0)]
        y = o + 1
        split = ("test" if y == m.test_year else "validation" if y == m.val_year
                 else "backtest" if y <= m.train_end else "forecast (truncated, not scored)")  # fmt: skip
        eval_rows.append({"origin t": o, "train crop years": f"{panel['crop_year'].min()}–{o}",
                          "training rows (FSA counties)": len(tr), "predicts": y, "split": split})  # fmt: skip
    ev = pd.DataFrame(eval_rows)

    out = [
        "## 3. Data analysis",
        "",
        "### 3.1 Ingestion",
        "",
        "All inputs live in `data/raw/` (read-only) and are registered in `data/MANIFEST.csv` "
        "with a SHA-256 hash; `data.verify` re-hashes them before every run. Excel files are read "
        "once with the calamine engine, every cell as text, and cached as parquet so that no "
        "value is silently converted. Where a source publishes several cumulative snapshots per "
        "year (FSA), only the latest is selected; snapshots are never stacked. Files used:",
        "",
        table(inv.rename(columns={"kind": "source / kind", "size_mb": "size (MB)"})),
        "",
        "FY2026 was added as the Q4 release of the main disclosure file; DOL released no FY2026 "
        "addenda with it, so addendum features for crop year 2026 are *unobserved* (NaN), not "
        "zero. FSA crop year 2026 is the 2026-08-01 snapshot (section 3.3).",
        "",
        "### 3.2 Pre-processing the H-2A disclosures",
        "",
        "The DOL files change layout across three eras (FY2016–18, FY2019, FY2020+), so every "
        "field is read through an approved field map (`configs/field_map.csv`) into canonical "
        "names. Then, per fiscal year: (1) keep rows whose **worksite** state is Michigan; (2) keep "
        "certified cases (status contains CERTIFICATION, including partial and expired "
        "certifications); (3) keep one master row per case (FY2016–19 the primary row, FY2020+ the "
        "first row), so sub-rows never double-count workers. Each filter writes a row-count "
        "waterfall:",
        "",
        table(fun, floatfmt=",.0f"),
        "",
        "Derived fields: start and end dates (FY2019 requested start of need; FY2020+ requested "
        "begin date with the employment begin date as fallback), `crop_year` = year of the start "
        "date, worker-hours = workers × weekly hours × season weeks, the hourly wage offer (only "
        "when the unit is per hour), required experience in months (Skill I / II) and the filing "
        "date. Nothing is imputed: a missing value stays missing.",
        "",
        "**Worksite → county.** County text is matched to FIPS first; a ZIP code (Census ZCTA → "
        "county) and finally a city that lies in a single Michigan county are fallbacks:",
        "",
        table(gm.rename(columns={"geo_method": "method"}), floatfmt=",.3f"),
        "",
        f"The external ZIP and city lookups are validated against the county text the data itself "
        f"carries: ZIP agrees in {pct(gv.set_index('lookup').loc['zip', 'agreement_rate'])} of "
        f"cases and city in {pct(gv.set_index('lookup').loc['city', 'agreement_rate'])}. "
        f"{conflicts} cases have county text and ZIP pointing to different counties; county text "
        "wins (PROVISIONAL, Q5) and the case is flagged.",
        "",
        "**County × crop-year target.** Cases are summed per county and crop year on the spine "
        "(a county with no case has a structural 0):",
        "",
        table(
            cy.rename(
                columns={
                    "crop_year": "crop year",
                    "active_counties": "counties with H-2A",
                    "workers_certified": "certified workers",
                    "worker_hours_m": "worker-hours (M)",
                }
            ),
            floatfmt=",.2f",
        ),
        "",
        figure(
            "fig1_trend.png",
            "Figure 1. Certified H-2A workers and counties using H-2A, by crop "
            "year; the last year is partial.",
        ),
        "",
        figure(
            "fig3_map_workers.png", "Figure 2. Certified H-2A workers by county, base crop year."
        ),
        "",
        "### 3.3 Pre-processing FSA crop acreage",
        "",
        f"Each year's selected snapshot is filtered to Michigan (state code "
        f"{cfg.fsa.michigan_state_code}; {n(mi_rows['rows_out'].min())}–"
        f"{n(mi_rows['rows_out'].max())} rows a year). Each crop × type × intended-use combination "
        "is mapped to one crop group by a rule table (`configs/fsa_crop_group_map.csv`; fresh vs "
        "processed fruit and vegetables, nursery/horticulture, field crops, forage/pasture, other); "
        "an unmapped combination stops the run. Planted acres are summed per county, crop year and "
        "group, and the group totals must equal the input acres. Michigan totals in thousand acres:",
        "",
        table(fsa_t.rename(columns={"crop_year": "crop year"})),
        "",
        "**Snapshot timing.** Crop year 2026 is only available as the 2026-08-01 file; FSA "
        "snapshots are cumulative, so an August file undercounts. For earlier years with both an "
        "early-August and a final snapshot, August acres as a share of final acres:",
        "",
        table(rat_t, floatfmt=".3f"),
        "",
        "Field crops are almost complete in August, but fresh fruit and especially fresh "
        "vegetables can be understated by up to a fifth. The 2026 acres are used as published "
        "(no adjustment); the 2026 forecast must be read with this in mind.",
        "",
        "### 3.4 Pre-processing NASS Census values",
        "",
        "County values from the 2017 and 2022 Census of Agriculture are re-parsed from their raw "
        "text (and must equal NASS's own parsed value). Suppressed cells, (D) and (Z), stay NaN "
        "with a flag. Census 2017 describes crop years 2016–2021 and Census 2022 describes 2022 "
        "onward (`nass.census_for_crop_years`). Coverage:",
        "",
        table(cov_t, floatfmt=",.0f"),
        "",
        "### 3.5 Joining the sources (the panel)",
        "",
        "The three datasets share no common identifier, so they are joined through two keys built "
        "in pre-processing: the 5-digit county FIPS and the crop year. The design rules are:",
        "",
        "1. **A fixed spine.** The panel starts from every Michigan county (the 83 counties of the "
        f"NASS county crosswalk) × every crop year: {83 * len(cfg.fsa.crop_years)} rows. Every "
        "source is aggregated to exactly one row per county × crop year *before* the join and "
        "joined to the spine with a **left join** that is validated one-to-one. No row can be "
        "added or lost, and duplicate keys stop the run.",
        "2. **Each source is aligned to the crop year in its own way:**",
        "",
        "| Source | Native grain | How it becomes county × crop year | Missing value means |",
        "|---|---|---|---|",
        "| H-2A main file | case (one employer job order) | worksite county (text → ZIP → city); crop year = year the job starts; summed | no case = structural 0 |",
        "| Addendum B Housing / Employment, Addendum A | site or crop row of a case | linked to the case by fiscal year + case number, then to the case's county and crop year | NaN where FY *y* has no addendum (before FY2020; FY2026) |",
        "| FSA acreage | county × crop × use, one snapshot per year | crop group sums; FSA crop year = crop year | county absent from FSA = NaN + `fsa_missing_county` |",
        "| NASS Census | county, Census year | Census 2017 → crop years 2016–2021; Census 2022 → 2022+ | suppressed (D)/(Z) = NaN + flag |",
        "",
        "3. **Counts are conserved and checked:** the panel's certified workers equal the case "
        "table's, row count equals the spine, keys are unique and match `^26\\d{3}$`. These are "
        "asserts in `panel/spine.py` and pytest tests, so a broken join cannot produce a report.",
        "",
        "4. **Map geometry** comes from the Census cartographic county file (2023). It is an "
        "external file, so it is checked against the data before any map is drawn: its Michigan "
        f"features are {int(c['bnd'].set_index('check').loc['michigan features', 'value'])} "
        "county FIPS codes, exactly the spine (no county missing, none extra). Only the geometry "
        "is used.",
        "",
        "Join diagnostics (every source matches every spine row on the key):",
        "",
        table(j, floatfmt=",.0f"),
        "",
        "Row-count waterfall of the join:",
        "",
        table(pw.rename(columns={"rows_in": "rows in", "rows_out": "rows out"}), floatfmt=",.0f"),
        "",
        f"Worker conservation: panel {n(w_panel)} certified workers = case table {n(w_cases)} "
        f"({'equal' if w_panel == w_cases else 'NOT EQUAL'}).",
        "",
        "Where values are missing after the join, by source (structural zeros are not missing):",
        "",
        table(
            miss.rename(
                columns={
                    "source": "source",
                    "columns": "columns",
                    "mean_missing_share": "mean share missing",
                }
            ),
            floatfmt=".3f",
        ),
        "",
        "Counties without FSA rows (kept on the spine, NaN acres, flagged; the models skip them):",
        "",
        table(
            miss_c.rename(
                columns={"county_key": "county", "min": "from", "max": "to", "size": "crop years"}
            ),
            floatfmt=".0f",
        ),
        "",
        "### 3.6 Training set-up",
        "",
        "The panel is the only modelling input. For each origin, the training rows are the "
        "county-years up to the origin with FSA acres; the model then predicts the next crop year. "
        "Lagged workers are computed per county from the panel target, so a lag that falls before "
        "the panel is NaN rather than 0.",
        "",
        table(ev, floatfmt=",.0f"),
        "",
        f"Crop year {max(cfg.fsa.crop_years)} is truncated (FY{max(cfg.fsa.crop_years) + 1} not "
        "loaded) and its acres are early-season, so it is forecast but never used as a test year.",
    ]
    return "\n".join(out)


# ── section 4: results and interpretation ─────────────────────────────────────


def s4_results(c: Ctx) -> str:
    cfg = c.config
    m = cfg.models
    f = facts(c)
    nm = names(c)

    # 4.1 forecast
    bt = c["backtest"][c["backtest"]["rows"] == "common"]
    hb = c["hurdle"]
    allm = pd.concat([bt[["crop_year", "split", "model", "mae"]],
                      hb.loc[hb["model"] != "persistence", ["crop_year", "split", "model", "mae"]]])  # fmt: skip
    mae = allm.pivot_table(
        index=["crop_year", "split"], columns="model", values="mae"
    ).reset_index()
    order = ["crop_year", "split", "persistence", "mean3", "nnls", "hurdle_glm", "hurdle_gbm",
             "tweedie_glm", "delta_gbm"]  # fmt: skip
    mae = mae[[x for x in order if x in mae.columns]].rename(columns={"crop_year": "target year"})
    cols = ["model", "mae", "rmse", "mae_active_counties", "total_error_pct", "spearman"]
    test_t = pd.concat([
        bt[bt["crop_year"] == m.test_year][cols],
        hb[(hb["crop_year"] == m.test_year) & (hb["model"] != "persistence")][cols]])  # fmt: skip
    wins = (
        hb.pivot_table(index="crop_year", columns="model", values="mae")
        .pipe(lambda d: d.drop(columns="persistence").lt(d["persistence"], axis=0))
        .sum(axis=1)
    )
    boom_years = [int(y) for y, k in wins.items() if k > 0]

    clf = c["clf"]
    clf_t = clf[clf["crop_year"].isin([m.val_year, m.test_year])][
        ["crop_year", "classifier", "roc_auc", "pr_auc", "f1"]]  # fmt: skip

    imp = c["imp"].head(8)[["feature", "mae_increase_mean", "mae_increase_sd"]]

    # 4.2 H1
    beta = c["beta"]
    last_o = int(beta["origin"].max())
    b = beta[(beta["origin"] == last_o) & (beta["fit"] == "all years <= origin")][
        ["feature", "beta_per_1000_acres"]].sort_values("beta_per_1000_acres", ascending=False)  # fmt: skip
    b["feature"] = b["feature"].str.replace("fsa_", "").str.replace("_acres", "")

    # 4.3 H2
    gp = c["gap"]
    gcols = ["rank", "county_key", "workers_total", "predicted_total", "mean_residual",
             "gap_ratio", "years_positive", "years", "persistent_gap"]  # fmt: skip
    g1 = gp[gp["model"] == "nnls_loyo"].head(12)[gcols]
    w = gp.pivot(index="county_key", columns="model", values="mean_residual")
    rho = float(w.corr(method="spearman").iloc[0, 1])
    pers = gp[gp["persistent_gap"]].groupby("model")["county_key"].apply(set)
    only_n = sorted(pers.get("nnls_loyo", set()) - pers.get("gbm_loco", set()))
    only_g = sorted(pers.get("gbm_loco", set()) - pers.get("nnls_loyo", set()))

    # 4.4 forecast 2026 + H3
    fc = f["fc"].merge(nm, on="county_fips")
    models = ["hurdle_glm", "hurdle_gbm", "tweedie_glm", "delta_gbm"]
    fcc = fc.dropna(subset=models)
    cases = c["cases"]
    tt = (
        cases.groupby(["crop_year", "fiscal_year"])["workers_certified"].sum().unstack(fill_value=0)
    )
    late = pd.Series({y: tt.loc[y, y + 1] / tt.loc[y].sum()
                      for y in tt.index if y + 1 in tt.columns})  # fmt: skip
    obs = float(fcc["actual"].sum())
    hi = obs / (1 - late.max())
    h3 = pd.DataFrame([{"forecast": mm, "state total (FSA counties)": fcc[mm].sum(),
                        "observed / forecast": obs / fcc[mm].sum(),
                        "upper bound / forecast": hi / fcc[mm].sum()}
                       for mm in ["persistence", *models]])  # fmt: skip
    top_fc = fc.nlargest(10, "persistence")[
        ["county_key", "persistence", "hurdle_gbm", "delta_gbm", "actual"]
    ]
    fy = max(cfg.fsa.crop_years)

    # 4.5 exposure
    e = c["exposure"].merge(nm, on="county_fips")
    fl = c["floors"][["scenario", "skill_level", "floor_usd", "from"]]
    tot = e[["bill_offered", "bill_A", "bill_B", "bill_C"]].sum()
    hrs = e[["hours_skill_i", "hours_skill_ii"]].sum()
    rank = e.sort_values("change_C_vs_A")[
        ["county_key", "workers_certified", "bill_A", "bill_C", "change_C_vs_A",
         "change_C_vs_A_pct", "change_C_vs_A_share_of_labor_expense"]].head(12).copy()  # fmt: skip
    rank["skill I share"] = (
        e.set_index("county_key").loc[rank["county_key"], "hours_skill_i"].to_numpy()
        / e.set_index("county_key")
        .loc[rank["county_key"], ["hours_skill_i", "hours_skill_ii"]]
        .sum(axis=1)
        .to_numpy()
    )
    for col in ["bill_A", "bill_C", "change_C_vs_A"]:
        rank[col] = rank[col] / 1e6
    ach = c["aewr_chk"][
        [
            "effective_date",
            "end_date",
            "aewr_file",
            "cases",
            "modal_wage_offer",
            "cases_at_aewr_share",
            "match",
        ]
    ]
    och = c["oews_chk"][["effective_date", "skill_level", "oews_file", "aca_adjusted", "cases_filed",
                         "modal_wage_offer", "cases_at_rate_share", "cases_at_aca_adjusted_share", "tested", "match"]]  # fmt: skip
    corr_si = float(np.corrcoef(
        e["hours_skill_i"] / (e["hours_skill_i"] + e["hours_skill_ii"]), e["change_C_vs_A_pct"])[0, 1])  # fmt: skip

    t_p, t_b = f["test"]["persistence"], f["test"][f["best_test"]]
    v_p, v_b = f["val"]["persistence"], f["val"][f["best_val"]]
    mean3_val = bt[(bt["crop_year"] == m.val_year) & (bt["model"] == "mean3")]["mae"].iloc[0]
    mean3_test = bt[(bt["crop_year"] == m.test_year) & (bt["model"] == "mean3")]["mae"].iloc[0]
    ct = clf_t[clf_t["crop_year"] == m.test_year].set_index("classifier")
    # persistence of county levels: Spearman of persistence on every scored target year
    sp = bt[bt["model"] == "persistence"].set_index("crop_year")["spearman"]
    # state growth into the years where a model beat persistence
    tot_cy = c["cy"].set_index("crop_year")["workers_certified"]
    growth = {y: tot_cy[y] / tot_cy[y - 1] - 1 for y in tot_cy.index if y - 1 in tot_cy.index}
    med_growth = float(np.median([growth[y] for y in sp.index if y in growth]))
    m3v = "beats" if mean3_val < v_p else "does not beat"
    m3t = "beats" if mean3_test < t_p else "does not beat"
    f1_tie = ct.loc["hurdle_glm", "f1"] <= ct.loc["lag1_any", "f1"] + 1e-9
    top_imp = [x for x in c["imp"]["feature"] if x != "lag1"][:4]
    neg_imp = c["imp"].loc[c["imp"]["mae_increase_mean"] <= 0, "feature"].tolist()
    nnls_worst = bool(test_t.set_index("model")["mae"].idxmax() in ("nnls", "nnls_recent"))
    bz = b.set_index("feature")["beta_per_1000_acres"]
    fvk = [k for k in bz.index if "fruit" in k or "veg" in k]
    zero_g = [k for k in bz.index if bz[k] == 0]
    top2 = bz.sort_values(ascending=False).index[:2].tolist()

    out = [
        "## 4. Results and interpretation",
        "",
        "### 4.1 How much H-2A labor next season? (forecast)",
        "",
        "MAE in workers per county, every model on the same counties:",
        "",
        table(mae),
        "",
        f"Test year {m.test_year} in detail:",
        "",
        table(test_t, floatfmt=",.2f"),
        "",
        "**Interpretation.**",
        "",
        f"- **Persistence wins.** On the validation year {m.val_year} the best fitted model "
        f"({f['best_val']}) has MAE {v_b:.1f} against {v_p:.1f} for persistence; on the test year "
        f"{m.test_year} the best ({f['best_test']}) has {t_b:.1f} against {t_p:.1f}. The other "
        f"naive baseline, mean3, {m3v} persistence on validation ({mean3_val:.1f}) and {m3t} it "
        f"on test ({mean3_test:.1f}), so it is not a stable alternative. The recommended county "
        "forecast is therefore last season's count; this is reported, not hidden (the project's "
        "definition of done).",
        f"- **Why:** county levels are very persistent: last year's count ranks counties at "
        f"Spearman {sp.min():.2f}–{sp.max():.2f} against the next year's in every scored year. The "
        "features describe crops and farm structure, which change slowly, while the year-to-year "
        "changes in a county come from its H-2A employers, which the features do not see.",
        f"- **Where models help:** at least one model beat persistence in "
        f"{', '.join(map(str, boom_years)) or 'no'} year(s): state growth into those years was "
        f"{', '.join(pct(growth[y]) for y in boom_years)} against a median of {pct(med_growth)} "
        "over all scored years. When the whole state grows fast, the lagged levels and acres carry "
        "some information about expansion that persistence cannot.",
        f"- **Does a county use H-2A at all?** The hurdle classifiers rank counties better than "
        f'"used H-2A last year" (test ROC-AUC {ct.loc["hurdle_glm", "roc_auc"]:.3f} GLM, '
        f"{ct.loc['hurdle_gbm', 'roc_auc']:.3f} GBM vs {ct.loc['lag1_any', 'roc_auc']:.3f}), "
        f"but at a 0.5 threshold the F1 ({ct.loc['hurdle_glm', 'f1']:.3f}) "
        f"{'only matches' if f1_tie else 'differs from'} the naive one "
        f"({ct.loc['lag1_any', 'f1']:.3f}): the better ranking is useful to flag counties that "
        "are likely to start or stop, not to classify them.",
        "",
        table(clf_t, floatfmt=".3f"),
        "",
        "**What drives the level (permutation importance, hurdle_gbm, test year):**",
        "",
        table(imp, floatfmt=",.2f"),
        "",
        f"Last year's workers dominate; after them come {', '.join(top_imp)}. "
        f"{len(neg_imp)} feature(s) have importance ≤ 0 (shuffling them does not hurt the test "
        f"year){': ' + ', '.join(neg_imp) if neg_imp else ''}.",
        "",
        "### 4.2 H1: do fruit and vegetable acres drive H-2A demand?",
        "",
        f"Revealed labor intensity β (NNLS, all crop years ≤ {last_o}), certified workers per "
        "1,000 planted acres:",
        "",
        table(b.rename(columns={"feature": "crop group", "beta_per_1000_acres": "β"})),
        "",
        f"**Interpretation.** {'Every' if (bz[fvk] > 0).all() else 'Not every'} fruit and "
        f"vegetable group has β > 0; β = 0 for {', '.join(zero_g) or 'no group'}; the most "
        f"labor-intensive groups are {' and '.join(top2)}. H1 is "
        f"{'supported' if (bz[fvk] > 0).all() else 'not supported'} as a statement about "
        f"*intensity*. Acres alone are {'the worst' if nnls_worst else 'a weak'} forecaster in "
        "4.1: counties with similar crops rely on H-2A very differently, which is what the "
        "reliance gap measures.",
        "",
        figure(
            "fig2_acres_vs_workers.png",
            "Figure 3. Fruit and vegetable acres against certified "
            "H-2A workers per county (means of the cluster window); red = persistent reliance gap "
            "in both gap models.",
        ),
        "",
        "### 4.3 H2: which counties use more H-2A labor than their crops explain?",
        "",
        "Reliance-gap ranking, nnls_loyo (mean workers per year above the crop-implied share):",
        "",
        table(g1.rename(columns={"county_key": "county"}), floatfmt=",.2f"),
        "",
        f"**Interpretation.** A residual gap exists and persists: "
        f"{len(pers.get('nnls_loyo', []))} counties (nnls_loyo) and "
        f"{len(pers.get('gbm_loco', []))} (gbm_loco) are above their crop-implied share in almost "
        f"every year. Both models flag **{', '.join(s.title() for s in f['gap_both'])}**. The two "
        f"rankings agree at Spearman {rho:.3f}. Counties flagged by one model only "
        f"(NNLS: {', '.join(s.title() for s in only_n) or '—'}; GBM: "
        f"{', '.join(s.title() for s in only_g) or '—'}) differ in what each model can explain: "
        "NNLS sees only FSA acres, while the GBM also sees Census crop sales and is never "
        "trained on the county it predicts. The counties both models flag are the robust "
        "result. H2 is supported; the headline ranking is nnls_loyo (PROVISIONAL, Q16).",
        "",
        figure(
            "fig4_map_gap.png",
            "Figure 4. Reliance gap by county (nnls_loyo mean residual); "
            "outlined = persistent gap; hatched = no FSA acres.",
        ),
        "",
        f"### 4.4 County forecast for crop year {fy} and H3",
        "",
        f"Forecasts from origin {m.hurdle.forecast_origin} (largest counties by persistence) next to "
        f"the observed, partial {fy} count:",
        "",
        table(top_fc.rename(columns={"county_key": "county"}), floatfmt=",.0f"),
        "",
        f"Crop year {fy} as observed in the FY{fy} file is a lower bound; historically at most "
        f"{pct(late.max())} of a crop year arrived in the next fiscal year's file, which gives the "
        "upper bound:",
        "",
        table(h3, floatfmt=",.3f"),
        "",
        f"**Interpretation (H3, descriptive).** Even the lower bound of crop year {fy} "
        f"({n(obs)} workers in the FSA counties) is above the persistence forecast "
        f"({n(fcc['persistence'].sum())}), i.e. "
        f"{pct(obs / fcc['persistence'].sum() - 1)} growth in the first season under the new, "
        "lower OEWS-based floor. This is consistent with H3, but it is descriptive: one year, no "
        "counterfactual, and growth was also strong before the rule changed.",
        "",
        f"### 4.5 Wage-bill exposure (base crop year {f['base_year']})",
        "",
        "Rates (read from the official documents) and the checks against the data:",
        "",
        table(ach, floatfmt=",.3f"),
        "",
        "Every FLS-based AEWR period equals the most frequent wage offer in the Michigan cases. "
        "The FY2026 cases are the first filed under the new rule:",
        "",
        table(och, floatfmt=",.3f"),
        "",
        "Cases filed under the October 2025 rule offer exactly the OEWS rate most often, and no "
        "case offers the rate minus the H-2A housing adjustment, so the scenarios use the base "
        "OEWS rates (Q14). The August 2026 rates have too few filed cases yet to be tested.",
        "",
        "Scenario floors:",
        "",
        table(fl, floatfmt=",.2f"),
        "",
        f"State totals: {n(hrs.sum() / 1e6, 2)} M worker-hours, "
        f"{pct(hrs['hours_skill_i'] / hrs.sum())} of them Skill I. Wage bill at the floor: "
        f"A ${tot['bill_A'] / 1e6:,.2f} M, B ${tot['bill_B'] / 1e6:,.2f} M "
        f"({pct(tot['bill_B'] / tot['bill_A'] - 1)}), C ${tot['bill_C'] / 1e6:,.2f} M "
        f"({pct(tot['bill_C'] / tot['bill_A'] - 1)}); actual offers ${tot['bill_offered'] / 1e6:,.2f} M.",
        "",
        "Exposure ranking (largest change under C vs A; $ M):",
        "",
        table(rank.rename(columns={"county_key": "county"}), floatfmt=",.3f"),
        "",
        "**Interpretation.** The new rule *lowers* the wage floor for Michigan H-2A employers, "
        "because the OEWS rates are below the old FLS-based AEWR. The saving is largest where "
        "jobs are entry-level. Because A is a single rate for both skill levels, a county's "
        "percent change is fixed by its Skill I share of hours (correlation "
        f"{corr_si:.2f} across counties): the ranking in dollars is driven by size, the ranking "
        "in percent by the skill mix. Michigan's minimum wage (C) raises the Skill I floor and "
        "claws back part of that saving. In practice many employers offer more than the floor (the offered bill "
        "is above A), so the realised change depends on whether offers follow the floor down.",
        "",
        figure(
            "fig5_map_exposure.png",
            "Figure 5. Fall in the H-2A wage bill at the floor, "
            "scenario C vs A, base crop year hours; gray = no H-2A hours.",
        ),
        "",
        *archetype_lines(c),
        "",
        "### 4.7 Limitations",
        "",
        "- One state, about 80 counties per year: models must stay small; results are county "
        "aggregates and say nothing about individual employers.",
        "- Certified workers are positions approved by DOL, not workers who arrived; the target is "
        "demand as declared by employers.",
        f"- Crop year {fy} is truncated and its FSA acres are early-season (3.3); FY{fy} has no "
        "addenda.",
        "- The reliance-gap sign test treats years as independent; NASS Census values are "
        "constant within each Census period.",
        "- The wage-bill scenarios assume every certified hour at the floor; they isolate the rule, "
        "not the realised payroll.",
        "- The archetypes describe a continuum (silhouette in 4.6); a county near the boundary of "
        "two archetypes should be read with both.",
        "",
        "### 4.8 Reproducing this report",
        "",
        "```bash",
        "uv sync --all-groups",
        "uv run python -m h2a_exposure.data.verify",
        "# pipeline: see README (harmonize -> geocode -> county_year -> features -> panel -> models -> scenarios)",
        "uv run python -m h2a_exposure.cluster.archetypes  # archetypes",
        "uv run python -m h2a_exposure.viz.figures         # figures and maps",
        "uv run python notebooks/build_notebooks.py <NN>   # notebooks 01-12 with outputs",
        "uv run python -m h2a_exposure.report.build        # this report",
        "```",
    ]
    return "\n".join(out)


def archetype_lines(c: Ctx) -> list[str]:
    sel, prof, cent, feat = c["k_sel"], c["arch_prof"], c["arch_cent"], c["arch_feat"]
    ch = sel[sel["chosen"].astype(bool)].iloc[0]
    k = int(ch["k"])
    # agreement: each k-means archetype mapped to its most common Ward cluster
    ct = pd.crosstab(feat["archetype"], feat["ward_cluster"])
    agree = int(ct.max(axis=1).sum())
    p = prof.copy()
    top_share = p.loc[p["share_of_state_h2a"].idxmax()]
    top_int = p.loc[p["workers_per_1000_fruit_veg_acres"].idxmax()]
    top_gap = p.loc[p["persistent_gap_counties"].idxmax()]
    ex = p.dropna(subset=["bill_change_C_vs_A_pct"])
    lo, hi = (
        ex.loc[ex["bill_change_C_vs_A_pct"].idxmin()],
        ex.loc[ex["bill_change_C_vs_A_pct"].idxmax()],
    )
    worst = feat.nsmallest(3, "silhouette")
    rho_skill = float(
        ex["skill_i_share_of_hours"].corr(ex["bill_change_C_vs_A_pct"], method="spearman")
    )
    show = p[["archetype", "name", "counties", "largest_counties", "share_of_state_h2a",
              "counties_using_h2a", "fruit_veg_share_of_acres", "workers_per_1000_fruit_veg_acres",
              "persistent_gap_counties", "bill_change_C_vs_A_musd", "bill_change_C_vs_A_pct",
              "skill_i_share_of_hours"]].rename(columns={
        "share_of_state_h2a": "share of MI H-2A", "counties_using_h2a": "counties using H-2A",
        "fruit_veg_share_of_acres": "fruit & veg share of acres",
        "workers_per_1000_fruit_veg_acres": "workers per 1,000 F&V acres",
        "persistent_gap_counties": "persistent-gap counties",
        "bill_change_C_vs_A_musd": "C vs A ($ M)", "bill_change_C_vs_A_pct": "C vs A (%)",
        "skill_i_share_of_hours": "Skill I share of hours"})  # fmt: skip
    cen = cent.drop(columns=["name"]).rename(
        columns=lambda x: x.replace("share_", "share ").replace("_", " ")
    )
    return [
        "### 4.6 County archetypes",
        "",
        "Choosing k (mean silhouette; ARI = agreement between k-means and Ward):",
        "",
        table(sel, floatfmt=".3f"),
        "",
        f"k = {k} is chosen (silhouette {ch['silhouette_kmeans']:.3f}, ARI with Ward "
        f"{ch['ari_kmeans_vs_ward']:.3f}; {agree} of {len(feat)} counties fall in the same group "
        "under both methods). A silhouette of this size means the archetypes are real but "
        "overlapping: counties sit on a continuum and the archetypes summarise it.",
        "",
        figure("fig7_k_selection.png", "Figure 6. Mean silhouette by number of archetypes."),
        "",
        "Archetype centroids (z-scores; the names are generated from these):",
        "",
        table(cen, floatfmt=".2f"),
        "",
        "Archetype profile (H-2A and acres: means over the cluster window; exposure: base crop year):",
        "",
        table(show, floatfmt=",.3f"),
        "",
        figure(
            "fig6_map_archetypes.png",
            "Figure 7. County archetypes (one panel each); hatched = no FSA acres, not clustered.",
        ),
        "",
        "**Interpretation.**",
        "",
        f"- **Where the workers are:** archetype {int(top_share['archetype'])} "
        f"(*{top_share['name']}*, {int(top_share['counties'])} counties) holds "
        f"{pct(top_share['share_of_state_h2a'])} of Michigan's H-2A workers; its largest users "
        f"are {top_share['largest_counties']}.",
        f"- **Intensity:** archetype {int(top_int['archetype'])} (*{top_int['name']}*) uses the "
        f"most H-2A workers per 1,000 fruit and vegetable acres "
        f"({top_int['workers_per_1000_fruit_veg_acres']:,.0f}), so its H-2A use is the least "
        "tied to fruit and vegetable acreage.",
        f"- **Reliance gap:** archetype {int(top_gap['archetype'])} contains "
        f"{int(top_gap['persistent_gap_counties'])} of the "
        f"{int(p['persistent_gap_counties'].sum())} persistent-gap counties (nnls_loyo).",
        f"- **Exposure:** the wage-bill change under C vs A ranges from "
        f"{lo['bill_change_C_vs_A_pct']:.1f}% (archetype {int(lo['archetype'])}, Skill I share "
        f"{pct(lo['skill_i_share_of_hours'])}) to {hi['bill_change_C_vs_A_pct']:.1f}% (archetype "
        f"{int(hi['archetype'])}, Skill I share {pct(hi['skill_i_share_of_hours'])}); across "
        f"archetypes the Skill I share and the percent change have Spearman {rho_skill:.2f}"
        + (": more entry-level hours, larger fall." if rho_skill < -0.5 else "."),
        f"- **Boundary counties:** {', '.join(worst['county_key'].str.title())} have the lowest "
        "silhouettes and sit between archetypes.",
    ]


SECTIONS: dict[str, Callable[[Ctx], str]] = {
    "1": s1_intro,
    "2": s2_methods,
    "3": s3_data,
    "4": s4_results,
}


def run(config: Config, sections: list[str] | None = None) -> Path:
    c = load(config)
    keys = sections or list(SECTIONS)
    body = "\n\n".join(SECTIONS[k](c) for k in keys)
    out = config.paths.reports / "final" / "report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body + "\n", encoding="utf-8")
    log.info("report sections %s -> %s", ",".join(keys), out)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Build the project report from pipeline outputs")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--sections", default="", help="comma-separated, e.g. 1,2 (default all)")
    args = parser.parse_args(argv)
    setup_logging()
    secs = [s.strip() for s in args.sections.split(",") if s.strip()] or None
    run(load_config(args.config or default_config_path()), secs)


if __name__ == "__main__":
    main()
