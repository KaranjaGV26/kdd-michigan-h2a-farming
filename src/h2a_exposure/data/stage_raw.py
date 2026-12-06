"""S0-2: stage raw data into data/raw, write data/MANIFEST.csv, lock data/raw read-only.

Two sources, both handled in one idempotent pass:

* **In place.** data/raw already holds the Drive mirror (original folder and file
  names). Those files are registered, hashed and locked where they are.
* **--source DIR** (or `data.source_data_root` in the config). New files (for example
  the FY2026 files and record layouts downloaded from Drive) are classified and copied
  byte for byte (`shutil.copy2`) into the layout in `data.layout`. Nothing in the source
  is moved or deleted.

A file whose destination already exists with the same size and SHA-256 is skipped, so a
second run copies 0 files. Run:  uv run python -m h2a_exposure.data.stage_raw [--source DIR]
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import stat
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from ..config import Config, default_config_path, load_config
from ..utils.hashing import sha256_file
from ..utils.logs import setup_logging
from .catalog import EXCLUDED_KINDS, classify, parse_snapshot_date

log = logging.getLogger(__name__)

MANIFEST_COLUMNS = [
    "source_path",
    "dest_path",
    "kind",
    "fiscal_or_crop_year",
    "quarter",
    "form",
    "size_bytes",
    "sha256",
    "source_mtime",
    "staged_at",
    "selected",
    "selected_reason",
    "status",
    "flag",
]
LIVE_STATUSES = {"in_place", "copied", "skipped_same"}
SKIP_NAMES = {".gitkeep", "desktop.ini", "Thumbs.db", ".DS_Store"}


@dataclass
class Entry:
    source: Path
    dest: Path | None
    kind: str
    year: int | None
    quarter: str | None
    form: str | None
    token: str | None
    size: int
    mtime: float
    sha: str | None = None
    status: str = ""
    flag: str = ""
    staged_at: str = ""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def rel(path: Path | None) -> str:
    """Repo-relative POSIX path (the manifest is committed: no user paths in it)."""
    if path is None:
        return ""
    try:
        return path.resolve().relative_to(repo_root()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _iter_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file() and p.name not in SKIP_NAMES)


def _load_manifest(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    return pd.DataFrame(columns=MANIFEST_COLUMNS)


def _hash(path: Path, size: int, mtime: float, previous: dict[str, tuple[str, str, str]]) -> str:
    """Reuse the manifest hash when size and mtime are unchanged (verify.py re-hashes all)."""
    prev = previous.get(rel(path))
    if prev and prev[0] == str(size) and prev[1] == _iso(mtime):
        return prev[2]
    return sha256_file(path)


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, UTC).isoformat(timespec="seconds")


def _entry(path: Path, base: Path) -> Entry:
    c = classify(path.relative_to(base))
    st = path.stat()
    return Entry(
        source=path,
        dest=None,
        kind=c.kind,
        year=c.year,
        quarter=c.quarter,
        form=c.form,
        token=c.snapshot_token,
        size=st.st_size,
        mtime=st.st_mtime,
    )


def _destination(e: Entry, config: Config) -> Path | None:
    layout = config.data.layout
    if e.kind in EXCLUDED_KINDS or e.kind == "legacy":
        if e.kind == "legacy":
            parts = e.source.parts
            for i, p in enumerate(parts):
                if p.lower() in {
                    "raw_cache",
                    "preprocessed_h2a",
                    "preprocessed_acreage",
                    "final_merged",
                    "h2a_workers_per_crop",
                }:
                    return config.paths.legacy.joinpath(*parts[i:])
        return None
    sub = layout.get(e.kind)
    if sub is None:
        sub = {"h2a_doc": "h2a"}.get(e.kind)
    if sub is None:
        return None
    return config.paths.raw / sub.format(year=e.year) / e.source.name


def _free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1e9


def _copy(src: Path, dest: Path) -> str:
    """copy2 with one retry (Drive for Desktop may stream online-only files)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in (1, 2):
        try:
            if dest.exists():
                os.chmod(dest, stat.S_IWRITE | stat.S_IREAD)
            shutil.copy2(src, dest)
            return "copied"
        except OSError as exc:
            log.warning("copy failed (attempt %d) %s: %s", attempt, src, exc)
            time.sleep(2)
    return "failed"


def _select(df: pd.DataFrame, config: Config, all_fsa: bool) -> pd.DataFrame:
    """Mark which live file is THE input for each kind/year, and why."""
    df = df.copy()
    df["selected"] = "False"
    df["selected_reason"] = ""
    live = df["status"].isin(LIVE_STATUSES)

    one_per_year = {"h2a_main", "h2a_addendum_b_employment", "h2a_addendum_b_housing"}
    for kind in one_per_year:
        for _year, idx in (
            df[live & (df["kind"] == kind)].groupby("fiscal_or_crop_year").groups.items()
        ):
            ids = list(idx)
            df.loc[ids[0], ["selected", "selected_reason"]] = ["True", "only file for this FY"]
            if len(ids) > 1:
                df.loc[ids, "flag"] = "multiple_files_same_fy_check"
                df.loc[ids[0], "selected_reason"] = "first of several files for this FY (check)"

    for _year, idx in (
        df[live & (df["kind"] == "h2a_addendum_a")].groupby("fiscal_or_crop_year").groups.items()
    ):
        ids = list(idx)
        forms = set(df.loc[ids, "form"])
        if {"old", "new"} <= forms:
            df.loc[ids, ["selected", "selected_reason"]] = [
                "True",
                "FY2025 has two Addendum A forms: both are used by design",
            ]
        else:
            df.loc[ids[0], ["selected", "selected_reason"]] = [
                "True",
                "only Addendum A file for this FY",
            ]

    for kind in ("h2a_record_layout", "nass", "nass_cache", "fsa_doc", "h2a_doc"):
        m = live & (df["kind"] == kind)
        df.loc[m, ["selected", "selected_reason"]] = ["True", "reference/input file"]

    fsa = df[live & (df["kind"] == "fsa_snapshot")].copy()
    for year, grp in fsa.groupby("fiscal_or_crop_year"):
        dated = grp[grp["snapshot_date"] != ""]
        if dated.empty:
            best = grp.sort_values("source_mtime").index[-1]
            reason = "no parsable date in name: latest file modified time (flagged)"
        else:
            best = dated.sort_values("snapshot_date").index[-1]
            reason = f"latest snapshot for crop year {year} (dated {df.loc[best, 'snapshot_date']})"
        df.loc[best, ["selected", "selected_reason"]] = ["True", reason]
        others = [i for i in grp.index if i != best]
        check_year = str(config.fsa.snapshot_check_year)
        for i in others:
            if year == check_year:
                df.loc[i, "selected_reason"] = (
                    "not the final snapshot; kept for the cumulative check"
                )
            elif all_fsa:
                df.loc[i, "selected_reason"] = "not the final snapshot; kept by --all-fsa"
            else:
                df.loc[i, "selected_reason"] = (
                    "not the final snapshot (unused; never stack snapshots)"
                )
    return df


def stage(
    config: Config,
    source: Path | None = None,
    *,
    force: bool = False,
    all_fsa: bool | None = None,
    lock: bool | None = None,
) -> pd.DataFrame:
    """Register data/raw in place, copy anything new from `source`, write the manifest."""
    all_fsa = config.data.all_fsa_snapshots if all_fsa is None else all_fsa
    lock = config.data.make_read_only if lock is None else lock
    raw = config.paths.raw
    raw.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).isoformat(timespec="seconds")

    old = _load_manifest(config.paths.manifest)
    previous = {
        r.dest_path: (r.size_bytes, r.source_mtime, r.sha256)
        for r in old.itertuples()
        if r.sha256 and not force
    }
    first_staged = {r.dest_path: r.staged_at for r in old.itertuples() if r.staged_at}

    entries: list[Entry] = []

    # 1. in place: whatever is already under data/raw
    for path in _iter_files(raw):
        e = _entry(path, raw)
        e.dest = path
        e.sha = _hash(path, e.size, e.mtime, previous)
        known = rel(path) in previous and previous[rel(path)][2] == e.sha
        e.status = "skipped_same" if known else "in_place"
        e.staged_at = first_staged.get(rel(path), now)
        if e.kind in EXCLUDED_KINDS:
            e.flag = f"in data/raw but {EXCLUDED_KINDS[e.kind]}"
        entries.append(e)

    # 2. copy new files from the source root
    source = source or config.data.source_data_root
    if source is not None:
        source = Path(source).resolve()
        if not source.is_dir():
            raise SystemExit(f"source folder cannot be read: {source}")
        if source == raw.resolve() or raw.resolve() in source.parents:
            raise SystemExit("--source must not be data/raw itself")
        candidates = [_entry(p, source) for p in _iter_files(source)]
        by_hash = {e.sha: e for e in entries if e.sha}
        seen_names: dict[str, Entry] = {}
        to_copy = 0
        first_fy = min(config.h2a.fiscal_years)
        for e in candidates:
            e.dest = _destination(e, config)
            if e.kind in EXCLUDED_KINDS:
                e.status, e.flag = "excluded", EXCLUDED_KINDS[e.kind]
                entries.append(e)
                continue
            if e.kind.startswith("h2a") and e.year is not None and e.year < first_fy:
                e.status, e.flag = (
                    "excluded",
                    f"FY{e.year} is before the project window (FY{first_fy}+)",
                )
                entries.append(e)
                continue
            e.sha = sha256_file(e.source)
            twin = seen_names.get(e.source.name)
            if twin is not None and twin.sha == e.sha:
                e.status, e.flag = (
                    "excluded",
                    f"duplicate of {rel(twin.source)} (same name and hash)",
                )
                entries.append(e)
                continue
            if twin is not None:
                e.flag = f"same name as {rel(twin.source)} but different hash: both kept"
                e.dest = e.dest.with_name(f"{e.dest.stem}__dup{e.dest.suffix}") if e.dest else None
            seen_names[e.source.name] = e
            if e.sha in by_hash:
                e.status = "excluded"
                e.flag = f"already staged as {rel(by_hash[e.sha].dest)}"
                entries.append(e)
                continue
            if e.dest is None:
                e.status, e.flag = "excluded", "no destination for this kind"
                entries.append(e)
                continue
            if e.dest.exists() and e.dest.stat().st_size == e.size and sha256_file(e.dest) == e.sha:
                e.status = "skipped_same"
            else:
                e.status = "pending_copy"
                to_copy += e.size
            entries.append(e)

        need_gb = to_copy / 1e9
        free = _free_gb(raw)
        log.info(
            "to copy: %.2f GB; free: %.1f GB (minimum kept free: %.1f GB)",
            need_gb,
            free,
            config.data.min_free_gb,
        )
        if free - need_gb < config.data.min_free_gb:
            raise SystemExit(
                f"not enough disk: need {need_gb:.2f} GB + {config.data.min_free_gb} GB free, have {free:.1f} GB"
            )
        for e in entries:
            if e.status == "pending_copy" and e.dest is not None:
                e.status = _copy(e.source, e.dest)
                e.staged_at = now
                if e.status == "failed":
                    e.flag = (
                        "copy failed twice: mark the Drive folder 'Available offline' or download the "
                        "file into data/raw (browser task) and re-run"
                    )

    # 3. manifest + selection
    rows = []
    for e in entries:
        snap_date, snap_flag = ("", "")
        if e.kind == "fsa_snapshot" and e.token and e.year:
            d, snap_flag = parse_snapshot_date(e.token, e.year)
            snap_date = d.isoformat() if d else ""
        rows.append(
            {
                "source_path": rel(e.source),
                "dest_path": rel(e.dest) if e.status in LIVE_STATUSES else "",
                "kind": e.kind,
                "fiscal_or_crop_year": "" if e.year is None else str(e.year),
                "quarter": e.quarter or "",
                "form": e.form or "",
                "size_bytes": str(e.size),
                "sha256": e.sha or "",
                "source_mtime": _iso(e.mtime),
                "staged_at": e.staged_at if e.status in LIVE_STATUSES else "",
                "status": e.status,
                "flag": "; ".join(
                    f
                    for f in (
                        e.flag,
                        f"snapshot_date:{snap_flag}" if snap_flag not in ("", "ok") else "",
                    )
                    if f
                ),
                "snapshot_date": snap_date,
            }
        )
    df = pd.DataFrame(rows)
    df = _select(df, config, all_fsa)
    snapshot = df[df["kind"] == "fsa_snapshot"][
        [
            "fiscal_or_crop_year",
            "source_path",
            "snapshot_date",
            "flag",
            "selected",
            "selected_reason",
        ]
    ].rename(columns={"fiscal_or_crop_year": "crop_year"})
    manifest = df[MANIFEST_COLUMNS].sort_values(
        ["kind", "fiscal_or_crop_year", "dest_path", "source_path"]
    )
    config.paths.manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(config.paths.manifest, index=False)

    out = config.paths.reports / "discovery"
    out.mkdir(parents=True, exist_ok=True)
    snapshot.sort_values(["crop_year", "snapshot_date"]).to_csv(
        out / "fsa_snapshot_choice.csv", index=False
    )
    (out / "staging_summary.md").write_text(_summary(manifest, raw, config), encoding="utf-8")

    if lock:
        lock_read_only(raw)
    counts = manifest.groupby(["kind", "status"]).size()
    log.info("manifest rows by kind/status:\n%s", counts.to_string())
    n_copied = int((manifest["status"] == "copied").sum())
    log.info("copied %d file(s); manifest: %s", n_copied, config.paths.manifest)
    return manifest


def lock_read_only(root: Path) -> int:
    """Remove write permission from every file under root (undo: see data/README.md)."""
    n = 0
    for p in _iter_files(root):
        mode = p.stat().st_mode
        if mode & stat.S_IWRITE:
            os.chmod(p, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
            n += 1
    log.info("made %d file(s) read-only under %s", n, root)
    return n


def _summary(m: pd.DataFrame, raw: Path, config: Config) -> str:
    live = m[m["status"].isin(LIVE_STATUSES)].copy()
    live["size_mb"] = live["size_bytes"].astype(int) / 1e6
    live["folder"] = live["dest_path"].str.split("/").str[:-1].str.join("/")
    by_folder = live.groupby("folder")["size_mb"].agg(["count", "sum"]).round(1)
    by_kind = m.groupby(["kind", "status"]).size().rename("files").reset_index()
    excluded = m[(m["status"] == "excluded") | (m["flag"].str.startswith("in data/raw but"))]
    failed = m[m["status"] == "failed"]
    lines = [
        "# Staging summary (S0-2)",
        "",
        f"Generated {datetime.now(UTC).isoformat(timespec='seconds')} by `h2a_exposure.data.stage_raw`.",
        "",
        f"* Raw root: `{rel(raw)}` (registered in place; Drive mirror layout kept).",
        f"* Source root for copies: `{config.data.source_data_root or 'none (in-place only)'}`",
        f"* Live files: {len(live)}, total {live['size_mb'].sum() / 1000:.2f} GB.",
        f"* Free disk after staging: {_free_gb(raw):.1f} GB.",
        "",
        "## Size by folder",
        "",
        by_folder.rename(columns={"count": "files", "sum": "MB"}).to_markdown(),
        "",
        "## Files by kind and status",
        "",
        by_kind.to_markdown(index=False),
        "",
        "## Excluded or flagged files",
        "",
        excluded[["source_path", "kind", "status", "flag"]].to_markdown(index=False)
        if len(excluded)
        else "None.",
        "",
        "## Failures",
        "",
        failed[["source_path", "flag"]].to_markdown(index=False) if len(failed) else "None.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument(
        "--source", type=Path, default=None, help="folder to copy new raw files from"
    )
    parser.add_argument("--force", action="store_true", help="re-hash everything / re-copy")
    parser.add_argument("--all-fsa", action="store_true", help="keep every FSA snapshot")
    parser.add_argument("--no-lock", action="store_true", help="do not make data/raw read-only")
    parser.add_argument("--log-level", default=None)
    args = parser.parse_args(argv)
    setup_logging(args.log_level)
    config = load_config(args.config or default_config_path())
    stage(
        config,
        args.source,
        force=args.force,
        all_fsa=args.all_fsa or None,
        lock=False if args.no_lock else None,
    )


if __name__ == "__main__":
    main()
