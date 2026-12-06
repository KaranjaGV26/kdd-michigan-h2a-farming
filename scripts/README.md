# scripts/

One-off and operational scripts (data pulls, backfills, maintenance). Keep logic in
the package and make scripts thin callers of it; anything used twice belongs in `src/`.
