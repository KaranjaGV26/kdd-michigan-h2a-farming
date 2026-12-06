"""S0-4: H-2A schema presence and Michigan profile (read-only discovery; no modelling).

Outputs (reports/discovery/):
  h2a_file_meta.csv            sheet, header row, rows, columns per file
  h2a_raw_columns.csv          exact raw column names and cleaned names, per file
  h2a_schema_presence.csv      cleaned column x file presence matrix
  h2a_canonical_coverage.csv   canonical field x FY: raw column(s) used, null rates
  h2a_mi_funnel.csv            per FY: rows -> MI worksite -> certified -> one row per case
  h2a_mi_status_counts.csv     MI case statuses per FY (upper-cased)
  h2a_crop_year_vs_fy.csv      crop_year - fiscal_year offsets per FY
  h2a_mi_geo_quality.csv       county text / ZIP resolution and agreement per FY
  h2a_mi_county_zip_conflicts.csv, h2a_mi_unmatched_county_text.csv
  h2a_addendum_a_coverage.csv  Addendum A rows, MI case share, expected vs observed rows
  h2a_addendum_a_mi_crops.csv  top crop/activity texts for MI cases per FY
  h2a_addendum_b_profile.csv   Addendum B Employment: rows, MI rows, extra-worksite cases
  h2a_wage_tiers.csv           MI wage offers against the AEWR/OEWS thresholds
  h2a_mi_profile.md            the narrative summary
Run:  uv run python -m h2a_exposure.discovery.h2a_profile
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config, default_config_path, load_config
from ..geo.county import clean_zip, load_county_dim, name_to_fips, norm_county, zip_to_county_norm
from ..ingest import raw
from ..utils.logs import setup_logging
from ..utils.waterfall import Waterfall
from .h2a_fields import FieldMap, canonical, coalesce, to_date, to_number

log = logging.getLogger(__name__)


# ── loading ───────────────────────────────────────────────────────────────────


@dataclass
class H2AFiles:
    main: dict[int, pd.DataFrame] = field(default_factory=dict)
    adda: dict[tuple[int, str], pd.DataFrame] = field(default_factory=dict)
    addb: dict[int, pd.DataFrame] = field(default_factory=dict)
    meta: list[dict[str, object]] = field(default_factory=list)


def load_h2a(config: Config, *, with_addb: bool = True) -> H2AFiles:
    files = H2AFiles()
    m = raw.manifest(config)
    kinds = ["h2a_main", "h2a_addendum_a"] + (["h2a_addendum_b_employment"] if with_addb else [])
    for kind in kinds:
        for _, row in m[(m["kind"] == kind) & (m["selected"] == "True")].iterrows():
            fy = int(row["fiscal_or_crop_year"])
            df, meta = raw.load(config, row)
            label = {
                "h2a_main": "main",
                "h2a_addendum_a": "adda",
                "h2a_addendum_b_employment": "addb_emp",
            }[kind]
            form = row["form"] or ""
            files.meta.append(
                {
                    "file_label": f"{label}_FY{fy}{'_' + form if form and label == 'adda' else ''}",
                    "kind": kind,
                    "fiscal_year": fy,
                    "form": form,
                    "file": meta.source,
                    "sheet": meta.sheet,
                    "all_sheets": " | ".join(meta.sheet_names),
                    "header_row": meta.header_row,
                    "rows": meta.n_rows,
                    "columns": len(meta.columns),
                    "empty_rows_dropped": meta.n_empty_rows_dropped,
                    "engine": meta.engine,
                    "_raw_columns": meta.raw_columns,
                    "_columns": meta.columns,
                }
            )
            if kind == "h2a_main":
                files.main[fy] = df
            elif kind == "h2a_addendum_a":
                files.adda[(fy, form or "only")] = df
            else:
                files.addb[fy] = df
    return files


# ── schema ────────────────────────────────────────────────────────────────────


def schema_tables(files: H2AFiles) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    meta = pd.DataFrame(files.meta)
    raw_cols = [
        {"file_label": r["file_label"], "position": i, "raw_name": rn, "clean_name": cn}
        for r in files.meta
        for i, (rn, cn) in enumerate(zip(r["_raw_columns"], r["_columns"], strict=True))  # type: ignore[call-overload]
    ]
    raw_df = pd.DataFrame(raw_cols)
    presence = (
        raw_df.assign(present=1)
        .pivot_table(
            index="clean_name", columns="file_label", values="present", fill_value=0, aggfunc="max"
        )
        .astype(int)
    )
    order = list(meta["file_label"])
    presence = presence.reindex(columns=order, fill_value=0)
    presence.insert(0, "n_files", presence.sum(axis=1))
    presence = presence.sort_values(["n_files", "clean_name"], ascending=[False, True])
    return meta.drop(columns=["_raw_columns", "_columns"]), raw_df, presence


# ── Michigan funnel ───────────────────────────────────────────────────────────


def upper(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().str.upper()


def master_rows(can: pd.DataFrame, fy: int) -> tuple[pd.Series, dict[str, int]]:
    """Boolean mask of one master row per case_number, with diagnostics."""
    case = can["case_number"]
    info: dict[str, int] = {}
    if fy <= 2019:
        # first PRI row of each case; a case without a PRI row keeps its first row (counted)
        msi = upper(can["master_sub_indicator"])
        is_pri = msi.str.startswith("PRI").fillna(False).astype(bool)
        order = pd.DataFrame({"case": case, "not_pri": ~is_pri}).sort_values(
            "not_pri", kind="stable"
        )
        keep = ~order["case"].duplicated(keep="first")
        mask = keep.reindex(can.index).fillna(False).astype(bool)
        pri_per_case = is_pri.groupby(case).sum()
        info["cases_without_primary_row"] = int((pri_per_case == 0).sum())
        info["cases_with_multiple_primary_rows"] = int((pri_per_case > 1).sum())
    else:
        mask = ~case.duplicated(keep="first")
    info["duplicate_case_rows"] = int(case.duplicated().sum())
    return mask.astype(bool), info


@dataclass
class FYProfile:
    fy: int
    can: pd.DataFrame
    used: dict[str, list[str]]
    mi: pd.Series
    cert: pd.Series
    master: pd.Series
    info: dict[str, int]

    @property
    def mi_cert_master(self) -> pd.DataFrame:
        return self.can[self.mi & self.cert & self.master]


def profile_fy(df: pd.DataFrame, fy: int, fmap: FieldMap, config: Config) -> FYProfile:
    can, used = canonical(df, fmap, fy)
    mi = upper(can["worksite_state"]).isin(config.h2a.michigan_values).fillna(False)
    cert = (
        upper(can["case_status"])
        .str.contains(config.h2a.certified_substring, regex=False)
        .fillna(False)
    )
    _master_all, info = master_rows(can, fy)
    sub = can[mi]
    m_mi, info_mi = master_rows(sub, fy) if len(sub) else (pd.Series(dtype=bool), {})
    master = pd.Series(False, index=can.index)
    master.loc[m_mi.index] = m_mi
    info.update({f"mi_{k}": v for k, v in info_mi.items()})
    start = to_date(can["employment_start_date"])
    if fy >= 2020:
        start = start.fillna(to_date(can["employment_begin_date"]))
    can["start_date"] = start
    can["crop_year"] = start.dt.year.astype("Int64")
    can["workers_certified_num"] = to_number(can["workers_certified"])
    return FYProfile(fy, can, used, mi.astype(bool), cert.astype(bool), master.astype(bool), info)


def funnel_table(profiles: dict[int, FYProfile], config: Config) -> tuple[pd.DataFrame, Waterfall]:
    rows = []
    wf = Waterfall("h2a_mi_funnel")
    for fy, p in sorted(profiles.items()):
        can = p.can
        emp_mi = upper(can["employer_state"]).isin(config.h2a.michigan_values).fillna(False)
        mic = p.mi & p.cert
        mcm = p.mi_cert_master
        rows.append(
            {
                "fiscal_year": fy,
                "rows": len(can),
                "distinct_cases": can["case_number"].nunique(),
                "duplicate_case_rows": p.info["duplicate_case_rows"],
                "mi_worksite_rows": int(p.mi.sum()),
                "mi_employer_non_mi_worksite_rows": int((emp_mi & ~p.mi).sum()),
                "non_mi_employer_mi_worksite_rows": int((~emp_mi & p.mi).sum()),
                "mi_worksite_cases": can.loc[p.mi, "case_number"].nunique(),
                "mi_certified_rows": int(mic.sum()),
                "mi_certified_master_rows": len(mcm),
                "mi_certified_cases": can.loc[mic, "case_number"].nunique(),
                "mi_certified_workers": float(mcm["workers_certified_num"].sum()),
                "mi_workers_null": int(mcm["workers_certified_num"].isna().sum()),
                "mi_start_date_parsed_share": round(float(mcm["start_date"].notna().mean()), 4)
                if len(mcm)
                else np.nan,
                **{k: v for k, v in p.info.items() if k != "duplicate_case_rows"},
            }
        )
        wf.add(f"FY{fy} all rows", len(can), len(can), "national file")
        wf.add(f"FY{fy} MI worksite", len(can), int(p.mi.sum()), "WORKSITE_STATE not Michigan")
        wf.add(f"FY{fy} certified", int(p.mi.sum()), int(mic.sum()), "status lacks CERTIFICATION")
        wf.add(f"FY{fy} one row per case", int(mic.sum()), len(mcm), "sub/duplicate rows of a case")
    return pd.DataFrame(rows), wf


def status_counts(profiles: dict[int, FYProfile]) -> pd.DataFrame:
    parts = []
    for fy, p in profiles.items():
        s = (
            upper(p.can.loc[p.mi, "case_status"])
            .fillna("<NULL>")
            .value_counts()
            .rename("rows")
            .reset_index()
        )
        s.insert(0, "fiscal_year", fy)
        parts.append(s)
    out = pd.concat(parts).rename(columns={"case_status": "status_upper"})
    out["counted_as_certified"] = out["status_upper"].str.contains("CERTIFICATION", regex=False)
    return out


def crop_year_offsets(profiles: dict[int, FYProfile]) -> pd.DataFrame:
    rows = []
    for fy, p in profiles.items():
        m = p.mi_cert_master
        off = (m["crop_year"] - fy).astype("Float64")
        rows.append(
            {
                "fiscal_year": fy,
                "mi_cases": len(m),
                "crop_year_eq_fy": int((off == 0).sum()),
                "crop_year_eq_fy_minus_1": int((off == -1).sum()),
                "crop_year_eq_fy_plus_1": int((off == 1).sum()),
                "other_offset": int((off.notna() & ~off.isin([-1, 0, 1])).sum()),
                "no_start_date": int(off.isna().sum()),
                "workers_fy_minus_1": float(m.loc[off == -1, "workers_certified_num"].sum()),
                "start_month_mode": int(m["start_date"].dt.month.mode().iloc[0])
                if m["start_date"].notna().any()
                else None,
            }
        )
    return pd.DataFrame(rows)


# ── geography ─────────────────────────────────────────────────────────────────


def geo_quality(
    profiles: dict[int, FYProfile], config: Config
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dim = load_county_dim(_crosswalk(config))
    lookup = name_to_fips(dim)
    rows, conflicts, unmatched = [], [], []
    for fy, p in profiles.items():
        m = p.mi_cert_master.copy()
        m["county_norm"] = m["worksite_county"].map(norm_county)
        m["county_fips_text"] = m["county_norm"].map(lookup)
        m["zip5"] = m["worksite_postal_code"].map(clean_zip)
        m["zip_county_norm"] = m["zip5"].map(zip_to_county_norm)
        m["county_fips_zip"] = m["zip_county_norm"].map(lookup)
        both = m["county_fips_text"].notna() & m["county_fips_zip"].notna()
        agree = both & (m["county_fips_text"] == m["county_fips_zip"])
        resolved = m["county_fips_text"].notna() | m["county_fips_zip"].notna()
        w = m["workers_certified_num"].fillna(0)
        rows.append(
            {
                "fiscal_year": fy,
                "mi_cases": len(m),
                "county_text_present": int(m["county_norm"].notna().sum()),
                "county_text_matched": int(m["county_fips_text"].notna().sum()),
                "zip_valid_5digit": int(m["zip5"].notna().sum()),
                "zip_matched_mi_county": int(m["county_fips_zip"].notna().sum()),
                "both_resolved": int(both.sum()),
                "text_zip_agree": int(agree.sum()),
                "agreement_rate": round(float(agree.sum() / both.sum()), 4)
                if both.sum()
                else np.nan,
                "resolved_by_text_or_zip": int(resolved.sum()),
                "unresolved_cases": int((~resolved).sum()),
                "unresolved_workers": float(w[~resolved].sum()),
                "workers_total": float(w.sum()),
            }
        )
        c = m[both & ~agree]
        conflicts.append(
            c.assign(fiscal_year=fy)[
                [
                    "fiscal_year",
                    "case_number",
                    "worksite_county",
                    "worksite_city",
                    "worksite_postal_code",
                    "county_fips_text",
                    "county_fips_zip",
                    "workers_certified_num",
                ]
            ]
        )
        u = m[m["county_norm"].notna() & m["county_fips_text"].isna()]
        unmatched.append(
            u.assign(fiscal_year=fy)[
                [
                    "fiscal_year",
                    "worksite_county",
                    "worksite_city",
                    "worksite_postal_code",
                    "county_fips_zip",
                    "workers_certified_num",
                ]
            ]
        )
    unm = pd.concat(unmatched)
    unm_summary = (
        unm.groupby("worksite_county", dropna=False)
        .agg(
            rows=("fiscal_year", "size"),
            years=("fiscal_year", lambda s: ",".join(map(str, sorted(set(s))))),
            workers=("workers_certified_num", "sum"),
            zip_fips_suggestion=(
                "county_fips_zip",
                lambda s: ",".join(sorted({x for x in s.dropna()})),
            ),
        )
        .sort_values("rows", ascending=False)
        .reset_index()
    )
    return pd.DataFrame(rows), pd.concat(conflicts), unm_summary


def _crosswalk(config: Config) -> Path:
    sel = raw.selected(config, "nass")
    hit = sel[sel["dest_path"].str.endswith("mi_county_asd_crosswalk.csv")]
    return raw.raw_path(hit.iloc[0])


# ── addenda ───────────────────────────────────────────────────────────────────


def addendum_a_tables(
    files: H2AFiles, profiles: dict[int, FYProfile], fmap: FieldMap
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, crops = [], []
    by_fy: dict[int, list[tuple[str, pd.DataFrame]]] = {}
    for (fy, form), df in files.adda.items():
        by_fy.setdefault(fy, []).append((form, df))
    for fy, parts in sorted(by_fy.items()):
        frames = []
        for form, df in parts:
            can, used = canonical(df, fmap, fy, source="Addendum A")
            can["form"] = form
            frames.append(can)
            rows.append(
                {
                    "fiscal_year": fy,
                    "form": form,
                    "rows": len(df),
                    "columns": df.shape[1],
                    "used_columns": "; ".join(f"{k}={'|'.join(v)}" for k, v in used.items() if v),
                }
            )
        a = pd.concat(frames, ignore_index=True)
        p = profiles.get(fy)
        if p is None:
            continue
        mcm = p.mi_cert_master
        mi_cases = set(mcm["case_number"])
        a_mi = a[a["case_number"].isin(mi_cases)]
        expected = (
            to_number(mcm["n_addendum_a_records"])
            if "n_addendum_a_records" in mcm
            else pd.Series(dtype=float)
        )
        rows.append(
            {
                "fiscal_year": fy,
                "form": "ALL",
                "rows": len(a),
                "mi_certified_cases": len(mi_cases),
                "mi_cases_with_addendum_a": a_mi["case_number"].nunique(),
                "mi_case_share": round(a_mi["case_number"].nunique() / len(mi_cases), 4)
                if mi_cases
                else np.nan,
                "mi_addendum_a_rows": len(a_mi),
                "mi_expected_rows_from_main": float(expected.sum()) if len(expected) else np.nan,
                "mi_cases_expecting_rows": int((expected > 0).sum()) if len(expected) else np.nan,
                "mi_workers_on_cases_with_addendum_a": float(
                    mcm.loc[
                        mcm["case_number"].isin(set(a_mi["case_number"])), "workers_certified_num"
                    ].sum()
                ),
                "mi_workers_total": float(mcm["workers_certified_num"].sum()),
            }
        )
        top = (
            upper(a_mi["crop_activity_text"])
            .fillna("<NULL>")
            .value_counts()
            .head(40)
            .rename("rows")
            .reset_index()
        )
        top.insert(0, "fiscal_year", fy)
        crops.append(top)
    return pd.DataFrame(rows), pd.concat(crops).rename(
        columns={"crop_activity_text": "crop_activity_upper"}
    ) if crops else pd.DataFrame()


def addendum_b_table(files: H2AFiles, profiles: dict[int, FYProfile]) -> pd.DataFrame:
    rows = []
    for fy, df in sorted(files.addb.items()):
        p = profiles.get(fy)
        state_col = next((c for c in df.columns if c.startswith("PLACE_OF_EMPLOYMENT_STATE")), None)
        county_col = next(
            (c for c in df.columns if c.startswith("PLACE_OF_EMPLOYMENT_COUNTY")), None
        )
        mcm = p.mi_cert_master if p else pd.DataFrame(columns=["case_number", "n_worksite_records"])
        nwr = to_number(mcm["n_worksite_records"]) if len(mcm) else pd.Series(dtype=float)
        mi_cases = set(mcm["case_number"])
        b_mi_case = df[df["CASE_NUMBER"].isin(mi_cases)] if "CASE_NUMBER" in df else df.iloc[0:0]
        st = upper(df[state_col]) if state_col else pd.Series(dtype="string")
        rows.append(
            {
                "fiscal_year": fy,
                "rows": len(df),
                "columns": " ".join(df.columns),
                "state_column": state_col,
                "county_column": county_col,
                "rows_in_mi": int(st.isin(["MI", "MICHIGAN"]).sum()) if state_col else np.nan,
                "rows_for_mi_certified_cases": len(b_mi_case),
                "rows_for_mi_cases_outside_mi": int(
                    (~upper(b_mi_case[state_col]).isin(["MI", "MICHIGAN"])).sum()
                )
                if state_col and len(b_mi_case)
                else 0,
                "mi_cases_with_more_than_one_worksite": int((nwr > 1).sum()),
                "rows_in_mi_for_non_mi_primary_cases": int(
                    (st.isin(["MI", "MICHIGAN"]) & ~df["CASE_NUMBER"].isin(mi_cases)).sum()
                )
                if state_col
                else np.nan,
            }
        )
    return pd.DataFrame(rows)


# ── wages ─────────────────────────────────────────────────────────────────────


def wage_tiers(
    profiles: dict[int, FYProfile], config: Config, years: tuple[int, ...] = (2025, 2026)
) -> pd.DataFrame:
    t = config.h2a.wage_thresholds
    edges = sorted(
        {
            t[k]
            for k in (
                "mi_min_wage_2026",
                "skill_i_base_2026",
                "skill_ii_aca_2026",
                "skill_ii_base_2026",
                "aewr_fls_2025",
            )
            if k in t
        }
    )
    rows = []
    for fy in years:
        p = profiles.get(fy)
        if p is None:
            rows.append({"fiscal_year": fy, "tier": "FILE NOT STAGED", "cases": np.nan})
            continue
        m = p.mi_cert_master.copy()
        m["wage"] = to_number(m["basic_wage_rate"])
        unit = upper(m["basic_wage_unit"])
        hourly = unit.isin(["HOUR", "HR", "HOURLY", "PER HOUR"]).fillna(False)
        exp = to_number(m["experience_months"])
        w = m["workers_certified_num"]
        labels = []
        for v, h in zip(m["wage"], hourly, strict=True):
            if not h or pd.isna(v):
                labels.append("non-hourly or missing")
                continue
            lab = f"< {edges[0]:.2f}"
            for e in edges:
                if np.isclose(v, e, atol=0.005):
                    lab = f"= {e:.2f}"
                    break
                if v > e:
                    lab = f"> {e:.2f}"
            labels.append(lab)
        m["tier"] = labels
        g = m.groupby("tier").agg(
            cases=("case_number", "size"), workers=("workers_certified_num", "sum")
        )
        g["case_share"] = (g["cases"] / g["cases"].sum()).round(4)
        g["worker_share"] = (g["workers"] / g["workers"].sum()).round(4)
        g = g.reset_index()
        g.insert(0, "fiscal_year", fy)
        rows.extend(g.to_dict("records"))
        rows.append(
            {
                "fiscal_year": fy,
                "tier": "experience < 3 months (share of cases / workers)",
                "cases": int((exp < config.h2a.skill_ii_min_experience_months).sum()),
                "workers": float(w[exp < config.h2a.skill_ii_min_experience_months].sum()),
                "case_share": round(float((exp < 3).sum() / exp.notna().sum()), 4)
                if exp.notna().any()
                else np.nan,
                "worker_share": round(float(w[exp < 3].sum() / w[exp.notna()].sum()), 4)
                if exp.notna().any()
                else np.nan,
            }
        )
        rows.append(
            {"fiscal_year": fy, "tier": "experience missing", "cases": int(exp.isna().sum())}
        )
    return pd.DataFrame(rows)


def coverage_table(profiles: dict[int, FYProfile]) -> pd.DataFrame:
    rows = []
    for fy, p in profiles.items():
        mcm = p.mi_cert_master
        for f, used in p.used.items():
            rows.append(
                {
                    "canonical_field": f,
                    "fiscal_year": fy,
                    "raw_columns_used": " | ".join(used) if used else "NOT AVAILABLE",
                    "null_rate_all": round(float(p.can[f].isna().mean()), 4) if used else 1.0,
                    "null_rate_mi_certified": round(float(mcm[f].isna().mean()), 4)
                    if used and len(mcm)
                    else (1.0 if not used else np.nan),
                }
            )
    return pd.DataFrame(rows)


# ── report ────────────────────────────────────────────────────────────────────


def build_profiles(config: Config, files: H2AFiles) -> dict[int, FYProfile]:
    fmap = FieldMap.load(config.h2a.field_map)
    return {fy: profile_fy(df, fy, fmap, config) for fy, df in sorted(files.main.items())}


def run(config: Config) -> dict[str, pd.DataFrame]:
    files = load_h2a(config)
    fmap = FieldMap.load(config.h2a.field_map)
    profiles = build_profiles(config, files)
    meta, raw_cols, presence = schema_tables(files)
    funnel, wf = funnel_table(profiles, config)
    out = {
        "h2a_file_meta": meta,
        "h2a_raw_columns": raw_cols,
        "h2a_schema_presence": presence.reset_index(),
        "h2a_canonical_coverage": coverage_table(profiles),
        "h2a_mi_funnel": funnel,
        "h2a_mi_status_counts": status_counts(profiles),
        "h2a_crop_year_vs_fy": crop_year_offsets(profiles),
    }
    geo, conflicts, unmatched = geo_quality(profiles, config)
    out.update(
        {
            "h2a_mi_geo_quality": geo,
            "h2a_mi_county_zip_conflicts": conflicts,
            "h2a_mi_unmatched_county_text": unmatched,
        }
    )
    adda, crops = addendum_a_tables(files, profiles, fmap)
    out.update({"h2a_addendum_a_coverage": adda, "h2a_addendum_a_mi_crops": crops})
    out["h2a_addendum_b_profile"] = addendum_b_table(files, profiles)
    out["h2a_wage_tiers"] = wage_tiers(profiles, config)
    d = config.paths.reports / "discovery"
    d.mkdir(parents=True, exist_ok=True)
    for name, df in out.items():
        df.to_csv(d / f"{name}.csv", index=False)
    wf.save(config.paths.reports / "discovery" / "waterfall_h2a_mi_funnel.csv")
    (d / "h2a_mi_profile.md").write_text(render_md(out, config), encoding="utf-8")
    log.info("wrote %d H-2A discovery tables to %s", len(out), d)
    return out


def _md(df: pd.DataFrame, cols: list[str] | None = None) -> str:
    return (df[cols] if cols else df).to_markdown(index=False)


def render_md(o: dict[str, pd.DataFrame], config: Config) -> str:
    f = o["h2a_mi_funnel"]
    meta = o["h2a_file_meta"]
    staged = sorted(meta.loc[meta["kind"] == "h2a_main", "fiscal_year"].unique())
    missing = [y for y in config.h2a.fiscal_years if y not in staged]
    cov = o["h2a_canonical_coverage"]
    na = (
        cov[cov["raw_columns_used"] == "NOT AVAILABLE"]
        .groupby("canonical_field")["fiscal_year"]
        .apply(lambda s: ",".join(map(str, s)))
    )
    lines = [
        "# H-2A schema and Michigan profile (S0-4)",
        "",
        "Generated by `h2a_exposure.discovery.h2a_profile` from data/raw via the manifest.",
        f"Fiscal years staged: {', '.join(map(str, staged))}. Not staged: {', '.join(map(str, missing)) or 'none'}.",
        "",
        "## Files",
        "",
        _md(
            meta,
            ["file_label", "file", "sheet", "header_row", "rows", "columns", "empty_rows_dropped"],
        ),
        "",
        "## Michigan funnel (worksite state only; certified = status contains CERTIFICATION)",
        "",
        _md(
            f,
            [
                "fiscal_year",
                "rows",
                "duplicate_case_rows",
                "mi_worksite_rows",
                "mi_employer_non_mi_worksite_rows",
                "non_mi_employer_mi_worksite_rows",
                "mi_certified_rows",
                "mi_certified_master_rows",
                "mi_certified_workers",
                "mi_workers_null",
                "mi_start_date_parsed_share",
            ],
        ),
        "",
        "## Crop year vs fiscal year (MI certified cases)",
        "",
        _md(o["h2a_crop_year_vs_fy"]),
        "",
        "## Geography: county text vs ZIP (MI certified cases)",
        "",
        _md(o["h2a_mi_geo_quality"]),
        "",
        f"Unmatched county texts: {len(o['h2a_mi_unmatched_county_text'])} distinct values (h2a_mi_unmatched_county_text.csv); "
        f"text/ZIP conflicts: {len(o['h2a_mi_county_zip_conflicts'])} cases (h2a_mi_county_zip_conflicts.csv).",
        "",
        "## Addendum A coverage",
        "",
        _md(o["h2a_addendum_a_coverage"].drop(columns=["used_columns"], errors="ignore")),
        "",
        "## Addendum B Employment",
        "",
        _md(o["h2a_addendum_b_profile"].drop(columns=["columns"])),
        "",
        "## Wage offers vs thresholds (MI certified cases, hourly units)",
        "",
        _md(o["h2a_wage_tiers"]),
        "",
        "## Canonical fields not available (by FY)",
        "",
        na.rename("fiscal_years_not_available").reset_index().to_markdown(index=False)
        if len(na)
        else "All mapped.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="S0-4 H-2A schema and Michigan profile")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    setup_logging()
    run(load_config(args.config or default_config_path()))


if __name__ == "__main__":
    main()


__all__ = ["FYProfile", "H2AFiles", "build_profiles", "coalesce", "load_h2a", "run"]
