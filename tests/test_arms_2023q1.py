"""Arms experiment script: synthetic temporary data only (no real file is read)."""
import csv
import hashlib
import io
import json
import os
import re
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from saudiestimate import arms_2023q1 as arms
from saudiestimate import chrono_experiment as ce
from saudiestimate import ingest_v2 as iv
from saudiestimate.baseline import scope_rows

REPO = Path(__file__).resolve().parents[1]
DISTRICTS = ["النرجس", "الملقا"]


# --------------------------------------------------------------------------- synthetic data


def _write(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(header)
        w.writerows(rows)
    return path


def _common_rows(period, n=24, start=1):
    year, q = int(period[:4]), int(period[-1])
    month = 3 * (q - 1) + 1
    rows = []
    for i in range(n):
        district = DISTRICTS[i % 2]
        area = 300 + 10 * i
        price = area * (1000 + 25 * i + (200 if district == "الملقا" else 0))
        rows.append(dict(region="منطقة الرياض", city="الرياض", district=district, ref=str(start + i),
                         date=f"{year}/{month:02d}/{1 + i % 28:02d}", hijri="1444/06/10", cls="سكني",
                         ptype="قطعة أرض", count="1", price=str(price), area=str(area)))
    return rows


def _to_common(r):
    return [r["region"], r["city"], f"{r['city']}/{r['district']}", r["ref"], r["date"], r["hijri"],
            r["cls"], r["count"], r["price"], r["area"]]


def _to_q2q3(r):
    return [r["region"], r["city"], f"{r['city']}/{r['district']}", r["ref"], r["date"], r["hijri"],
            r["cls"], r["ptype"], r["count"], r["price"], r["area"]]


def _q1_rows():
    """2023-Q1: 24 ordinary rows, 12 apartments labeled agricultural (arm a),
    one row at 10,000 SAR (arm b) and 20 rows identical except reference and
    parcel (arm c: a bulk group only without the extra fields)."""
    rows = []
    for r in _common_rows("2023-Q1", 24, start=1):
        y, m, dd = r["date"].split("/")
        rows.append([r["ref"], r["region"], r["city"], f"حي/{r['district']}", "مخطط/1", f"قطعة {r['ref']}",
                     f"{int(m)}/{int(dd)}/{y}", "سكني", "قطعة أرض", "1", r["price"], r["area"], ""])
    for i in range(12):  # a: apartments labeled agricultural
        rows.append([str(100 + i), "منطقة الرياض", "الرياض", "حي/النرجس", "مخطط/2", f"شقة {i}", f"2/{1 + i}/2023",
                     "زراعي", "شقة", "1", str(600000 + 1000 * i), str(150 + i), ""])
    rows.append(["200", "منطقة الرياض", "الرياض", "حي/الملقا", "مخطط/3", "قطعة 1", "3/3/2023",
                 "سكني", "قطعة أرض", "1", "10000", "400", ""])  # b
    for i in range(20):  # c
        rows.append([str(300 + i), "منطقة الرياض", "الرياض", "حي/الملقا", "مخطط/4", f"قطعة {i}", "3/10/2023",
                     "سكني", "قطعة أرض", "1", "500000", "500", ""])
    rows.append([""] * 13)
    return rows


def make_raw(folder: Path, period: str) -> Path:
    if period == "2023-Q1":
        return _write(folder / "MOJ-Sales-2023-Q1.csv", list(iv.Q1_2023_COLUMNS), _q1_rows())
    rows = _common_rows(period)
    if period in ("2023-Q2", "2023-Q3"):
        return _write(folder / f"MOJ-Sales-{period}.csv", list(iv.Q2_Q3_2023_COLUMNS), [_to_q2q3(r) for r in rows])
    return _write(folder / f"MOJ-Sales-{period}.csv", list(iv.SOURCE_COLUMNS), [_to_common(r) for r in rows])


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def synthetic(tmp_path_factory):
    """Synthetic raw CSVs ingested with the frozen ingest_v2, written as an input folder."""
    root = tmp_path_factory.mktemp("synthetic")
    raw_dir, input_dir = root / "raw", root / "input"
    raw_dir.mkdir()
    input_dir.mkdir()
    hashes, frames = {}, {}
    for p in arms.ALLOWED_PERIODS:
        raw = make_raw(raw_dir, p)
        df = iv.ingest_csv(raw)
        frames[p] = df
        out = input_dir / f"{arms.stem(p)}.parquet"
        df.to_parquet(out, index=False)
        (input_dir / f"{arms.stem(p)}.summary.json").write_text(json.dumps({"source_sha256": sha(raw)}), encoding="utf-8")
        hashes[p] = sha(out)
    (input_dir / arms.RAW_FILE).write_bytes((raw_dir / arms.RAW_FILE).read_bytes())
    quarters = {p: arms.load_quarter(input_dir, p) for p in arms.ALLOWED_PERIODS}
    return {"root": root, "input": input_dir, "raw": raw_dir, "hashes": hashes, "quarters": quarters}


@pytest.fixture
def q1(synthetic):
    d = synthetic["quarters"]["2023-Q1"]
    raw = iv.read_raw_rows(synthetic["raw"] / arms.RAW_FILE)
    _s, _f, bulk = arms.raw_and_bulk(raw, d)
    return d, arms.selectors(d, bulk)


def refused_without_io(fn, match):
    """Call ``fn`` with file opening and Parquet parsing disabled; it must refuse."""
    boom = AssertionError("a file was opened")
    with mock.patch("builtins.open", side_effect=boom), mock.patch("io.open", side_effect=boom), \
            mock.patch.object(arms.pd, "read_parquet", side_effect=boom), \
            mock.patch.object(arms, "sha256_file", side_effect=boom):
        with pytest.raises(arms.ArmsError, match=match):
            fn()


def full_names_dir(path: Path) -> Path:
    path.mkdir()
    for name in arms.expected_names():
        (path / name).write_bytes(b"x")
    return path


# --------------------------------------------------------------------------- allow-list


@pytest.mark.parametrize("period", ["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2",
                                    "2026-Q3", "2026-Q4", "2019-Q4"])
def test_allow_list_refuses_other_quarters_before_io(period, tmp_path):
    refused_without_io(lambda: arms.check_period(period), period)
    name = f"moj_sales_{period[:4]}_q{period[-1]}.parquet"
    refused_without_io(lambda: arms.check_path_components(tmp_path / name), period)
    refused_without_io(lambda: arms.load_quarter(tmp_path, period), period)
    # an input folder whose own path names the quarter is refused before it is listed
    refused_without_io(lambda: arms.check_input_dir(tmp_path / f"in_{period}"), period)


@pytest.mark.parametrize("text,quarter", [
    ("Q3-2026", "2026-Q3"), ("q3_2026", "2026-Q3"), ("Q4 2026", "2026-Q4"), ("2026Q3", "2026-Q3"),
    ("2019-Q4", "2019-Q4"), ("Q4-2019", "2019-Q4"), ("1999_q1", "1999-Q1"), ("q2-2025", "2025-Q2"),
])
def test_quarter_names_in_either_order_are_refused_before_io(tmp_path, text, quarter):
    assert arms.quarters_named(f"moj_{text}.parquet") == [quarter]
    refused_without_io(lambda: arms.check_path_components(tmp_path / f"in_{text}" / "x.parquet"), quarter)
    refused_without_io(lambda: arms.check_input_dir(tmp_path / f"in_{text}"), quarter)
    d = full_names_dir(tmp_path / "input")
    (d / f"MOJ-Sales-{text}.csv").write_bytes(b"x")
    refused_without_io(lambda: arms.check_input_dir(d), quarter)


def test_allowed_names_and_dates_are_not_misread_as_quarters():
    assert arms.quarters_named("arms-2023q1-2026-11-27") == ["2023-Q1"]
    assert arms.quarters_named("MOJ-Sales-2023-Q1.csv") == ["2023-Q1"]
    assert arms.quarters_named("pytest-17") == [] and arms.quarters_named("2026-11-27") == []
    arms.check_path_components(arms.OUT_DIR)


def test_input_folder_checked_before_any_code_or_data_file_is_read(synthetic, tmp_path):
    d = full_names_dir(tmp_path / "input")
    (d / "notes.txt").write_bytes(b"x")
    with mock.patch.object(arms, "entry_points", side_effect=AssertionError("code file read first")):
        refused_without_io(lambda: arms.run(d, out_dir=tmp_path / "out", expected_sha=synthetic["hashes"]),
                           "unexpected entries")
    assert not (tmp_path / "out").exists()


def test_allow_list_is_exactly_2020q1_to_2024q4():
    assert arms.TRAIN_PERIODS[0] == "2020-Q1" and arms.TRAIN_PERIODS[-1] == "2023-Q4"
    assert len(arms.TRAIN_PERIODS) == 16 and arms.EVAL_PERIODS == ("2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4")
    assert not {"2025-Q2", "2025-Q3", "2026-Q3", "2026-Q4"} & set(arms.ALLOWED_PERIODS)
    assert {"2026-Q3", "2026-Q4"} <= arms.RESERVED_PERIODS
    assert len(arms.expected_names()) == 41


def test_reserved_name_inside_input_folder_refused_before_open(tmp_path):
    d = full_names_dir(tmp_path / "input")
    (d / "moj_sales_2026_q3.parquet").write_bytes(b"x")
    refused_without_io(lambda: arms.check_input_dir(d), "2026-Q3")


def test_output_folder_naming_a_reserved_quarter_is_refused(synthetic, tmp_path):
    refused_without_io(lambda: arms.run(synthetic["input"], out_dir=tmp_path / "out_2026q4"), "2026-Q4")


# --------------------------------------------------------------------------- input folder


def test_complete_input_folder_passes_names_check(tmp_path):
    d = full_names_dir(tmp_path / "input")
    with mock.patch.object(arms.pd, "read_parquet", side_effect=AssertionError("parsed")):
        assert arms.check_input_dir(d) == d


@pytest.mark.parametrize("extra", ["notes.txt", "moj_sales_2022_q1.parquet.bak", ".DS_Store", "sub"])
def test_unexpected_entry_refused_before_any_file_is_opened(tmp_path, extra):
    d = full_names_dir(tmp_path / "input")
    (d / extra).mkdir() if extra == "sub" else (d / extra).write_bytes(b"x")
    refused_without_io(lambda: arms.check_input_dir(d), "unexpected entries")


def test_missing_file_refused(tmp_path):
    d = full_names_dir(tmp_path / "input")
    (d / arms.RAW_FILE).unlink()
    refused_without_io(lambda: arms.check_input_dir(d), "missing")


def test_allowed_name_that_is_a_symlink_refused_before_open(tmp_path):
    d = full_names_dir(tmp_path / "input")
    outside = tmp_path / "elsewhere.parquet"
    outside.write_bytes(b"x")
    target = d / "moj_sales_2021_q2.parquet"
    target.unlink()
    target.symlink_to(outside)
    refused_without_io(lambda: arms.check_input_dir(d), "symbolic link")


def test_input_folder_that_is_a_symlink_refused(tmp_path):
    real = full_names_dir(tmp_path / "real")
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    refused_without_io(lambda: arms.check_input_dir(link), "real directory")


def test_hash_mismatch_stops_before_parquet_is_parsed(synthetic):
    wrong = dict(synthetic["hashes"], **{"2022-Q4": "0" * 64})
    with mock.patch.object(arms.pd, "read_parquet", side_effect=AssertionError("parsed")):
        with pytest.raises(arms.ArmsError, match="Part 4"):
            arms.verify_inputs(synthetic["input"], wrong)


def test_raw_hash_must_match_2023q1_summary(synthetic, tmp_path):
    d = tmp_path / "input"
    d.mkdir()
    for name in arms.expected_names():
        (d / name).write_bytes((synthetic["input"] / name).read_bytes())
    (d / arms.RAW_FILE).write_bytes((synthetic["input"] / arms.RAW_FILE).read_bytes() + b"\r\n")
    with pytest.raises(arms.ArmsError, match="source_sha256"):
        arms.verify_inputs(d, synthetic["hashes"])


def test_hash_table_equals_part4_table_of_the_record_keeping_report():
    """The check is built from the Part 4 table; no real Parquet file is hashed here."""
    text = (REPO / "reports/diagnostics/record_keeping_2026-11-26_run.md").read_text(encoding="utf-8")
    part4 = text[text.index("## Part 4 checks"):text.index("## Outstanding items")]
    table = {}
    for line in part4.splitlines():
        m = re.match(r"\| (20\d\d-Q[1-4]) \|.*\| ([0-9a-f]{64}) \|$", line)
        if m:
            table[m.group(1)] = m.group(2)
    assert len(table) == 26
    assert arms.EXPECTED_PROCESSED_SHA256 == {p: table[p] for p in arms.ALLOWED_PERIODS}


# --------------------------------------------------------------------------- guards


def test_baseline_guard_passes_on_ingested_data(synthetic):
    assert set(arms.baseline_guard(synthetic["quarters"]).values()) == {0}


def test_baseline_guard_stops_on_mismatch(synthetic):
    quarters = dict(synthetic["quarters"])
    bad = quarters["2021-Q3"].copy()
    bad.loc[bad.index[0], "is_training_eligible"] = not bad.loc[bad.index[0], "is_training_eligible"]
    quarters["2021-Q3"] = bad
    with pytest.raises(arms.ArmsError, match="baseline guard"):
        arms.baseline_guard(quarters)


def test_evaluation_guard_stops_on_a_different_set(synthetic):
    q = synthetic["quarters"]
    target = pd.concat([q[p] for p in arms.EVAL_PERIODS], ignore_index=True)
    ev = arms.evaluation_rows(q)
    assert len(arms.evaluation_guard({"A": ev, "a": ev}, target)) == len(ev)
    with pytest.raises(arms.ArmsError, match="evaluation-row guard"):
        arms.evaluation_guard({"A": ev, "a": ev.iloc[1:]}, target)


def test_evaluation_guard_stops_when_a_row_is_outside_primary_scope(synthetic):
    q = synthetic["quarters"]
    target = pd.concat([q[p] for p in arms.EVAL_PERIODS], ignore_index=True)
    target.loc[target.index[0], "property_count"] = 2  # still marked evaluation-eligible
    ev = target.loc[target["is_evaluation_eligible"]]
    with pytest.raises(arms.ArmsError, match="scope_rows"):
        arms.evaluation_guard({"A": ev, "b": ev}, target)


def test_missing_prediction_invalidates_all_arms(synthetic):
    q = synthetic["quarters"]
    ev = arms.evaluation_rows(q).copy()
    train = arms.build_training(q, q["2023-Q1"])
    blind = ce.Candidate("blind", "returns no prediction", arms.ESTIMATOR.fit,
                         lambda m, x: pd.DataFrame({"pred_ppm": np.nan}, index=x.index))
    with mock.patch.object(arms, "ESTIMATOR", blind):
        with pytest.raises(arms.ArmsError, match="no prediction"):
            arms.fit_and_predict(train, ev)


def test_raw_alignment_and_repeat_size_checks_stop(synthetic):
    d = synthetic["quarters"]["2023-Q1"]
    raw = iv.read_raw_rows(synthetic["raw"] / arms.RAW_FILE)
    with pytest.raises(arms.ArmsError, match="alignment"):
        arms.raw_and_bulk(raw.iloc[1:], d)
    shifted = raw.copy()
    shifted["source_line"] = shifted["source_line"] + 1
    with pytest.raises(arms.ArmsError, match="alignment"):
        arms.raw_and_bulk(shifted, d)
    bad = d.copy()
    bad.loc[bad.index[0], "repeat_group_size"] = 99
    with pytest.raises(arms.ArmsError, match="repeat_group_size"):
        arms.raw_and_bulk(raw, bad)


# --------------------------------------------------------------------------- arms


def test_selectors_pick_the_synthetic_rows(q1):
    d, sel = q1
    assert int(sel["a"].sum()) == 12
    assert int(sel["b"].sum()) == 1
    assert int(sel["c"].sum()) == 20
    assert not d.loc[sel["c"], "flag_bulk_cluster"].any()  # with the extra fields the group is not bulk


@pytest.mark.parametrize("arm", arms.ARMS)
def test_each_arm_changes_only_2023q1_rows(synthetic, q1, arm):
    d, sel = q1
    q = synthetic["quarters"]
    base = arms.build_training(q, q["2023-Q1"])
    train = arms.build_training(q, arms.apply_arm(d, arm, sel)[0])
    assert train.shape == base.shape and train.index.equals(base.index)
    diff = (train != base) & ~(train.isna() & base.isna())
    changed_rows = diff.any(axis=1)
    assert set(train.loc[changed_rows, "period"]) <= {"2023-Q1"}
    assert set(diff.columns[diff.any()]) <= {"is_training_eligible", "training_exclusion_reasons", "property_class"}
    if arm == "A":
        assert not changed_rows.any()


def test_arm_changes_match_their_selectors(q1):
    d, sel = q1
    stored = d["is_training_eligible"]
    assert arms.changed_rows(d, arms.apply_arm(d, "a", sel)[0]).eq(sel["a"] & ~stored).all()
    assert arms.changed_rows(d, arms.apply_arm(d, "b", sel)[0]).eq(sel["b"] & stored).all()
    assert arms.changed_rows(d, arms.apply_arm(d, "c", sel)[0]).eq(sel["c"] & stored).all()
    assert int(arms.changed_rows(d, arms.apply_arm(d, "abc", sel)[0]).sum()) == 12 + 1 + 20


def test_arm_a_needs_both_changes(q1):
    d, sel = q1
    a = sel["a"]
    # (i) scope override alone: eligible, but the class filter keeps them out of the estimator
    only_scope = d.copy()
    only_scope["is_training_eligible"] = arms.eligible(d, scope_override=a)
    assert only_scope.loc[a, "is_training_eligible"].all()
    assert not a[scope_rows(only_scope, ce.HIER_RULES, "training").index].any()
    # (ii) class change alone: eligibility is computed on property_class_ar, so nothing changes
    only_class = d.copy()
    only_class.loc[a, "property_class"] = "residential"
    assert arms.eligible(only_class).eq(d["is_training_eligible"]).all()
    assert not a[scope_rows(only_class, ce.HIER_RULES, "training").index].any()
    # both: the rows enter scope_rows(..., "training")
    both = arms.apply_arm(d, "a", sel)[0]
    entered = scope_rows(both, ce.HIER_RULES, "training").index
    assert a[entered].sum() == a.sum() == 12


def test_amendment2_checks(q1):
    d, sel = q1
    arm_a = arms.apply_arm(d, "a", sel)[0]
    rec = arms.amendment2_checks(d, arm_a, expected=12)
    assert rec["changed"] == 12 and rec["entered_training_scope"] == 12 and rec["not_entered"] == 0
    with pytest.raises(arms.ArmsError, match=r"check \(i\)"):
        arms.amendment2_checks(d, arm_a, expected=5389)


def test_amendment2_breakdown_names_the_excluding_condition(q1):
    d, sel = q1
    arm_a = arms.apply_arm(d, "a", sel)[0]
    rows = arm_a.index[sel["a"]]
    arm_a.loc[rows[0], "property_count"] = 2
    arm_a.loc[rows[1], "price_per_m2"] = np.nan
    rec = arms.amendment2_checks(d, arm_a, expected=12)
    assert rec["entered_training_scope"] == 10
    assert rec["not_entered_by_condition"]["property_count != 1"] == 1
    assert rec["not_entered_by_condition"]["price_per_m2 missing or non-positive"] == 1


def test_unknown_arm_refused(q1):
    d, sel = q1
    for arm in ("", "x", "aa", "abcd"):
        with pytest.raises(arms.ArmsError):
            arms.apply_arm(d, arm, sel)


def test_entry_point_is_quoted_with_file_and_line():
    assert arms.entry_points() == arms.ENTRY_POINT_EXPECTED
    assert arms.ESTIMATOR is ce.CANDIDATES["area_hierarchical"]


# --------------------------------------------------------------------------- decisions (amendment 1, items 7, 8, 10)

BIG = 500


@pytest.mark.parametrize("ci,n,expected", [
    ({"full": (0.51, 2.0), "affected": (0.0, 1.0)}, BIG, "rejected"),      # harm on full
    ({"full": (0.50, 2.0), "affected": (0.0, 1.0)}, BIG, "applied"),       # boundary: not > 0.5
    ({"full": (-1.0, 0.4), "affected": (1.51, 3.0)}, BIG, "rejected"),     # harm on affected
    ({"full": (-1.0, 0.4), "affected": (1.50, 3.0)}, BIG, "applied"),      # boundary: not > 1.5
    ({"full": (-1.0, 0.4), "affected": (1.51, 3.0)}, 29, "applied"),       # < 30 rows: affected ignored
    ({"full": (-3.0, -2.0), "affected": (-5.0, -4.0)}, BIG, "applied"),    # improvement is irrelevant
])
@pytest.mark.parametrize("correction", ["a", "c"])
def test_decide_a_and_c_harm_guard(correction, ci, n, expected):
    assert arms.decide(correction, ci, n) == expected


@pytest.mark.parametrize("ci,n,expected", [
    ({"full": (-2.0, -0.51), "affected": (-1.0, 1.0)}, BIG, "applied"),     # improvement on full
    ({"full": (-2.0, -0.50), "affected": (-1.0, 1.0)}, BIG, "not applied"), # boundary: not < -0.5
    ({"full": (-1.0, 0.2), "affected": (-3.0, -1.51)}, BIG, "applied"),     # improvement on affected
    ({"full": (-1.0, 0.2), "affected": (-3.0, -1.50)}, BIG, "not applied"), # boundary
    ({"full": (-1.0, 0.2), "affected": (-3.0, -1.51)}, 29, "not applied"),  # < 30 rows: full only
    ({"full": (-2.0, -0.6), "affected": (1.6, 3.0)}, BIG, "not applied"),   # improvement + harm elsewhere
    ({"full": (0.6, 1.0), "affected": (-3.0, -2.0)}, BIG, "not applied"),   # harm on full
    ({"full": (-0.4, 0.4), "affected": (-1.0, 1.0)}, BIG, "not applied"),   # no evidence: default
])
def test_decide_b_needs_improvement_and_no_harm(ci, n, expected):
    assert arms.decide("b", ci, n) == expected


def test_abc_is_not_decided_and_final_configuration():
    with pytest.raises(arms.ArmsError):
        arms.decide("abc", {"full": (0, 0)}, BIG)
    assert arms.final_arm({"a": "applied", "b": "not applied", "c": "applied"}) == "ac"
    assert arms.final_arm({"a": "rejected", "b": "not applied", "c": "rejected"}) == "A"
    assert arms.final_arm({"a": "applied", "b": "applied", "c": "applied"}) == "abc"


def test_affected_sample_below_30_uses_full_only():
    assert arms.decision_samples(29) == ("full",)
    assert arms.decision_samples(30) == ("full", "affected")


def test_percentile_ci_on_hand_made_distribution():
    d = np.arange(1, 1001, dtype=float) / 100  # 0.01 .. 10.00
    lo, hi = arms.percentile_ci(d)
    assert lo == pytest.approx(np.percentile(d, 2.5)) and hi == pytest.approx(np.percentile(d, 97.5))


# --------------------------------------------------------------------------- bootstrap


def _toy(n=300, k=25, seed=0):
    rng = np.random.default_rng(seed)
    clusters = rng.integers(0, k, n).astype(str)
    base = rng.uniform(0, 0.6, n)
    arm = base + rng.normal(0, 0.05, n).clip(-0.1, 0.1)
    return arm, base, clusters


def test_bootstrap_is_reproducible_for_fixed_seeds():
    arm, base, clusters = _toy()
    one = arms.bootstrap_d(arm, base, clusters, reps=200)
    two = arms.bootstrap_d(arm, base, clusters, reps=200)
    assert len(one) == 3 * 200
    np.testing.assert_array_equal(one, two)
    other = arms.bootstrap_d(arm, base, clusters, seeds=(1, 2, 3), reps=200)
    assert not np.array_equal(one, other)


def test_bootstrap_pools_three_seeds_in_order():
    arm, base, clusters = _toy()
    pooled = arms.bootstrap_d(arm, base, clusters, reps=50)
    parts = [arms.bootstrap_d(arm, base, clusters, seeds=(s,), reps=50) for s in arms.BOOTSTRAP_SEEDS]
    np.testing.assert_array_equal(pooled, np.concatenate(parts))


def test_bootstrap_resamples_whole_districts_and_shares_rows():
    arm, base, clusters = _toy()
    assert np.all(arms.bootstrap_d(base, base, clusters, reps=100) == 0)  # same rows for both medians
    # one replicate by hand: seed 20261124, first draw of districts
    codes, _ = pd.factorize(pd.Series(clusters))
    order = np.argsort(codes, kind="stable")
    parts = np.split(order, np.cumsum(np.bincount(codes))[:-1])
    pick = np.random.default_rng(arms.BOOTSTRAP_SEEDS[0]).integers(0, len(parts), len(parts))
    idx = np.concatenate([parts[g] for g in pick])
    first = (np.median(arm[idx]) - np.median(base[idx])) * 100
    assert arms.bootstrap_d(arm, base, clusters, seeds=arms.BOOTSTRAP_SEEDS[:1], reps=1)[0] == pytest.approx(first)


def test_bootstrap_defaults_are_the_registered_settings():
    assert arms.BOOTSTRAP_SEEDS == (20261124, 20261125, 20261126) and arms.BOOTSTRAP_REPS == 2000
    assert (arms.THRESHOLD_FULL_PP, arms.THRESHOLD_AFFECTED_PP, arms.MIN_AFFECTED_ROWS) == (0.5, 1.5, 30)


# --------------------------------------------------------------------------- end to end (synthetic)


def test_run_end_to_end_on_synthetic_folder(synthetic, tmp_path):
    out = tmp_path / "report"
    r = arms.run(synthetic["input"], out_dir=out, expected_sha=synthetic["hashes"], expected_a_changed=12, reps=20)
    assert r["amendment2_checks"]["changed"] == 12
    assert set(r["decisions"]) == {"a", "b", "c"}
    assert r["arms"]["a"]["changed_2023q1_rows"] == 12 and r["arms"]["c"]["changed_2023q1_rows"] == 20
    assert sorted(p.name for p in out.iterdir()) == ["report.md", "results.json"]
    md = (out / "report.md").read_text(encoding="utf-8")
    assert "## Unexpected" in md
    assert "| MdAPE affected, arm (%) | MdAPE affected, A (%) |" in md
    for arm in ("a", "b", "c", "abc"):
        a = r["arms"][arm]
        row = next(line for line in md.splitlines() if line.startswith(f"| {arm} |"))
        assert f"| {a['affected_n']} | {a['mdape_affected'] * 100:.2f} | {a['mdape_A_affected'] * 100:.2f} |" in row
    with pytest.raises(arms.ArmsError, match="never overwrites"):
        arms.run(synthetic["input"], out_dir=out, expected_sha=synthetic["hashes"], expected_a_changed=12, reps=20)


def test_run_stops_on_amendment2_count_before_metrics(synthetic, tmp_path):
    out = tmp_path / "report"
    with mock.patch.object(arms, "fit_and_predict", side_effect=AssertionError("metrics computed")):
        with pytest.raises(arms.ArmsError, match=r"check \(i\)"):
            arms.run(synthetic["input"], out_dir=out, expected_sha=synthetic["hashes"], reps=20)
    assert not out.exists()


def test_default_out_dir_and_cli_take_only_input_dir():
    assert arms.OUT_DIR.relative_to(arms.REPORTS_DIR).as_posix() == "experiments/arms-2023q1-2026-11-27"
    with pytest.raises(SystemExit):
        arms.main(["--input-dir", "x", "--out-dir", "y"])
