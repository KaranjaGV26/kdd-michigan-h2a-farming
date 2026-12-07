"""S6-2 (E6-1): report figures, drawn only from pipeline outputs, on a white background.

Palette (dataviz reference instance): one blue sequential ramp for magnitudes, blue <-> gray <->
red for signed values, the categorical blue for single series; text in gray inks; thin marks,
recessive grid. Archetypes are shown as small multiples (one panel per archetype) instead of a
5-colour choropleth, which colour-vision-deficient readers could not separate.

Figures (reports/figures/):
  fig1_trend.png               certified workers and counties using H-2A by crop year
  fig2_acres_vs_workers.png    fruit & veg acres vs H-2A workers (county, cluster window)
  fig3_map_workers.png         certified workers, base crop year
  fig4_map_gap.png             reliance gap (mean residual), persistent-gap counties outlined
  fig5_map_exposure.png        wage-bill change C vs A ($), base crop year
  fig6_map_archetypes.png      archetypes, small multiples
  fig7_k_selection.png         silhouette by k (k-means, Ward)
  fig8_intensity.png           NNLS workers per 1,000 planted acres by crop group (H1)
  fig9_model_mae.png           MAE per model, validation and test year, vs persistence
  fig10_wage_bills.png         state wage bill at the floor under A, B, C and as offered
  fig11_map_workers_latest.png certified workers, latest crop year in the data (may be partial)
  fig12_forecast_latest.png    forecast (last year's count) vs certified so far, latest crop year

Labels are in plain words (GROUP_LABEL, MODEL_LABEL) so the figures read on slides too.

Run: uv run python -m h2a_exposure.viz.figures
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm, SymLogNorm

from ..config import Config, default_config_path, load_config
from ..geo import boundaries
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)

INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, BLUE_DARK, RED = "#257de0", "#0e3d7e", "#c53435"
NEUTRAL = "#efefef"
NODATA = "#ffffff"
SEQ = LinearSegmentedColormap.from_list(
    "seq_blue", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
)
DIV = LinearSegmentedColormap.from_list(
    "div_blue_red", ["#1757ac", "#84b9f3", NEUTRAL, "#f19a9b", RED]
)
GROUP_LABEL = {
    "fresh_fruit": "Fresh fruit",
    "processed_fruit": "Fruit for processing",
    "fresh_veg": "Fresh vegetables",
    "processed_veg": "Vegetables for processing",
    "nursery_hort": "Nursery and greenhouse",
    "field_crop": "Field crops",
    "forage_pasture": "Hay and pasture",
}
MODEL_LABEL = {
    "persistence": "Same as last year",
    "mean3": "Average of last 3 years",
    "nnls": "Acres only",
    "nnls_recent": "Acres only (recent years)",
    "hurdle_glm": "Two-step regression",
    "hurdle_gbm": "Two-step decision trees",
    "tweedie_glm": "One-step regression",
    "delta_gbm": "Change-from-last-year trees",
}


def style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK2,
            "axes.edgecolor": AXIS,
            "axes.titlecolor": INK,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "xtick.color": INK2,
            "ytick.color": INK2,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "axes.axisbelow": True,
        }
    )


def save(fig: plt.Figure, out: Path, source: str) -> Path:
    fig.text(0.01, 0.005, f"Source: {source}", fontsize=7.5, color=INK2, ha="left", va="bottom")
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    log.info("wrote %s", out.name)
    return out


def map_axes(ax: plt.Axes) -> None:
    ax.set_axis_off()
    ax.set_aspect("equal")


def fig_trend(cy: pd.DataFrame, out: Path) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    done = cy[cy["truncated"] == 0]
    part = cy[cy["truncated"] == 1]
    for ax, col, title in [
        (axes[0], "workers_certified", "Certified H-2A workers, Michigan"),
        (axes[1], "active_counties", "Counties with H-2A workers"),
    ]:
        ax.plot(done["crop_year"], done[col], color=BLUE, lw=2, marker="o", ms=5)
        if len(part):
            ax.plot([done["crop_year"].iloc[-1], part["crop_year"].iloc[0]],
                    [done[col].iloc[-1], part[col].iloc[0]], color=BLUE, lw=2, ls=(0, (2, 2)))  # fmt: skip
            ax.plot(
                part["crop_year"], part[col], marker="o", ms=6, mfc="white", mec=BLUE, mew=2, ls=""
            )
            ax.annotate("partial\n(next FY file\nnot yet out)", (part["crop_year"].iloc[0], part[col].iloc[0]),
                        xytext=(0, -34), textcoords="offset points", ha="center", fontsize=8, color=INK2)  # fmt: skip
        last = done.iloc[-1]
        ax.annotate(f"{last[col]:,.0f}", (last["crop_year"], last[col]), xytext=(-6, 8),
                    textcoords="offset points", ha="right", fontsize=9, color=INK)  # fmt: skip
        ax.set_title(title)
        ax.set_xlabel("crop year (year the job starts)")
        ax.set_ylim(0, cy[col].max() * 1.15)
        ax.set_xticks(cy["crop_year"])
        ax.tick_params(axis="x", labelrotation=45)
        ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    fig.tight_layout()
    return save(
        fig, out, "DOL OFLC H-2A disclosures FY2016-FY2026, Michigan certified cases (notebook 04)"
    )


def fig_scatter(f: pd.DataFrame, both_gap: list[str], years: list[int], out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    x = f["fsa_fruit_veg_acres"]
    y = f["workers_certified"]
    hl = f["county_key"].isin(both_gap)
    ax.scatter(x[~hl], y[~hl], s=36, color=BLUE, alpha=0.75, edgecolor="white", lw=1, zorder=3,
               label="county")  # fmt: skip
    ax.scatter(x[hl], y[hl], s=56, color=RED, edgecolor="white", lw=1, zorder=4,
               label="persistent reliance gap (both models)")  # fmt: skip
    for _, r in f[hl].iterrows():
        ax.annotate(r["county_key"].title(), (r["fsa_fruit_veg_acres"], r["workers_certified"]),
                    xytext=(5, 4), textcoords="offset points", fontsize=8, color=INK)  # fmt: skip
    for _, r in f.nlargest(4, "workers_certified").iterrows():
        if r["county_key"] in both_gap:
            continue
        # gray context labels sit left of the point so they never cover the highlighted names
        ax.annotate(r["county_key"].title(), (r["fsa_fruit_veg_acres"], r["workers_certified"]),
                    xytext=(-6, 0), textcoords="offset points", fontsize=8, color=INK2,
                    ha="right", va="center")  # fmt: skip
    ax.set_xscale("symlog", linthresh=100)
    ax.set_yscale("symlog", linthresh=10)
    ax.set_xlabel(f"FSA fruit & vegetable planted acres (mean {years[0]}–{years[-1]}; symlog)")
    ax.set_ylabel(f"certified H-2A workers (mean {years[0]}–{years[-1]}; symlog)")
    ax.set_title("More fruit and vegetable acres, more H-2A workers, with exceptions")
    ax.legend(loc="upper left", fontsize=8.5)
    fig.tight_layout()
    return save(fig, out, "FSA crop acreage; DOL H-2A; reliance gap from notebook 11")


def choropleth(ax: plt.Axes, g, col: str, cmap, norm, nodata_label: str | None = None) -> None:
    has = g[col].notna()
    g[has].plot(column=col, cmap=cmap, norm=norm, ax=ax, edgecolor="white", linewidth=0.5)
    if (~has).any():
        g[~has].plot(ax=ax, color=NODATA, edgecolor=AXIS, linewidth=0.5, hatch="////")
        if nodata_label:
            ax.text(
                0.02,
                0.02,
                f"hatched: {nodata_label}",
                transform=ax.transAxes,
                fontsize=8,
                color=INK2,
            )
    map_axes(ax)


def colorbar(fig: plt.Figure, ax: plt.Axes, cmap, norm, label: str, fmt: str = "{x:,.0f}"):
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.01)
    cb.set_label(label, color=INK2)
    cb.outline.set_visible(False)
    cb.ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter(fmt))
    cb.ax.tick_params(color=AXIS, labelcolor=INK2)
    return cb


def label_top(ax: plt.Axes, g, col: str, n: int, absval: bool = False) -> None:
    key = g[col].abs() if absval else g[col]
    placed: list = []
    for _, r in g.loc[key.nlargest(n).index].iterrows():
        c = r.geometry.centroid  # mid-county when the centroid falls inside the county
        p = c if r.geometry.contains(c) else r.geometry.representative_point()
        ann = ax.annotate(r["county_key"].title(), (p.x, p.y), xytext=(0, 0), textcoords="offset points",
                          fontsize=7, color=INK, ha="center", va="center",
                          bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.8})  # fmt: skip
        # nudge a label down (then up) until it no longer overlaps one already placed
        renderer = ax.figure.canvas.get_renderer()  # type: ignore[attr-defined]  # Agg canvas
        for dy in (0, -10, 10, -20, 20):
            ann.xyann = (0, dy)
            box = ann.get_window_extent(renderer)
            if not any(box.overlaps(b) for b in placed):
                break
        placed.append(ann.get_window_extent(renderer))


def map_fig(g, map_h: float = 5.6):
    """A figure sized to the map's own shape (plus room for the title and colour bar)."""
    x0, y0, x1, y1 = g.total_bounds
    shape = (x1 - x0) / (y1 - y0)
    if g.crs is not None and g.crs.is_geographic:  # geopandas draws degrees at 1/cos(latitude)
        shape *= float(np.cos(np.radians((y0 + y1) / 2)))
    # the axes take 84% of the height (title above) and 80% of the width (colour bar to the right)
    fig, ax = plt.subplots(figsize=(map_h * shape / 0.80, map_h / 0.84))
    fig.subplots_adjust(left=0.0, right=0.80, bottom=0.04, top=0.88)
    return fig, ax


def fig_map_workers(g, year: int, out: Path, note: str = "") -> Path:
    fig, ax = map_fig(g)
    d = g.copy()
    d["w"] = d["workers_certified"].where(d["workers_certified"] > 0)
    norm = LogNorm(vmin=max(1, d["w"].min()), vmax=d["w"].max())
    has = d["w"].notna()
    d[~has].plot(ax=ax, color=NEUTRAL, edgecolor="white", linewidth=0.5)
    d[has].plot(column="w", cmap=SEQ, norm=norm, ax=ax, edgecolor="white", linewidth=0.5)
    map_axes(ax)
    label_top(ax, d[has], "w", 6)
    colorbar(fig, ax, SEQ, norm, "certified workers (log scale)")
    sub = f"{note}\n" if note else ""
    ax.set_title(f"Certified H-2A workers by county, crop year {year}\n{sub}"
                 f"{int(has.sum())} of {len(d)} counties; gray = none")  # fmt: skip
    return save(fig, out, "DOL OFLC H-2A disclosures; Census cartographic boundaries 2023")


def fig_map_gap(g, min_pos: int, n_years: int, out: Path) -> Path:
    fig, ax = map_fig(g)
    lim = float(g["mean_residual"].abs().max())
    norm = SymLogNorm(linthresh=10, vmin=-lim, vmax=lim, base=10)
    choropleth(ax, g, "mean_residual", DIV, norm, "no crop acres on record (not computed)")
    pg = g[g["persistent_gap"].fillna(False).astype(bool)]
    pg.boundary.plot(ax=ax, color=INK, linewidth=1.4)
    label_top(ax, pg, "mean_residual", len(pg))
    colorbar(fig, ax, DIV, norm, "workers per year above (+) / below (−) what crops predict")
    ax.set_title("Reliance gap: H-2A workers beyond what the crops predict\n"
                 f"outlined = above the prediction in at least {min_pos} of {n_years} years")  # fmt: skip
    return save(
        fig, out, "notebook 11 (crop-only model, each year left out in turn); FSA acres; DOL H-2A"
    )


def fig_map_exposure(g, year: int, min_wage: float, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(6.2, 7))
    d = g.copy()
    d["saving"] = -d["change_C_vs_A"] / 1e6
    has = d["saving"].notna() & (d["saving"] > 0)
    d[~has].plot(ax=ax, color=NEUTRAL, edgecolor="white", linewidth=0.5)
    norm = LogNorm(vmin=d.loc[has, "saving"].min(), vmax=d.loc[has, "saving"].max())
    d[has].plot(column="saving", cmap=SEQ, norm=norm, ax=ax, edgecolor="white", linewidth=0.5)
    map_axes(ax)
    label_top(ax, d[has], "saving", 6)
    colorbar(fig, ax, SEQ, norm, "fall in wage bill at the floor, $ M (log scale)", "{x:,.2g}")
    ax.set_title(f"Wage-bill change, scenario C vs A, crop year {year} hours\n"
                 f"OEWS Skill I/II with MI ${min_wage:.2f} minimum vs old AEWR; gray = no H-2A hours")  # fmt: skip
    return save(fig, out, "notebook 09; rates from Federal Register / DOL / MCL 408.934")


def fig_map_archetypes(g, prof: pd.DataFrame, out: Path) -> Path:
    k = len(prof)
    ncol = min(k, 3)
    nrow = int(np.ceil(k / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(3.6 * ncol, 4.3 * nrow))
    axes = np.atleast_1d(axes).ravel()
    for ax, (_, p) in zip(axes, prof.iterrows(), strict=False):
        a = p["archetype"]
        inside = g["archetype"] == a
        g[~inside & g["archetype"].notna()].plot(
            ax=ax, color=NEUTRAL, edgecolor="white", linewidth=0.4
        )
        g[g["archetype"].isna()].plot(
            ax=ax, color=NODATA, edgecolor=AXIS, linewidth=0.4, hatch="////"
        )
        g[inside].plot(ax=ax, color=BLUE, edgecolor="white", linewidth=0.4)
        map_axes(ax)
        nm = str(p["name"]).replace(", ", ",\n")
        ax.set_title(f"{a}. {nm}\n{int(p['counties'])} counties · "
                     f"{100 * p['share_of_state_h2a']:.0f}% of H-2A workers", fontsize=9)  # fmt: skip
    for ax in axes[k:]:
        ax.set_axis_off()
    fig.suptitle("County archetypes (k-means on crop mix, H-2A use and reliance gap)", x=0.01,
                 ha="left", fontsize=11, fontweight="bold")  # fmt: skip
    fig.tight_layout()
    return save(fig, out, "notebook 12; hatched = no FSA acres (not clustered)")


def fig_k(sel: pd.DataFrame, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.plot(sel["k"], sel["silhouette_kmeans"], color=BLUE, lw=2, marker="o", ms=6, label="k-means")
    ax.plot(
        sel["k"],
        sel["silhouette_ward"],
        color=INK2,
        lw=2,
        marker="s",
        ms=6,
        ls=(0, (3, 2)),
        label="Ward",
    )
    ch = sel[sel["chosen"]].iloc[0]
    ax.annotate(f"chosen k = {int(ch['k'])}", (ch["k"], ch["silhouette_kmeans"]), xytext=(0, 10),
                textcoords="offset points", ha="center", fontsize=9)  # fmt: skip
    ax.axvspan(
        sel["k"].min() - 0.4, sel.loc[sel["eligible"], "k"].min() - 0.5, color=GRID, alpha=0.6, lw=0
    )
    ax.set_xlabel("number of archetypes k (shaded: not eligible)")
    ax.set_ylabel("mean silhouette")
    ax.set_title("Choosing k")
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    return save(fig, out, "notebook 12")


def fig_intensity(beta: pd.DataFrame, out: Path) -> Path:
    o = int(beta["origin"].max())
    b = beta[(beta["origin"] == o) & (beta["fit"] == "all years <= origin")].copy()
    b["group"] = b["feature"].str.replace("fsa_", "").str.replace("_acres", "").map(GROUP_LABEL)
    b = b.sort_values("beta_per_1000_acres")
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.barh(b["group"], b["beta_per_1000_acres"], color=BLUE, height=0.6)
    for y, v in zip(b["group"], b["beta_per_1000_acres"], strict=True):
        ax.annotate(f"{v:,.1f}", (v, y), xytext=(5, 0), textcoords="offset points", va="center",
                    fontsize=9, color=INK)  # fmt: skip
    ax.set_xlabel("certified H-2A workers per 1,000 planted acres")
    ax.set_title(f"H-2A workers per 1,000 acres, by crop group (crop years up to {o})")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return save(fig, out, "reports/models/nnls_beta.csv (notebook 08)")


def fig_mae(bt: pd.DataFrame, hb: pd.DataFrame, val: int, test: int, out: Path) -> Path:
    b = bt[(bt["rows"] == "common") & bt["crop_year"].isin([val, test])][
        ["crop_year", "model", "mae"]
    ]
    h = hb[hb["crop_year"].isin([val, test]) & (hb["model"] != "persistence")][
        ["crop_year", "model", "mae"]
    ]
    d = pd.concat([b, h]).pivot_table(index="model", columns="crop_year", values="mae")
    d = d.sort_values(test, ascending=False)
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    y = np.arange(len(d))
    ax.hlines(y, d.min(axis=1), d.max(axis=1), color=GRID, lw=3, zorder=1)
    ax.scatter(
        d[val],
        y,
        s=60,
        color="white",
        edgecolor=BLUE,
        lw=2,
        zorder=3,
        label=f"tuning year {val} (validation)",
    )
    ax.scatter(
        d[test], y, s=60, color=BLUE, edgecolor="white", lw=1, zorder=4, label=f"test year {test}"
    )
    ax.axvline(d.loc["persistence", test], color=INK2, lw=1, ls=(0, (3, 2)), zorder=2)
    ax.set_yticks(y, [MODEL_LABEL.get(k, k) for k in d.index])
    ax.set_xlabel("average miss, workers per county (lower is better)")
    beaten = d.drop(index="persistence")[test].lt(d.loc["persistence", test])
    ax.set_title("No model beats 'same as last year' on the test year" if not beaten.any()
                 else f"{beaten.sum()} model(s) beat 'same as last year' on the test year")  # fmt: skip
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return save(fig, out, "reports/models/backtest.csv, hurdle_backtest.csv (notebooks 08, 10)")


def fig_bills(exp: pd.DataFrame, out: Path) -> Path:
    t = exp[["bill_offered", "bill_A", "bill_B", "bill_C"]].sum() / 1e6
    labels = ["as offered", "A: old AEWR", "B: OEWS Skill I/II", "C: B + MI minimum wage"]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    colors = [INK2, BLUE_DARK, BLUE, BLUE]
    ax.bar(labels, t.to_numpy(), color=colors, width=0.6)
    for i, v in enumerate(t.to_numpy()):
        rel = "" if i < 2 else f"  ({100 * (v / t['bill_A'] - 1):+.1f}% vs A)"
        ax.annotate(f"${v:,.1f} M{rel}", (i, v), xytext=(0, 4), textcoords="offset points", ha="center",
                    fontsize=9, color=INK)  # fmt: skip
    ax.set_ylabel("$ M, base crop year hours")
    ax.set_ylim(0, t.max() * 1.15)
    ax.set_title(
        f"Michigan H-2A wage bill at the floor, crop year {int(exp['crop_year'].iloc[0])} hours"
    )
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    return save(fig, out, "reports/scenarios/exposure.csv (notebook 09)")


def fig_forecast_latest(fc: pd.DataFrame, year: int, asof: str, out: Path, top: int = 10) -> Path:
    """Dumbbell: forecast (last year's count) vs certified so far, the largest counties."""
    d = fc.nlargest(top, "persistence").iloc[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    y = np.arange(len(d))
    ax.hlines(y, d[["persistence", "actual"]].min(axis=1), d[["persistence", "actual"]].max(axis=1),
              color=GRID, lw=3, zorder=1)  # fmt: skip
    ax.scatter(d["persistence"], y, s=60, color="white", edgecolor=BLUE, lw=2, zorder=3,
               label="forecast: same as last year")  # fmt: skip
    ax.scatter(d["actual"], y, s=60, color=BLUE_DARK, edgecolor="white", lw=1, zorder=4,
               label=f"certified so far ({asof})")  # fmt: skip
    ax.set_yticks(y, d["county_key"].str.title())
    ax.set_xlabel("certified H-2A workers")
    ax.xaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    above = int((d["actual"] > d["persistence"]).sum())
    ax.set_title(
        f"Crop year {year}: {above} of the {len(d)} largest counties already above the forecast"
    )
    ax.legend(loc="lower right", fontsize=8.5)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return save(
        fig, out, "data/processed/predictions_hurdle.parquet (notebook 10); DOL H-2A FY2026"
    )


def run(config: Config) -> list[Path]:
    style()
    rep = config.paths.reports
    out = rep / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fips = {"county_fips": str}
    panel = pd.read_parquet(config.paths.processed / "panel.parquet")
    cy = pd.read_csv(rep / "harmonize" / "h2a_county_year_summary.csv")
    gap = pd.read_csv(rep / "models" / "reliance_gap.csv", dtype=fips)
    gap = gap[gap["model"] == config.cluster.gap_model]
    exp = pd.read_csv(rep / "scenarios" / "exposure.csv", dtype=fips)
    arch = pd.read_csv(rep / "cluster" / "archetypes.csv", dtype=fips)
    feat = pd.read_csv(rep / "cluster" / "archetype_features.csv", dtype=fips)
    prof = pd.read_csv(rep / "cluster" / "archetype_profile.csv")
    sel = pd.read_csv(rep / "cluster" / "k_selection.csv")
    both = sorted(
        set(
            pd.read_csv(rep / "models" / "reliance_gap.csv")
            .query("persistent_gap")
            .groupby("county_key")
            .size()
            .loc[lambda s: s == 2]
            .index
        )
    )
    base = int(exp["crop_year"].iloc[0])
    gap_all = pd.read_csv(rep / "models" / "reliance_gap.csv")
    n_years = int(gap_all.loc[gap_all["model"] == config.cluster.gap_model, "years"].max())
    rates = pd.read_csv(rep / "scenarios" / "rate_sources.csv")
    min_wage = float(
        rates.loc[rates["rate_type"] == "MI_MIN_WAGE"]
        .sort_values("effective_date")["wage_usd"]
        .iloc[-1]
    )
    years = list(
        range(
            config.models.test_year - config.cluster.window_years + 1, config.models.test_year + 1
        )
    )

    geo = boundaries.load(config, set(panel["county_fips"]))
    names = panel[["county_fips", "county_key"]].drop_duplicates()
    g = geo.merge(names, on="county_fips", validate="one_to_one")
    g = g.merge(panel.loc[panel["crop_year"] == base, ["county_fips", "workers_certified"]],
                on="county_fips", how="left", validate="one_to_one")  # fmt: skip
    g = g.merge(gap[["county_fips", "mean_residual", "persistent_gap"]], on="county_fips", how="left",
                validate="one_to_one")  # fmt: skip
    g = g.merge(
        exp[["county_fips", "change_C_vs_A"]], on="county_fips", how="left", validate="one_to_one"
    )
    g = g.merge(
        arch[["county_fips", "archetype"]], on="county_fips", how="left", validate="one_to_one"
    )
    assert len(g) == 83
    # latest crop year in the data (partial when its next fiscal year is not loaded)
    latest = int(cy["crop_year"].max())
    partial = bool(cy.loc[cy["crop_year"] == latest, "truncated"].iloc[0])
    cases = pd.read_parquet(config.paths.interim / "h2a" / "h2a_mi_cases_geo.parquet",
                            columns=["fiscal_year", "received_date"])  # fmt: skip
    asof = pd.Timestamp(cases.loc[cases["fiscal_year"] == latest, "received_date"].max())
    asof_s = f"to {asof.day} {asof:%b %Y}"
    gl = geo.merge(names, on="county_fips", validate="one_to_one").merge(
        panel.loc[panel["crop_year"] == latest, ["county_fips", "workers_certified"]],
        on="county_fips", how="left", validate="one_to_one")  # fmt: skip
    pred = pd.read_parquet(config.paths.processed / "predictions_hurdle.parquet")
    fc = pred[
        (pred["origin"] == config.models.hurdle.forecast_origin) & (pred["crop_year"] == latest)
    ]
    fc = fc.merge(names, on="county_fips", validate="one_to_one")

    return [
        fig_trend(cy, out / "fig1_trend.png"),
        fig_scatter(feat, both, years, out / "fig2_acres_vs_workers.png"),
        fig_map_workers(g, base, out / "fig3_map_workers.png"),
        fig_map_gap(g, config.models.gap.min_years_positive, n_years, out / "fig4_map_gap.png"),
        fig_map_exposure(g, base, min_wage, out / "fig5_map_exposure.png"),
        fig_map_archetypes(g, prof, out / "fig6_map_archetypes.png"),
        fig_k(sel, out / "fig7_k_selection.png"),
        fig_intensity(pd.read_csv(rep / "models" / "nnls_beta.csv"), out / "fig8_intensity.png"),
        fig_mae(
            pd.read_csv(rep / "models" / "backtest.csv"),
            pd.read_csv(rep / "models" / "hurdle_backtest.csv"),
            config.models.val_year,
            config.models.test_year,
            out / "fig9_model_mae.png",
        ),
        fig_bills(exp, out / "fig10_wage_bills.png"),
        fig_map_workers(
            gl,
            latest,
            out / "fig11_map_workers_latest.png",
            f"{'so far: cases received ' + asof_s if partial else ''}",
        ),
        fig_forecast_latest(fc, latest, asof_s, out / "fig12_forecast_latest.png"),
    ]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Report figures (E6-1)")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
