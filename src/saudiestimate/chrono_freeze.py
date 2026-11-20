"""Freeze the `area_hierarchical` model selected by the chronological experiment.

The model, features, area bands, fallback rules, cohorts and metrics are the
ones defined in ``chrono_experiment.py`` and its protocol; nothing here
redefines or tunes them. The final fit uses training-eligible sales from
2024-Q3 through 2026-Q2 inclusive.

This module never reads the reserved 2026-Q3 holdout: it loads quarters only
through ``chrono_experiment.load_quarter`` (an explicit allowlist that refuses
2026-Q3) and never lists a directory.

Commands:
    python -m saudiestimate.chrono_freeze build  --raw-dir /path/to/raw   # once
    python -m saudiestimate.chrono_freeze verify                          # any time
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import platform
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow

import saudiestimate.chrono_experiment as ce
from saudiestimate.area_baseline import AREA_BINS, AREA_KEYS
from saudiestimate.baseline import HEADLINE_METRICS, lookup_csv_bytes
from saudiestimate.config import DATA_PROCESSED, REPORTS_DIR, ROOT
from saudiestimate.ingest_v2 import FLAGS, Thresholds

FREEZE_ID = "chrono-area-2024q3-2026q2"
SELECTED_MODEL = "area_hierarchical"
COMPARATORS = ("national", "hierarchical")  # frozen for reporting only, never for selection
TRAIN_PERIODS = ce.ALLOWED_PERIODS  # 2024-Q3 .. 2026-Q2 inclusive
HOLDOUT_PERIOD = ce.RESERVED_HOLDOUT  # 2026-Q3

FREEZE_DIR = REPORTS_DIR / "freezes" / FREEZE_ID
FREEZE_JSON = FREEZE_DIR / "freeze.json"
FREEZE_MD = FREEZE_DIR / "freeze.md"
ARTIFACT_DIR = ROOT / "models" / "frozen" / FREEZE_ID
EXPERIMENT_DIR = ce.OUT_DIR
DEFAULT_RAW_DIR = Path("/Users/bk/saudiestimate/data/raw")
EVIDENCE_PATH = Path(
    "/Users/bk/Documents/Codex/2026-11-18/referenced-chatgpt-conversation-this-is-an/outputs/"
    "official-2026-q2-q3-verification.json"
)
EXPERIMENT_FILES = ("protocol.md", "selection.json", "results.json", "manifest.json",
                    "validation_by_region.csv", "validation_by_area_band.csv")
CODE_FILES = ("arabic.py", "config.py", "ingest_v2.py", "baseline.py", "area_baseline.py",
              "chrono_experiment.py", "chrono_freeze.py", "chrono_holdout.py")
HOLDOUT_OUTPUTS = {
    "report": "holdout-2026-q3.md",
    "results": "holdout-2026-q3.json",
    "claim": "holdout-2026-q3.claim.json",
    "tables": "holdout-2026-q3/",
    "processed": "data/processed/holdout/moj_sales_2026_q3.parquet",
}
# Fields excluded from comparison when re-verifying a freeze (they describe the act, not the content).
VOLATILE_KEYS = ("frozen_on",)


class FreezeError(RuntimeError):
    """The current code, rules, inputs or artifacts differ from the freeze record."""


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --------------------------------------------------------------------------- model


def fit_frozen_models(train: pd.DataFrame) -> dict[str, object]:
    """Fit the selected model and the comparators exactly as the experiment defines them."""
    tv = ce.training_view(train)
    return {name: ce.CANDIDATES[name].fit(tv) for name in (SELECTED_MODEL, *COMPARATORS)}


def artifact_bytes(models: dict[str, object]) -> dict[str, bytes]:
    """Canonical CSV bytes, identical to the experiment's serialisation."""
    sel = models[SELECTED_MODEL]
    out = {
        f"{SELECTED_MODEL}_base.csv": sel.base_table.to_csv(index=False).encode("utf-8"),
        f"{SELECTED_MODEL}_district_area.csv": sel.area_table.to_csv(index=False).encode("utf-8"),
    }
    for name in COMPARATORS:
        out[f"comparator_{name}.csv"] = lookup_csv_bytes(models[name])
    return out


# --------------------------------------------------------------------------- limitations (descriptive only)


def riyadh_volume(data: dict[str, pd.DataFrame]) -> list[dict]:
    rows = []
    for p, d in data.items():
        prim = ce.scope_rows(d, ce.HIER_RULES, "primary")
        rows.append({
            "period": p,
            "primary_sales": int(len(prim)),
            "riyadh_region_sales": int((prim["region_ar"] == "منطقة الرياض").sum()),
            "riyadh_region_share": round(float((prim["region_ar"] == "منطقة الرياض").mean()), 4),
            "riyadh_city_sales": int((prim["city_ar"] == "الرياض").sum()),
        })
    return rows


def experiment_weak_spots(experiment_dir: Path) -> dict:
    """Weak regions and area bands from the experiment's 2026-Q2 validation tables (as published)."""
    reg = pd.read_csv(Path(experiment_dir) / "validation_by_region.csv", encoding="utf-8-sig")
    band = pd.read_csv(Path(experiment_dir) / "validation_by_area_band.csv", encoding="utf-8-sig")
    weak_regions = reg[reg["mdape"] >= 0.45].sort_values("mdape", ascending=False)
    return {
        "source": "reports/experiments/chrono-2024q3-2026q2 (2026-Q2 validation, model fit on 2024-Q3..2026-Q1)",
        "regions_mdape_at_least_45pct": [
            {"region": r.region_ar, "sales": int(r.n), "mdape": float(r.mdape),
             "median_signed_error": float(r.median_pct_error)} for r in weak_regions.itertuples()],
        "area_bands": [
            {"band": b.area_band, "sales": int(b.n), "mdape": float(b.mdape),
             "median_signed_error": float(b.median_pct_error)} for b in band.itertuples()],
    }


# --------------------------------------------------------------------------- build / verify


def build_freeze(
    processed_dir: Path = ce.V2_DIR,
    raw_dir: Path = DEFAULT_RAW_DIR,
    experiment_dir: Path = EXPERIMENT_DIR,
    evidence_path: Path = EVIDENCE_PATH,
    expected: dict[str, tuple[str, str]] = ce.INPUT_SHA256,
    periods: Sequence[str] = TRAIN_PERIODS,
    package_dir: Path = Path(__file__).resolve().parent,
    frozen_on: str | None = None,
) -> tuple[dict, dict[str, bytes], dict[str, object], pd.DataFrame]:
    """Rebuild the complete freeze content from verified inputs. Never touches 2026-Q3."""
    if HOLDOUT_PERIOD in periods:
        raise FreezeError("the reserved holdout cannot be a training period")
    experiment_dir = Path(experiment_dir)
    selection = json.loads((experiment_dir / "selection.json").read_text(encoding="utf-8"))
    if selection.get("selected") != SELECTED_MODEL or not selection.get("decided_before_validation"):
        raise FreezeError(f"experiment selection is {selection.get('selected')!r}, not {SELECTED_MODEL!r}")
    exp_manifest = json.loads((experiment_dir / "manifest.json").read_text(encoding="utf-8"))
    if ce.sha256_file(experiment_dir / "protocol.md") != exp_manifest["protocol_sha256"]:
        raise FreezeError("experiment protocol.md changed after the experiment ran")

    raw_checked = ce.verify_raw(raw_dir, periods=periods, expected=expected)  # explicit names only
    data = {p: ce.load_quarter(p, processed_dir, expected) for p in periods}  # sha checked before parse
    train = pd.concat([data[p] for p in periods], ignore_index=True)
    models = fit_frozen_models(train)
    artifacts = artifact_bytes(models)

    record = {
        "freeze_id": FREEZE_ID,
        "status": "frozen",
        "frozen_on": frozen_on or dt.date.today().isoformat(),
        "selected_model": SELECTED_MODEL,
        "comparators": list(COMPARATORS),
        "train_periods": list(periods),
        "holdout_period": HOLDOUT_PERIOD,
        "holdout_read_during_freeze": False,
        "experiment": {
            "id": ce.EXPERIMENT_ID,
            "selection": selection,
            "files_sha256": {f: ce.sha256_file(experiment_dir / f) for f in EXPERIMENT_FILES},
        },
        "inputs": {
            p: {
                "official_url": ce.OFFICIAL_URLS.get(p),
                "raw_file": f"MOJ-Sales-{p}.csv",
                "raw_sha256": expected[p][0],
                "raw_rehashed_and_matched": raw_checked[p],
                "processed_file": f"data/processed/v2/{ce.stem(p)}.parquet",
                "processed_sha256": expected[p][1],
                "summary_sha256": ce.sha256_file(Path(processed_dir) / f"{ce.stem(p)}.summary.json"),
                **ce.quarter_counts(data[p]),
            }
            for p in periods
        },
        "training_rows_total": int(ce.scope_rows(train, ce.HIER_RULES, "training").shape[0]),
        "raw_dir": str(raw_dir),
        "rules": {
            "model": ce.CANDIDATES[SELECTED_MODEL].description,
            "baseline_rules": json.loads(json.dumps(asdict(ce.HIER_RULES))),
            "area_bins_m2": [b if np.isfinite(b) else "inf" for b in AREA_BINS],
            "area_band_labels": {str(k): v for k, v in ce.BAND_LABELS.items()},
            "area_lookup_keys": list(AREA_KEYS),
            "area_lookup_min_sales": ce.HIER_RULES.min_sales,
            "area_lookup_skips_unknown_district": True,
            "fallback": "district×area band → district → city → region → national (first group with ≥10 training sales)",
            "features": list(ce.FEATURES),
            "training_columns_extra": list(ce.TRAIN_EXTRA),
            "forbidden_quarter_specific_fields": list(ce.QUARTER_SPECIFIC),
            "cohorts": {"training": "is_training_eligible", "primary": "is_evaluation_eligible",
                        "filtered": "is_training_eligible",
                        "scope": "property_count == 1, class residential, price_per_m2 > 0"},
            "ingestion_thresholds": asdict(Thresholds()),
            "flag_policy": [{"flag": n, "excludes_training": tr, "excludes_evaluation": ev} for n, tr, ev, _ in FLAGS],
            "pooling": "training quarters pooled; every sale weighted equally; no time adjustment",
        },
        "artifacts": {name: {"file": f"models/frozen/{FREEZE_ID}/{name}", "sha256": _sha_bytes(b), "bytes": len(b)}
                      for name, b in artifacts.items()},
        "artifact_groups": {
            "district_area": int(len(models[SELECTED_MODEL].area_table)),
            **{f"base_{lv}": int((models[SELECTED_MODEL].base_table["level"] == lv).sum()) for lv in ce.HIER_RULES.levels},
        },
        "code_sha256": {f"src/saudiestimate/{f}": ce.sha256_file(Path(package_dir) / f) for f in CODE_FILES},
        "environment": {"python": platform.python_version(), "pandas": pd.__version__,
                        "numpy": np.__version__, "pyarrow": pyarrow.__version__},
        "holdout_source": {
            "raw_file": f"MOJ-Sales-{HOLDOUT_PERIOD}.csv",
            "official_record": str(evidence_path),
            "official_record_sha256": ce.sha256_file(evidence_path),
            "rule": "the raw file's SHA-256 must equal the official record's value for this quarter AND the "
                    "value given on the command line; checked before the quarter is parsed",
        },
        "evaluation_plan": {
            "cohorts": ["primary (headline)", "filtered (secondary)"],
            "headline_metrics": HEADLINE_METRICS,
            "secondary_metrics": {"within_10pct": "share of estimated sales with |estimate / actual − 1| ≤ 0.10"},
            "breakdowns": ["region", "area band", "fallback level", "city (≥300 primary sales; all in CSV)"],
            "comparators": "national and hierarchical, fit on the same frozen training data; reported, never used to choose",
            "twins": "identical (region, city, district, class, count, price, area) to a training-eligible sale in 2026-Q2 / any training quarter; diagnostic only",
            "bootstrap": {"reps": ce.BOOTSTRAP_REPS, "seed": ce.BOOTSTRAP_SEED,
                          "clusters": "(region, city, district)", "statistics": "MdAPE per model and selected minus each comparator"},
            "outputs": {k: (v if k == "processed" else f"reports/freezes/{FREEZE_ID}/{v}") for k, v in HOLDOUT_OUTPUTS.items()},
            "reporting_rule": "report every metric as observed; no change to the model, rules or cohorts after the holdout is read; the holdout is evaluated once",
        },
        "known_limitations": {
            "riyadh_volume": riyadh_volume(data),
            "experiment_weak_spots": experiment_weak_spots(experiment_dir),
            "statement": "Riyadh primary sales fall sharply across the training period. The cause is unknown and the "
                         "data are not altered. Weak results in some regions and for large plots are documented, "
                         "not corrected.",
        },
    }
    return record, artifacts, models, train


def _diff(a, b, path="") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: present in only one")
            else:
                out += _diff(a[k], b[k], f"{path}.{k}")
        return out
    return [] if a == b else [f"{path}: {str(a)[:80]} != {str(b)[:80]}"]


def verify_freeze(
    freeze_json: Path = FREEZE_JSON,
    artifact_dir: Path = ARTIFACT_DIR,
    processed_dir: Path = ce.V2_DIR,
    raw_dir: Path | None = None,
    experiment_dir: Path = EXPERIMENT_DIR,
    evidence_path: Path | None = None,
    expected: dict[str, tuple[str, str]] = ce.INPUT_SHA256,
    package_dir: Path = Path(__file__).resolve().parent,
) -> tuple[dict, dict[str, object], pd.DataFrame]:
    """Rebuild everything from the inputs and refuse any difference. Never touches 2026-Q3."""
    saved = json.loads(Path(freeze_json).read_text(encoding="utf-8"))
    try:
        current, artifacts, models, train = build_freeze(
            processed_dir, Path(raw_dir or saved["raw_dir"]), experiment_dir,
            Path(evidence_path or saved["holdout_source"]["official_record"]), expected,
            saved["train_periods"], package_dir, frozen_on=saved.get("frozen_on"))
    except (ce.ExperimentError, FreezeError, FileNotFoundError, KeyError) as e:
        raise FreezeError(f"freeze inputs could not be rebuilt: {e}") from e
    strip = lambda r: {k: v for k, v in r.items() if k not in VOLATILE_KEYS}
    problems = _diff(strip(saved), strip(current))
    for name, b in artifacts.items():
        path = Path(artifact_dir) / name
        if not path.is_file() or path.read_bytes() != b:
            problems.append(f"artifact {name} missing or changed")
    if problems:
        raise FreezeError("freeze verification failed:\n- " + "\n- ".join(problems[:40]))
    return saved, models, train


# --------------------------------------------------------------------------- write


def freeze_markdown(r: dict) -> str:
    p = lambda x: f"{x * 100:.1f}%"
    s = lambda x: f"{x * 100:+.1f}%"
    L = [
        f"# Freeze record: `{r['selected_model']}` ({r['freeze_id']})",
        "",
        "Generated by `python -m saudiestimate.chrono_freeze build`; do not edit by hand. The machine-readable record is `freeze.json`.",
        "",
        f"**Status: {r['status'].upper()}** on {r['frozen_on']}. **No {r['holdout_period']} results exist.** "
        f"{r['holdout_period']} was not read, hashed or processed while this freeze was built.",
        "",
        "## What is frozen",
        "",
        f"- **Model:** `{r['selected_model']}`, {r['rules']['model']}. It was selected in experiment `{r['experiment']['id']}` by its pre-registered rule, "
        f"before validation (mean development MdAPE: "
        + ", ".join(f"{k} {p(v)}" for k, v in r["experiment"]["selection"]["mean_primary_mdape"].items()) + ").",
        f"- **Fallback:** {r['rules']['fallback']}. 'Other' (أخرى) districts never use the district or district×area levels.",
        f"- **Area bands (m²):** {', '.join(r['rules']['area_band_labels'].values())}.",
        f"- **Features:** {', '.join('`' + f + '`' for f in r['rules']['features'])}. The target, identifiers, dates, price-derived flags and the 2023-only fields are excluded.",
        f"- **Cohorts:** training = `{r['rules']['cohorts']['training']}`; primary evaluation = `{r['rules']['cohorts']['primary']}` (headline); "
        f"filtered = `{r['rules']['cohorts']['filtered']}`. Scope: {r['rules']['cohorts']['scope']}.",
        f"- **Comparators:** {', '.join(r['comparators'])}. They are fit on the same data and reported, never used for selection.",
        f"- **Lookup groups:** district×area {r['artifact_groups']['district_area']:,}; base "
        + ", ".join(f"{k.removeprefix('base_')} {v:,}" for k, v in r["artifact_groups"].items() if k.startswith("base_")) + ".",
        "",
        "## Training data (2024-Q3 to 2026-Q2 inclusive)",
        "",
        "| Quarter | Source rows | Training-eligible | Primary | Dates | Raw SHA-256 (official) | Processed SHA-256 |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for q, i in r["inputs"].items():
        L.append(f"| {q} | {i['source_rows']:,} | {i['training_eligible']:,} | {i['primary_eval']:,} | {i['date_min']} – {i['date_max']} | "
                 f"`{i['raw_sha256']}` | `{i['processed_sha256']}` |")
    L += ["", f"**Total training rows: {r['training_rows_total']:,}.** Every raw file was re-hashed by explicit name and matched its official value.", "",
          "## Model artifacts (Git-ignored, reproducible)", "", "| File | Bytes | SHA-256 |", "|---|---:|---|"]
    L += [f"| `{a['file']}` | {a['bytes']:,} | `{a['sha256']}` |" for a in r["artifacts"].values()]
    L += ["", "## Code", ""] + [f"- `{k}`: `{v}`" for k, v in r["code_sha256"].items()]
    L += ["", "Environment: " + ", ".join(f"{k} {v}" for k, v in r["environment"].items()) + ".", "",
          "Experiment files: " + ", ".join(f"`{k}` `{v[:12]}…`" for k, v in r["experiment"]["files_sha256"].items()) + ".", "",
          "## Known limitations (documented, not corrected)", "",
          "### Riyadh sales volume (primary cohort, from the frozen training data)", "",
          "| Quarter | Primary sales | Riyadh region | Riyadh share | Riyadh city |", "|---|---:|---:|---:|---:|"]
    for x in r["known_limitations"]["riyadh_volume"]:
        L.append(f"| {x['period']} | {x['primary_sales']:,} | {x['riyadh_region_sales']:,} | {p(x['riyadh_region_share'])} | {x['riyadh_city_sales']:,} |")
    L += ["", "The cause of this decline is **unknown**. It may be a market change, a change in publication, or a change in location labels. "
          "The data have not been altered or reweighted. Training pools all quarters equally, so it is weighted toward the earlier, Riyadh-heavy quarters.", ""]
    w = r["known_limitations"]["experiment_weak_spots"]
    L += [f"### Weak regions and large plots ({w['source']})", "", "| Region (MdAPE ≥ 45%) | Sales | MdAPE | Median signed error |", "|---|---:|---:|---:|"]
    L += [f"| {x['region']} | {x['sales']:,} | {p(x['mdape'])} | {s(x['median_signed_error'])} |" for x in w["regions_mdape_at_least_45pct"]]
    L += ["", "| Area band (m²) | Sales | MdAPE | Median signed error |", "|---|---:|---:|---:|"]
    L += [f"| {x['band']} | {x['sales']:,} | {p(x['mdape'])} | {s(x['median_signed_error'])} |" for x in w["area_bands"]]
    L += ["", "Other limitations carried from the experiment:",
          "- No property features.",
          "- No time adjustment.",
          "- Units (SAR, m²) are assumed, not verified.",
          "- Identical-looking sales repeat across quarters.",
          "- 2026-Q2 was a validation quarter, not an untouched holdout.", "",
          "## Holdout plan (fixed now)", ""]
    e = r["evaluation_plan"]
    L += [f"- Cohorts: {', '.join(e['cohorts'])}.",
          "- Headline metrics: " + "; ".join(f"**{k}** = {v}" for k, v in e["headline_metrics"].items()) + "; secondary: within ±10%.",
          f"- Breakdowns: {', '.join(e['breakdowns'])}. Comparators: {e['comparators']}.",
          f"- Twins: {e['twins']}.",
          f"- Bootstrap: {e['bootstrap']['reps']:,} replicates, seed {e['bootstrap']['seed']}, clusters {e['bootstrap']['clusters']}.",
          f"- Source check: {r['holdout_source']['rule']}. Official record: `{r['holdout_source']['official_record']}` (SHA-256 `{r['holdout_source']['official_record_sha256']}`).",
          "- Outputs: " + ", ".join(f"`{v}`" for v in e["outputs"].values()) + ".",
          f"- Rule: {e['reporting_rule']}.", "",
          "Verify the freeze at any time with `python -m saudiestimate.chrono_freeze verify`. It rebuilds the model from the inputs and refuses any change.", ""]
    return "\n".join(L)


def write_freeze(record: dict, artifacts: dict[str, bytes], freeze_dir: Path = FREEZE_DIR, artifact_dir: Path = ARTIFACT_DIR) -> None:
    freeze_dir, artifact_dir = Path(freeze_dir), Path(artifact_dir)
    if (freeze_dir / HOLDOUT_OUTPUTS["claim"]).exists() or (freeze_dir / HOLDOUT_OUTPUTS["report"]).exists():
        raise FreezeError("the holdout has been claimed or evaluated; this freeze can never be rebuilt")
    if (freeze_dir / "freeze.json").exists():
        raise FreezeError("a freeze record already exists; it is not overwritten")
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for name, b in artifacts.items():
        (artifact_dir / name).write_bytes(b)
    freeze_dir.mkdir(parents=True, exist_ok=True)
    (freeze_dir / "freeze.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (freeze_dir / "freeze.md").write_text(freeze_markdown(record), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="fit and write the freeze (refuses to overwrite)")
    b.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    sub.add_parser("verify", help="rebuild from inputs and refuse any difference")
    args = ap.parse_args(argv)
    if args.cmd == "build":
        record, artifacts, _, _ = build_freeze(raw_dir=args.raw_dir)
        write_freeze(record, artifacts)
        verify_freeze()
        print(f"frozen and verified: {FREEZE_JSON}")
    else:
        saved, _, _ = verify_freeze()
        print(f"freeze verified: {saved['freeze_id']} ({saved['selected_model']}), "
              f"{saved['training_rows_total']:,} training rows, {len(saved['artifacts'])} artifacts")


if __name__ == "__main__":
    main()
