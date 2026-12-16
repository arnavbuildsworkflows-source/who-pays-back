"""SYNTHETIC rows. A test cohort with one outcome must report, not crash or invent."""
import json

import pytest

from who_pays_back import outputs
from who_pays_back.export import PublicationBlocked
from who_pays_back.memo import _sections
from who_pays_back.outputs import build
from who_pays_back.run import _execute
from who_pays_back.synthetic import CUTOFF, ORIG_HEADER, PERF_HEADER


def one_class(folder, outcome, result):
    """Rewrite every 2017 history so that all, or none, of those loans default."""
    perf = folder / "inputs" / "perf.txt"
    rows, started = [line.split("|") for line in perf.read_text().splitlines()], set()
    for row in rows:
        if not row[0].startswith("SYN2017"):
            continue
        if outcome == "all_default" and row[0] not in started:
            row[2] = "3"
        if outcome == "no_default" and row[2] == "3":
            row[2], row[3] = "0", "01"
        started.add(row[0])
    perf.write_text("".join("|".join(r) + "\n" for r in rows))
    config = {"orig_path": str(folder / "inputs" / "orig.txt"), "perf_path": str(perf),
              "orig_header": ORIG_HEADER, "perf_header": PERF_HEADER,
              "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
              "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)), "cutoff": CUTOFF,
              "cohorts": result["settings"]["cohorts"]}
    return _execute(config, folder, synthetic=True)


@pytest.mark.parametrize("outcome,defaults", [("all_default", None), ("no_default", 0)])
def test_one_class_test_cohort_is_reported_and_leaves_no_scene(
        tmp_path, monkeypatch, outcome, defaults):
    out = build(tmp_path, per_year=1500)
    original = outputs.run_demo

    def rerun(folder, per_year):
        return one_class(folder, outcome, original(folder, per_year))

    monkeypatch.setattr(outputs, "run_demo", rerun)
    with pytest.raises(PublicationBlocked, match="one outcome"):
        build(tmp_path, per_year=1500)
    result = json.loads((out / "result.json").read_text())
    cohort = result["counts"]["cohorts"]["test"]
    assert cohort["defaults"] == (cohort["n"] if defaults is None else defaults)
    for model in result["models"].values():
        assert model["auc"] is None and model["ks"] is None and model["el"]["total"] > 0
    assert "AUC unavailable" in result["headline"]
    assert "AUC unavailable" in _sections(result)["Results"]
    assert (out / "memo.pdf").is_file() and not (out / "scene2_credit.json").exists()
