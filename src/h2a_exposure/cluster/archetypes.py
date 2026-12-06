"""S6-1 (E8-1, D50): county archetypes from crop mix, H-2A use and the reliance gap.

Unit: one row per county with FSA acres (counties absent from FSA are not clustered: their
crop mix is unobserved, and nothing is imputed). Features, averaged over the last
`cluster.window_years` complete crop years (ending at `models.test_year`):

- share of FSA planted acres in each crop group (`cluster.share_groups`);
- log(1 + fruit and vegetable acres): the scale of specialty cropping;
- log(1 + certified H-2A workers): the scale of H-2A use (0 is a structural zero);
- asinh(reliance gap): the county's mean residual from the crop-only gap model (D46), over all
  complete years; asinh keeps the sign and compresses the few very large gaps.

Features are standardised (z-scores). k-means and Ward clustering are fitted for
k = 2 .. k_max; k is the best mean silhouette among k_min .. k_max (k = 2 is reported, but only
separates H-2A from non-H-2A counties). The two methods are compared at the chosen k with the
adjusted Rand index. Archetype names are generated from the centroid z-scores (features with
|z| >= label_z), so no label is typed after looking at the result.

The wage-bill exposure is NOT a clustering feature: a county without H-2A hours has no percent
change, and filling one in would be imputation. It is summarised per archetype in the profile.

Outputs: reports/cluster/{archetype_features,k_selection,archetypes,archetype_profile,
         archetype_centroids}.csv
Run:     uv run python -m h2a_exposure.cluster.archetypes
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_samples, silhouette_score

from ..config import Config, default_config_path, load_config
from ..utils.logs import setup_logging

log = logging.getLogger(__name__)

LABELS = {
    "share_fresh_fruit": "fresh fruit",
    "share_processed_fruit": "processed fruit",
    "share_fresh_veg": "fresh vegetables",
    "share_processed_veg": "processed vegetables",
    "share_nursery_hort": "nursery",
    "share_field_crop": "field crops",
    "share_forage_pasture": "forage/pasture",
    "log_fruit_veg_acres": "fruit & veg acres",
    "log_h2a_workers": "H-2A workers",
    "gap_asinh": "reliance gap",
}


def window(config: Config) -> list[int]:
    end = config.models.test_year
    return list(range(end - config.cluster.window_years + 1, end + 1))


def features(panel: pd.DataFrame, gap: pd.DataFrame, config: Config) -> pd.DataFrame:
    """One row per FSA county; raw means and the transformed clustering features."""
    years = window(config)
    p = panel[panel["crop_year"].isin(years) & (panel["fsa_missing_county"] == 0)]
    if p["h2a_year_truncated"].any():
        raise ValueError(f"cluster window {years} includes a truncated crop year")
    acre_cols = [f"fsa_{g}_acres" for g in config.cluster.share_groups]
    agg = p.groupby(["county_fips", "county_key"])[
        [*acre_cols, "fsa_total_acres", "fsa_fruit_veg_acres", "workers_certified"]
    ].mean()
    if (agg.groupby(level=0).size() > 1).any():
        raise ValueError("county_fips not unique")
    f = agg.reset_index()
    for g in config.cluster.share_groups:
        f[f"share_{g}"] = f[f"fsa_{g}_acres"] / f["fsa_total_acres"]
    f["log_fruit_veg_acres"] = np.log1p(f["fsa_fruit_veg_acres"])
    f["log_h2a_workers"] = np.log1p(f["workers_certified"])
    g = gap[gap["model"] == config.cluster.gap_model][
        ["county_fips", "mean_residual", "persistent_gap"]
    ]
    f = f.merge(g, on="county_fips", how="left", validate="one_to_one")
    f["gap_asinh"] = np.arcsinh(f["mean_residual"])
    missing = f[feature_names(config)].isna().any(axis=1)
    if missing.any():
        raise ValueError(f"unobserved features for {f.loc[missing, 'county_key'].tolist()}")
    return f


def feature_names(config: Config) -> list[str]:
    return [
        *[f"share_{g}" for g in config.cluster.share_groups],
        "log_fruit_veg_acres",
        "log_h2a_workers",
        "gap_asinh",
    ]


def zscore(x: pd.DataFrame) -> pd.DataFrame:
    sd = x.std(ddof=0).replace(0, 1.0)
    return (x - x.mean()) / sd


def fit(z: np.ndarray, k: int, method: str, config: Config) -> np.ndarray:
    if method == "kmeans":
        km = KMeans(
            n_clusters=k, n_init=config.cluster.n_init, random_state=config.cluster.random_state
        )
        return np.asarray(km.fit_predict(z))
    return np.asarray(AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(z))


def select_k(z: np.ndarray, config: Config) -> tuple[pd.DataFrame, int]:
    c = config.cluster
    rows = []
    for k in range(2, c.k_max + 1):
        lab = {m: fit(z, k, m, config) for m in ("kmeans", "ward")}
        rows.append(
            {
                "k": k,
                "silhouette_kmeans": silhouette_score(z, lab["kmeans"]),
                "silhouette_ward": silhouette_score(z, lab["ward"]),
                "ari_kmeans_vs_ward": adjusted_rand_score(lab["kmeans"], lab["ward"]),
                "smallest_cluster": int(np.bincount(lab[c.method]).min()),
                "eligible": c.k_min <= k,
            }
        )
    sel = pd.DataFrame(rows)
    col = f"silhouette_{c.method}"
    k_best = int(sel.loc[sel["eligible"]].sort_values(col, ascending=False)["k"].iloc[0])
    sel["chosen"] = sel["k"] == k_best
    return sel, k_best


def relabel_by_size(labels: np.ndarray, workers: pd.Series) -> np.ndarray:
    """Archetype 1 = the cluster with the most H-2A workers, so numbering is stable and meaningful."""
    order = pd.Series(workers.to_numpy()).groupby(labels).sum().sort_values(ascending=False).index
    remap = {old: new + 1 for new, old in enumerate(order)}
    return np.array([remap[v] for v in labels])


def name(centroid: pd.Series, label_z: float) -> str:
    strong = centroid[centroid.abs() >= label_z].sort_values(key=lambda s: -s.abs())
    if strong.empty:
        return "near the state average"
    parts = [f"{'high' if v > 0 else 'low'} {LABELS[k]}" for k, v in strong.head(3).items()]
    return ", ".join(parts)


def profile(f: pd.DataFrame, exposure: pd.DataFrame, config: Config) -> pd.DataFrame:
    e = exposure[
        ["county_fips", "bill_A", "bill_C", "change_C_vs_A", "hours_skill_i", "hours_skill_ii"]
    ]
    d = f.merge(e, on="county_fips", how="left", validate="one_to_one")
    # counties with no H-2A hours in the base year have a structural $0 change, not a missing one
    for col in ["bill_A", "bill_C", "change_C_vs_A", "hours_skill_i", "hours_skill_ii"]:
        d[col] = d[col].fillna(0.0)
    rows = []
    for a, g in d.groupby("archetype"):
        top = g.sort_values("workers_certified", ascending=False)["county_key"].str.title().head(5)
        hours = g["hours_skill_i"].sum() + g["hours_skill_ii"].sum()
        rows.append(
            {
                "archetype": a,
                "name": g["archetype_name"].iloc[0],
                "counties": len(g),
                "largest_counties": ", ".join(top),
                "h2a_workers_mean": g["workers_certified"].sum(),
                "share_of_state_h2a": g["workers_certified"].sum() / d["workers_certified"].sum(),
                "counties_using_h2a": int((g["workers_certified"] > 0).sum()),
                "fruit_veg_acres_mean": g["fsa_fruit_veg_acres"].sum(),
                "fruit_veg_share_of_acres": g["fsa_fruit_veg_acres"].sum()
                / g["fsa_total_acres"].sum(),
                "workers_per_1000_fruit_veg_acres": 1000
                * g["workers_certified"].sum()
                / max(g["fsa_fruit_veg_acres"].sum(), 1e-9),
                "persistent_gap_counties": int(
                    g["persistent_gap"].fillna(False).astype(bool).sum()
                ),
                "gap_mean_residual_sum": g["mean_residual"].sum(),
                "bill_change_C_vs_A_musd": g["change_C_vs_A"].sum() / 1e6,
                "bill_change_C_vs_A_pct": 100 * g["change_C_vs_A"].sum() / g["bill_A"].sum()
                if g["bill_A"].sum() > 0
                else np.nan,
                "skill_i_share_of_hours": g["hours_skill_i"].sum() / hours if hours > 0 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def run(config: Config) -> dict[str, pd.DataFrame]:
    panel = pd.read_parquet(config.paths.processed / "panel.parquet")
    gap = pd.read_csv(
        config.paths.reports / "models" / "reliance_gap.csv", dtype={"county_fips": str}
    )
    exposure = pd.read_csv(
        config.paths.reports / "scenarios" / "exposure.csv", dtype={"county_fips": str}
    )
    f = features(panel, gap, config)
    cols = feature_names(config)
    zdf = zscore(f[cols])
    z = zdf.to_numpy()
    sel, k = select_k(z, config)
    lab = relabel_by_size(fit(z, k, config.cluster.method, config), f["workers_certified"])
    ward = fit(z, k, "ward", config)
    f["archetype"] = lab
    f["silhouette"] = silhouette_samples(z, lab)
    f["ward_cluster"] = ward
    cent = zdf.groupby(lab).mean()
    cent.index.name = "archetype"
    names = {a: name(cent.loc[a], config.cluster.label_z) for a in cent.index}
    f["archetype_name"] = f["archetype"].map(names)
    prof = profile(f, exposure, config)
    cent_out = cent.reset_index()
    cent_out.insert(1, "name", cent_out["archetype"].map(names))

    rep = config.paths.reports / "cluster"
    rep.mkdir(parents=True, exist_ok=True)
    f.to_csv(rep / "archetype_features.csv", index=False)
    sel.round(4).to_csv(rep / "k_selection.csv", index=False)
    f[
        ["county_fips", "county_key", "archetype", "archetype_name", "silhouette", "ward_cluster"]
    ].to_csv(rep / "archetypes.csv", index=False)
    prof.round(4).to_csv(rep / "archetype_profile.csv", index=False)
    cent_out.round(3).to_csv(rep / "archetype_centroids.csv", index=False)
    log.info(
        "k=%d (%s, silhouette %.3f; ARI vs ward %.3f) on %d counties, window %s",
        k,
        config.cluster.method,
        float(sel.loc[sel["chosen"], f"silhouette_{config.cluster.method}"].iloc[0]),
        float(sel.loc[sel["chosen"], "ari_kmeans_vs_ward"].iloc[0]),
        len(f),
        window(config),
    )
    return {"features": f, "k_selection": sel, "profile": prof, "centroids": cent_out}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="County archetypes (E8-1)")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()
