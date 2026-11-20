"""One-time evaluation of the frozen `area_hierarchical` model on the reserved 2026-Q3 holdout.

Order of operations (each step must pass before the next):
1. Refuse if the holdout report or claim file already exists (one evaluation only).
2. Verify the complete freeze (inputs, rules, code, artifacts) without touching 2026-Q3.
3. Check that the official-record file is the frozen one and that its 2026-Q3
   SHA-256 equals the value given on the command line.
4. Hash the 2026-Q3 raw file; refuse a mismatch (no claim is made, nothing is parsed).
5. Atomically create the claim file. From here on a second run is refused.
6. Parse 2026-Q3 with the unchanged ``ingest_v2`` code (its reserved-quarter
   guard is lifted for this single call only), then score with the frozen
   artifacts and write the pre-defined report.

Usage (later, once):
    python -m saudiestimate.chrono_holdout --expected-sha256 <official 2026-Q3 SHA-256>
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
from pathlib import Path

import pandas as pd

import saudiestimate.chrono_experiment as ce
import saudiestimate.ingest_v2 as iv2
from saudiestimate.area_baseline import area_band
from saudiestimate.baseline import error_metrics
from saudiestimate.chrono_freeze import (
    ARTIFACT_DIR,
    COMPARATORS,
    DEFAULT_RAW_DIR,
    EXPERIMENT_DIR,
    FREEZE_DIR,
    HOLDOUT_OUTPUTS,
    HOLDOUT_PERIOD,
    SELECTED_MODEL,
    FreezeError,
    verify_freeze,
)
from saudiestimate.config import DATA_PROCESSED

MODELS = (SELECTED_MODEL, *COMPARATORS)
HOLDOUT_PROCESSED_DIR = DATA_PROCESSED / "holdout"


class OneTimeError(RuntimeError):
    """The holdout has already been claimed or evaluated."""


class HoldoutSourceError(RuntimeError):
    """The holdout source does not match the frozen official record."""


@contextlib.contextmanager
def _reserved_guard_lifted():
    """Lift ingest_v2's 2026-Q3 block for one parse; always restored."""
    original = iv2.V2_RESERVED_HOLDOUTS
    iv2.V2_RESERVED_HOLDOUTS = frozenset(original - {HOLDOUT_PERIOD})
    try:
        yield
    finally:
        iv2.V2_RESERVED_HOLDOUTS = original


def _write_claim(path: Path, content: dict) -> None:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)  # fails if it exists
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False, indent=2)


def _update_claim(path: Path, **fields) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(fields)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def score_frozen(models: dict[str, object], target: pd.DataFrame) -> dict[str, dict[str, pd.DataFrame]]:
    """Predict both cohorts with the frozen (verified) models; features only."""
    out = {}
    for name in MODELS:
        out[name] = {}
        for cohort in ("primary", "filtered"):
            rows = ce.scope_rows(target, ce.HIER_RULES, cohort)
            pred = ce.CANDIDATES[name].predict(models[name], ce.feature_view(rows))
            res = rows.join(pred[["pred_ppm", "level", "n_train"]])
            res["pct_error"] = res["pred_ppm"] / res["price_per_m2"] - 1
            res["abs_pct_error"] = res["pct_error"].abs()
            out[name][cohort] = res
    return out


def _tables(scored: dict) -> dict[str, pd.DataFrame]:
    add_band = lambda d: d.assign(area_band=area_band(d["area_m2"]).map(ce.BAND_LABELS))
    tables = {}
    for name, by, disp in (("region", "region_key", "region_ar"), ("area_band", "area_band", None),
                           ("level", "level", None), ("city", "city_key", "city_ar")):
        base = ce.breakdown(add_band(scored[SELECTED_MODEL]["primary"]), by, disp)
        if by != "level":
            for m in COMPARATORS:
                c = ce.breakdown(add_band(scored[m]["primary"]), by)[[by, "mdape", "within_20pct", "median_pct_error"]]
                base = base.merge(c.rename(columns={k: f"{m}_{k}" for k in ("mdape", "within_20pct", "median_pct_error")}), on=by, how="left")
        tables[name] = base
    order = {v: k for k, v in ce.BAND_LABELS.items()}
    tables["area_band"] = tables["area_band"].sort_values("area_band", key=lambda s: s.map(order)).reset_index(drop=True)
    return tables


def holdout_report(saved: dict, results: dict, tables: dict[str, pd.DataFrame]) -> str:
    p, s = ce._p, ce._s
    v = results["metrics"]
    L = [f"# Holdout evaluation: frozen `{SELECTED_MODEL}` on {HOLDOUT_PERIOD}", "",
         f"Generated once by `python -m saudiestimate.chrono_holdout`; do not edit by hand. Freeze: `freeze.json` (frozen {saved['frozen_on']}). "
         "The freeze was verified before this quarter was read. Results are reported as observed.", "",
         "## Source", "",
         f"- Raw file SHA-256 `{results['source']['raw_sha256']}` matched the official record and the command-line value.",
         f"- Rows: {results['counts']['source_rows']:,} (blank {results['counts']['blank_rows']}); primary {results['counts']['primary_eval']:,}; "
         f"filtered {results['counts']['filtered_eval']:,}; dates {results['counts']['date_min']} – {results['counts']['date_max']}.",
         f"- Processed SHA-256 `{results['source']['processed_sha256']}`.", "",
         "## Headline results", "", *ce.HEAD]
    for m in MODELS:
        for c in ("primary", "filtered"):
            L.append(ce._row(f"`{m}`{' **(frozen model)**' if m == SELECTED_MODEL else ' (comparator)'}, {c}", v[m][c]))
    b = results["bootstrap"]
    L += ["", f"Cluster bootstrap ({b['groups']:,} districts, {b['reps']:,} replicates, seed {b['seed']}), 95% intervals for primary MdAPE:", ""]
    L += [f"- `{m}`: {p(lo)} – {p(hi)}" for m, (lo, hi) in b["mdape_ci"].items()]
    L += [f"- difference `{k}`: {s(lo)} – {s(hi)}" for k, (lo, hi) in b["diff_ci"].items()]
    for name, label, key, disp, minimum in (("region", "Region", "region_key", "region_ar", 0), ("area_band", "Area (m²)", "area_band", None, 0),
                                            ("city", "City (≥300 sales)", "city_key", "city_ar", 300)):
        t = tables[name][tables[name]["n"] >= minimum]
        L += ["", f"### By {label.split(' (')[0].lower()} (primary, frozen model)", "",
              f"| {label} | Sales | MdAPE | Within ±20% | Median signed error | " + " | ".join(f"{m} MdAPE" for m in COMPARATORS) + " |",
              "|---|---:|---:|---:|---:|" + "---:|" * len(COMPARATORS)]
        for _, x in t.iterrows():
            L.append(f"| {x[disp] if disp else x[key]} | {int(x['n']):,} | {p(x['mdape'])} | {p(x['within_20pct'])} | {s(x['median_pct_error'])} | "
                     + " | ".join(p(x[f'{m}_mdape']) for m in COMPARATORS) + " |")
    L += ["", "### By fallback level (primary, frozen model)", "", "| Level | Sales | MdAPE | Within ±20% | Median signed error |", "|---|---:|---:|---:|---:|"]
    L += [f"| `{x['level']}` | {int(x['n']):,} | {p(x['mdape'])} | {p(x['within_20pct'])} | {s(x['median_pct_error'])} |" for _, x in tables["level"].iterrows()]
    t = results["twins"]
    L += ["", "## Identical-looking sales (diagnostic)", "",
          f"- Reference numbers shared with training: {t['reference_id_overlap_with_training']}.",
          f"- Twins of a 2026-Q2 training sale: {t['twin_prev']:,} ({t['twin_prev'] / max(t['primary_rows'], 1):.1%}); twins of any training sale: {t['twin_any']:,} ({t['twin_any'] / max(t['primary_rows'], 1):.1%}).", "",
          *ce.HEAD, ce._row("Twin of a 2026-Q2 sale", t["twin_prev_metrics"]["twin"]), ce._row("Not a 2026-Q2 twin", t["twin_prev_metrics"]["not_twin"]),
          ce._row("Twin of any training sale", t["twin_any_metrics"]["twin"]), ce._row("Not a twin of any training sale", t["twin_any_metrics"]["not_twin"]), "",
          "## Known limitations (from the freeze)", "",
          "Riyadh's sales volume falls sharply across the training period, for an unknown cause. Some regions and the largest plots were weak in validation. See `freeze.md`.", ""]
    return "\n".join(L)


def run_holdout(
    expected_sha256: str,
    raw_dir: Path = DEFAULT_RAW_DIR,
    freeze_dir: Path = FREEZE_DIR,
    artifact_dir: Path = ARTIFACT_DIR,
    processed_dir: Path = ce.V2_DIR,
    holdout_processed_dir: Path = HOLDOUT_PROCESSED_DIR,
    experiment_dir: Path = EXPERIMENT_DIR,
    evidence_path: Path | None = None,
    expected: dict[str, tuple[str, str]] = ce.INPUT_SHA256,
    package_dir: Path | None = None,
    bootstrap_reps: int = ce.BOOTSTRAP_REPS,
) -> dict:
    freeze_dir = Path(freeze_dir)
    report = freeze_dir / HOLDOUT_OUTPUTS["report"]
    claim = freeze_dir / HOLDOUT_OUTPUTS["claim"]
    # 1. one evaluation only
    if report.exists() or claim.exists():
        raise OneTimeError(f"{HOLDOUT_PERIOD} has already been claimed or evaluated ({claim.name} / {report.name})")
    # 2. full freeze verification; 2026-Q3 is not touched
    kw = {"package_dir": package_dir} if package_dir else {}
    saved, models, train = verify_freeze(freeze_dir / "freeze.json", artifact_dir, processed_dir, raw_dir,
                                         experiment_dir, evidence_path, expected, **kw)
    # 3. official record is the frozen one and agrees with the operator's value
    ev_path = Path(evidence_path or saved["holdout_source"]["official_record"])
    if ce.sha256_file(ev_path) != saved["holdout_source"]["official_record_sha256"]:
        raise HoldoutSourceError("the official-record file changed after the freeze")
    official = json.loads(ev_path.read_text(encoding="utf-8"))["quarters"][HOLDOUT_PERIOD]["official_sha256"]
    if expected_sha256 != official:
        raise HoldoutSourceError("--expected-sha256 does not match the official record")
    # 4. source file check before any parse; no claim on mismatch
    raw_path = Path(raw_dir) / saved["holdout_source"]["raw_file"]
    raw_sha = ce.sha256_file(raw_path)
    if raw_sha != official:
        raise HoldoutSourceError(f"{raw_path.name} SHA-256 {raw_sha} does not match the official {official}")
    # 5. claim
    _write_claim(claim, {"holdout": HOLDOUT_PERIOD, "freeze_id": saved["freeze_id"], "status": "claimed",
                         "claimed_at": dt.datetime.now(dt.timezone.utc).isoformat(), "raw_sha256": raw_sha,
                         "freeze_json_sha256": ce.sha256_file(freeze_dir / "freeze.json")})
    try:
        # 6. parse with the unchanged v2 code
        with _reserved_guard_lifted():
            df = iv2.ingest_csv(raw_path, iv2.Thresholds())
        if ce.sha256_file(raw_path) != official:
            raise HoldoutSourceError("raw file changed while it was being read")
        summary = iv2.build_summary(df, raw_path, raw_sha, iv2.Thresholds())
        out_proc = Path(holdout_processed_dir)
        out_proc.mkdir(parents=True, exist_ok=True)
        proc_path = out_proc / f"{ce.stem(HOLDOUT_PERIOD)}.parquet"
        df.to_parquet(proc_path, index=False)
        (out_proc / f"{ce.stem(HOLDOUT_PERIOD)}.summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        present = [c for c in ce.QUARTER_SPECIFIC if c in df.columns]
        live = ~df["flag_blank_row"]
        lo, hi = ce.quarter_bounds(HOLDOUT_PERIOD)
        d = df.loc[live, "transaction_date"]
        if present or d.isna().any() or d.min() < lo or d.max() > hi:
            raise HoldoutSourceError("holdout file has quarter-specific fields or rows outside the quarter")
        df.insert(0, "period", HOLDOUT_PERIOD)
        ce.assert_chronological(train, df)

        scored = score_frozen(models, df)
        prim = scored[SELECTED_MODEL]["primary"]
        tw = ce.twin_flags(prim, train[train["period"] == saved["train_periods"][-1]], train)
        prim = prim.join(tw)
        twins = {"reference_id_overlap_with_training": int(len(set(df["reference_id"]) & set(train["reference_id"]) - {""})),
                 "primary_rows": int(len(prim))}
        for flag in ("twin_prev", "twin_any"):
            twins[flag] = int(prim[flag].sum())
            twins[f"{flag}_metrics"] = {"twin": error_metrics(prim.loc[prim[flag], "price_per_m2"], prim.loc[prim[flag], "pred_ppm"]),
                                        "not_twin": error_metrics(prim.loc[~prim[flag], "price_per_m2"], prim.loc[~prim[flag], "pred_ppm"])}
        groups = (prim["region_key"] + "|" + prim["city_key"] + "|" + prim["district_key"]).to_numpy()
        ape = {m: scored[m]["primary"].loc[prim.index, "abs_pct_error"].to_numpy() for m in MODELS}
        results = {
            "holdout": HOLDOUT_PERIOD, "freeze_id": saved["freeze_id"], "selected_model": SELECTED_MODEL,
            "source": {"raw_sha256": raw_sha, "processed_sha256": ce.sha256_file(proc_path)},
            "counts": ce.quarter_counts(df),
            "evaluation_exclusions": ce.exclusion_counts(df, "evaluation_exclusion_reasons"),
            "metrics": {m: {c: error_metrics(scored[m][c]["price_per_m2"], scored[m][c]["pred_ppm"]) for c in ("primary", "filtered")} for m in MODELS},
            "twins": twins,
            "bootstrap": ce.cluster_bootstrap(ape, groups, [(SELECTED_MODEL, m) for m in COMPARATORS], reps=bootstrap_reps),
        }
        tables = _tables(scored)
        tdir = freeze_dir / HOLDOUT_OUTPUTS["tables"]
        tdir.mkdir(parents=True, exist_ok=True)
        for name, t in tables.items():
            t.to_csv(tdir / f"by_{name}.csv", index=False, encoding="utf-8-sig", float_format="%.6g")
        (freeze_dir / HOLDOUT_OUTPUTS["results"]).write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        report.write_text(holdout_report(saved, results, tables), encoding="utf-8")
        _update_claim(claim, status="completed", completed_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                      report_sha256=ce.sha256_file(report))
        return results
    except Exception as e:
        _update_claim(claim, status=f"failed: {type(e).__name__}: {e}")
        raise


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--expected-sha256", required=True, help="official 2026-Q3 SHA-256 (must match the frozen official record)")
    ap.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    args = ap.parse_args(argv)
    r = run_holdout(args.expected_sha256, args.raw_dir)
    print(json.dumps({"report": str(FREEZE_DIR / HOLDOUT_OUTPUTS["report"]), "frozen_model": r["metrics"][SELECTED_MODEL]}, indent=2))


if __name__ == "__main__":
    main()
