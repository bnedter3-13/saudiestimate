"""Freeze record, verification and the one-time 2026-Q3 runner (synthetic data only)."""
import hashlib
import json

import pandas as pd
import pytest

import saudiestimate.chrono_experiment as ce
import saudiestimate.chrono_freeze as cf
import saudiestimate.chrono_holdout as ch
import saudiestimate.ingest_v2 as iv2
from conftest import HEADER

DISTRICTS = [("منطقة الرياض", "الرياض", "النرجس", 2000), ("منطقة الرياض", "الرياض", "الملقا", 3000),
             ("منطقة مكة المكرمه", "جده", "الروضة", 1500)]


def raw_csv(path, period, seed):
    start = pd.Period(period.replace("-", ""), freq="Q").start_time
    lines, ref = [HEADER], seed * 10_000
    for region, city, district, level in DISTRICTS:
        for i in range(14):
            ref += 1
            area = 150 + 40 * i
            price = int((level + 7 * i + seed) * area)
            date = (start + pd.Timedelta(days=i)).strftime("%Y/%m/%d")
            lines.append(f'{region},{city},{city}/ {district},{ref},{date},1446/01/01,سكني,1,"{price:,}",{area:.2f}')
    path.write_bytes(b"\xef\xbb\xbf" + ("\r\n".join(lines) + "\r\n").encode("utf-8"))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def env(tmp_path):
    raw, proc, exp = tmp_path / "raw", tmp_path / "processed", tmp_path / "exp"
    for d in (raw, proc, exp):
        d.mkdir()
    expected = {}
    for i, p in enumerate(ce.ALLOWED_PERIODS):
        raw_sha = raw_csv(raw / f"MOJ-Sales-{p}.csv", p, i + 1)
        df = iv2.ingest_csv(raw / f"MOJ-Sales-{p}.csv")
        df.to_parquet(proc / f"{ce.stem(p)}.parquet", index=False)
        (proc / f"{ce.stem(p)}.summary.json").write_text(json.dumps(iv2.build_summary(df, raw / f"MOJ-Sales-{p}.csv", raw_sha, iv2.Thresholds())))
        expected[p] = (raw_sha, hashlib.sha256((proc / f"{ce.stem(p)}.parquet").read_bytes()).hexdigest())
    q3_sha = raw_csv(raw / "MOJ-Sales-2026-Q3.csv", "2026-Q3", 99)
    evidence = tmp_path / "evidence.json"
    evidence.write_text(json.dumps({"quarters": {"2026-Q3": {"official_sha256": q3_sha}}}))
    (exp / "protocol.md").write_text("protocol")
    (exp / "selection.json").write_text(json.dumps({"selected": "area_hierarchical", "decided_before_validation": True,
                                                    "mean_primary_mdape": {"national": 0.7, "hierarchical": 0.3, "area_hierarchical": 0.26}}))
    (exp / "manifest.json").write_text(json.dumps({"protocol_sha256": hashlib.sha256(b"protocol").hexdigest()}))
    (exp / "results.json").write_text("{}")
    pd.DataFrame({"region_key": ["a"], "region_ar": ["منطقة الجوف"], "n": [520], "mdape": [0.731], "median_pct_error": [-0.084]}).to_csv(exp / "validation_by_region.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame({"area_band": ["≥1,600"], "n": [630], "mdape": [0.763], "median_pct_error": [0.6]}).to_csv(exp / "validation_by_area_band.csv", index=False, encoding="utf-8-sig")
    kw = dict(processed_dir=proc, raw_dir=raw, experiment_dir=exp, evidence_path=evidence, expected=expected)
    record, artifacts, models, _ = cf.build_freeze(**kw, frozen_on="2026-11-21")
    freeze_dir, art_dir = tmp_path / "freeze", tmp_path / "artifacts"
    cf.write_freeze(record, artifacts, freeze_dir, art_dir)
    vkw = dict(artifact_dir=art_dir, processed_dir=proc, raw_dir=raw, experiment_dir=exp, evidence_path=evidence, expected=expected)
    return dict(tmp=tmp_path, raw=raw, proc=proc, exp=exp, evidence=evidence, expected=expected, q3_sha=q3_sha,
                freeze_dir=freeze_dir, art_dir=art_dir, record=record, vkw=vkw)


def verify(env):
    return cf.verify_freeze(env["freeze_dir"] / "freeze.json", **env["vkw"])


def run_holdout(env, sha=None, **over):
    kw = dict(raw_dir=env["raw"], freeze_dir=env["freeze_dir"], artifact_dir=env["art_dir"], processed_dir=env["proc"],
              holdout_processed_dir=env["tmp"] / "holdout", experiment_dir=env["exp"], evidence_path=env["evidence"],
              expected=env["expected"], bootstrap_reps=30)
    kw.update(over)
    return ch.run_holdout(sha or env["q3_sha"], **kw)


# ---------------------------------------------------------------- freeze content


def test_freeze_covers_2024q3_to_2026q2_inclusive(env):
    r = env["record"]
    assert r["train_periods"] == list(ce.ALLOWED_PERIODS) and r["train_periods"][-1] == "2026-Q2"
    assert "2026-Q3" not in r["inputs"] and r["holdout_read_during_freeze"] is False
    assert r["training_rows_total"] == sum(i["training_eligible"] for i in r["inputs"].values()) == 8 * 42
    assert all(i["raw_rehashed_and_matched"] for i in r["inputs"].values())
    assert r["selected_model"] == "area_hierarchical" and r["rules"]["baseline_rules"]["min_sales"] == 10
    assert r["rules"]["features"] == list(ce.FEATURES)
    assert set(r["code_sha256"]) >= {"src/saudiestimate/chrono_freeze.py", "src/saudiestimate/chrono_holdout.py", "src/saudiestimate/ingest_v2.py"}
    assert r["known_limitations"]["riyadh_volume"][0]["riyadh_city_sales"] == 28


def test_frozen_artifacts_equal_the_experiment_model(env):
    train = pd.concat([ce.load_quarter(p, env["proc"], env["expected"]) for p in ce.ALLOWED_PERIODS], ignore_index=True)
    m = ce.CANDIDATES["area_hierarchical"].fit(ce.training_view(train))
    assert (env["art_dir"] / "area_hierarchical_district_area.csv").read_bytes() == m.area_table.to_csv(index=False).encode()
    assert (env["art_dir"] / "area_hierarchical_base.csv").read_bytes() == m.base_table.to_csv(index=False).encode()


def test_verify_passes_and_is_repeatable(env):
    saved, models, train = verify(env)
    assert saved["freeze_id"] == cf.FREEZE_ID and set(models) == {"area_hierarchical", "national", "hierarchical"}
    verify(env)


def test_freeze_is_not_overwritten(env):
    with pytest.raises(cf.FreezeError, match="already exists"):
        cf.write_freeze(env["record"], {}, env["freeze_dir"], env["art_dir"])


def test_holdout_cannot_be_a_training_period(env):
    with pytest.raises(cf.FreezeError, match="reserved holdout"):
        cf.build_freeze(env["proc"], env["raw"], env["exp"], env["evidence"], env["expected"], periods=["2025-Q4", "2026-Q3"])


# ---------------------------------------------------------------- tamper detection


def _edit_record(env, fn):
    p = env["freeze_dir"] / "freeze.json"
    r = json.loads(p.read_text())
    fn(r)
    p.write_text(json.dumps(r, ensure_ascii=False))


@pytest.mark.parametrize("tamper", [
    "processed", "raw", "artifact", "rule", "code", "protocol", "threshold", "evidence",
])
def test_any_change_breaks_verification(env, tamper):
    if tamper == "processed":
        (env["proc"] / "moj_sales_2026_q2.parquet").write_bytes(b"changed")
    elif tamper == "raw":
        with open(env["raw"] / "MOJ-Sales-2024-Q3.csv", "ab") as f:
            f.write(b" ")
    elif tamper == "artifact":
        (env["art_dir"] / "area_hierarchical_district_area.csv").write_bytes(b"x")
    elif tamper == "rule":
        _edit_record(env, lambda r: r["rules"]["baseline_rules"].update(min_sales=5))
    elif tamper == "code":
        _edit_record(env, lambda r: r["code_sha256"].update({"src/saudiestimate/chrono_freeze.py": "0" * 64}))
    elif tamper == "protocol":
        (env["exp"] / "protocol.md").write_text("edited")
    elif tamper == "threshold":
        _edit_record(env, lambda r: r["rules"]["ingestion_thresholds"].update(price_floor=1))
    elif tamper == "evidence":
        env["evidence"].write_text(json.dumps({"quarters": {"2026-Q3": {"official_sha256": "0" * 64}}}))
    with pytest.raises(cf.FreezeError):
        verify(env)


# ---------------------------------------------------------------- one-time runner


def test_runner_refuses_before_reading_holdout_when_freeze_is_broken(env, monkeypatch):
    (env["art_dir"] / "area_hierarchical_base.csv").write_bytes(b"x")
    (env["raw"] / "MOJ-Sales-2026-Q3.csv").unlink()  # a read attempt would raise FileNotFoundError
    monkeypatch.setattr(iv2, "ingest_csv", lambda *a, **k: (_ for _ in ()).throw(AssertionError("parsed")))
    with pytest.raises(cf.FreezeError):
        run_holdout(env)
    assert not (env["freeze_dir"] / "holdout-2026-q3.claim.json").exists()


def test_runner_refuses_wrong_expected_hash_before_touching_holdout(env):
    (env["raw"] / "MOJ-Sales-2026-Q3.csv").unlink()
    with pytest.raises(ch.HoldoutSourceError, match="official record"):
        run_holdout(env, sha="0" * 64)
    assert not (env["freeze_dir"] / "holdout-2026-q3.claim.json").exists()


def test_runner_refuses_mismatched_source_without_claiming(env):
    with open(env["raw"] / "MOJ-Sales-2026-Q3.csv", "ab") as f:
        f.write(b" ")
    with pytest.raises(ch.HoldoutSourceError, match="does not match the official"):
        run_holdout(env)
    assert not (env["freeze_dir"] / "holdout-2026-q3.claim.json").exists()
    assert not (env["freeze_dir"] / "holdout-2026-q3.md").exists()


def test_runner_runs_once_and_restores_guard(env):
    r = run_holdout(env)
    assert r["metrics"]["area_hierarchical"]["primary"]["n"] == 42
    assert r["metrics"]["area_hierarchical"]["primary"]["coverage"] == 1.0
    claim = json.loads((env["freeze_dir"] / "holdout-2026-q3.claim.json").read_text())
    assert claim["status"] == "completed" and claim["raw_sha256"] == env["q3_sha"]
    report = (env["freeze_dir"] / "holdout-2026-q3.md").read_text(encoding="utf-8")
    assert "frozen model" in report and "Identical-looking" in report
    assert (env["freeze_dir"] / "holdout-2026-q3" / "by_region.csv").exists()
    assert "2026-Q3" in iv2.V2_RESERVED_HOLDOUTS  # guard restored
    with pytest.raises(iv2.HoldoutError):
        iv2.ingest_csv(env["raw"] / "MOJ-Sales-2026-Q3.csv")
    with pytest.raises(ch.OneTimeError):
        run_holdout(env)
    with pytest.raises(cf.FreezeError, match="never be rebuilt"):
        cf.write_freeze(env["record"], {}, env["freeze_dir"], env["art_dir"])


def test_existing_claim_blocks_runner(env):
    (env["freeze_dir"] / "holdout-2026-q3.claim.json").write_text("{}")
    with pytest.raises(ch.OneTimeError):
        run_holdout(env)


def test_guard_restored_after_failed_parse(env, monkeypatch):
    def fail(*a, **k):
        assert "2026-Q3" not in iv2.V2_RESERVED_HOLDOUTS  # lifted only inside
        raise ValueError("parse failed")
    monkeypatch.setattr(iv2, "ingest_csv", fail)
    with pytest.raises(ValueError):
        run_holdout(env)
    assert "2026-Q3" in iv2.V2_RESERVED_HOLDOUTS
    claim = json.loads((env["freeze_dir"] / "holdout-2026-q3.claim.json").read_text())
    assert claim["status"].startswith("failed")
    with pytest.raises(ch.OneTimeError):
        run_holdout(env)


def test_repository_freeze_matches_current_code():
    """Tripwire: editing frozen code after the freeze fails here (skipped before a freeze exists)."""
    if not cf.FREEZE_JSON.exists():
        pytest.skip("no freeze record yet")
    r = json.loads(cf.FREEZE_JSON.read_text(encoding="utf-8"))
    for path, sha in r["code_sha256"].items():
        assert ce.sha256_file(cf.ROOT / path) == sha, f"{path} changed after the freeze"
    assert r["train_periods"] == list(ce.ALLOWED_PERIODS) and "2026-Q3" not in r["inputs"]
