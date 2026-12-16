import json

import pytest

from who_pays_back.run import run, run_demo


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    first, second = tmp_path_factory.mktemp("a"), tmp_path_factory.mktemp("b")
    return [run_demo(folder, per_year=1500) for folder in (first, second)]


def test_two_demo_runs_match_numerically(results):
    a, b = results
    for key in ("models", "counts", "sample", "settings", "inputs"):
        assert a[key] == b[key], key


def test_counts_reconcile_and_output_is_labelled(results):
    result = results[0]
    counts = result["counts"]
    assert sum(counts["excluded"].values()) + counts["labelled"] == counts["loans"]
    assert result["synthetic"] and result["headline"].startswith("SYNTHETIC")
    table = result["models"]["logistic"]["buckets"]
    assert sum(row["n"] for row in table) == counts["cohorts"]["test"]["n"]
    el = result["models"]["logistic"]["el"]
    assert sum(el["by_bucket"]) == pytest.approx(el["total"])
    json.dumps(result, allow_nan=False)


def test_missing_real_inputs_stop_without_fallback(tmp_path):
    config = tmp_path / "c.json"
    config.write_text(json.dumps({"orig_path": "absent.txt", "perf_path": "absent.txt"}))
    with pytest.raises(FileNotFoundError):
        run(config, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_preprocessing_issues_are_reported_per_cohort(results):
    report = results[0]["counts"]["preprocessing"]
    assert set(report) == {"development", "test"}
    assert report["development"] == {"imputed_without_indicator": {}, "unseen_as_reference": {}}
