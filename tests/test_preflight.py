"""SYNTHETIC files. The preflight reads, reports what is missing and changes nothing."""
import json
from pathlib import Path

import pytest

from who_pays_back.preflight import preflight
from who_pays_back.run import (
    DEMO_COHORTS,
    ORIG_HEADER,
    PERF_HEADER,
    _execute,
    write_synthetic,
)
from who_pays_back.synthetic import CUTOFF

TEMPLATE = Path(__file__).parents[1] / "config" / "real.template.json"


@pytest.fixture
def setup(tmp_path):
    orig, perf = write_synthetic(tmp_path / "in", per_year=50)
    config = {"orig_path": str(orig), "perf_path": [str(perf)], "orig_header": ORIG_HEADER,
              "perf_header": PERF_HEADER, "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
              "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)), "cutoff": CUTOFF,
              "cohorts": DEMO_COHORTS}

    def check(**changes):
        path = tmp_path / "config.json"
        path.write_text(json.dumps(config | changes))
        return preflight(path)

    return check, config, orig, perf


def snapshot(folder):
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_a_complete_setup_has_no_problems_and_nothing_is_written(setup, tmp_path):
    check, *_ = setup
    check()
    before = snapshot(tmp_path)
    assert check() == []
    assert snapshot(tmp_path) == before


def test_every_missing_item_is_named_together(setup, tmp_path):
    check, config, *_ = setup
    mapping = {k: v for k, v in config["orig_map"].items() if k != "dti"}
    found = "\n".join(check(orig_map=mapping | {"ltv": "nope"}, cutoff="202509",
                            perf_path=[str(tmp_path / "absent.txt")]))
    for text in ("orig_map lacks dti", "nope", "cutoff", "absent.txt"):
        assert text in found


def test_row_problems_are_counted_without_echoing_values(setup, tmp_path):
    check, _, orig, perf = setup
    bad = tmp_path / "bad_perf.txt"
    bad.write_text("SECRETLOAN|2009-01|0|\nSECRETLOAN|200901|Q7|Z9\nSECRETLOAN|200901\n")
    rows = orig.read_text().splitlines()
    cells = rows[0].split("|")
    cells[ORIG_HEADER.index("credit_score")] = "SECRETSCORE"
    orig.write_text("\n".join(["|".join(cells), *rows[1:]]) + "\n")
    found = "\n".join(check(perf_path=[str(perf), str(bad)]))
    for text in ("bad_perf.txt: 1 row(s) with the wrong number of fields, first at line 3",
                 "1 period value(s) not YYYYMM", "1 unrecognised delinquency",
                 "1 unrecognised zero_balance_code", "1 non-numeric credit_score"):
        assert text in found, found
    for value in ("SECRET", "2009-01", "Q7", "Z9"):
        assert value not in found


def test_public_inputs_repeats_and_empty_cohorts_are_problems(setup, tmp_path):
    check, _, orig, perf = setup
    served = tmp_path / "web" / "orig.txt"
    served.parent.mkdir()
    served.write_text(orig.read_text())
    found = "\n".join(check(orig_path=str(served), perf_path=[str(perf), str(perf)],
                            cohorts=DEMO_COHORTS | {"test": [201801, 201812]}))
    for text in ("public folder", "listed twice", "no loans in the test cohort"):
        assert text in found, found


def test_the_committed_template_names_the_fields_and_is_reported_incomplete():
    template = json.loads(TEMPLATE.read_text())
    assert set(template["orig_map"]) == set(ORIG_HEADER)
    assert set(template["perf_map"]) == set(PERF_HEADER)
    found = "\n".join(preflight(TEMPLATE))
    assert "placeholder" in found and "cutoff" in found


@pytest.mark.parametrize("value", ["1_000", "inf", "-Infinity", "nan", "1e999"])
def test_preflight_and_run_reject_the_same_numbers(setup, tmp_path, value):
    check, config, orig, _ = setup
    rows = orig.read_text().splitlines()
    cells = rows[0].split("|")
    cells[ORIG_HEADER.index("credit_score")] = value
    orig.write_text("\n".join(["|".join(cells), *rows[1:]]) + "\n")
    assert "1 non-numeric credit_score" in "\n".join(check())
    with pytest.raises(ValueError, match="credit_score holds non-numeric"):
        _execute(config, tmp_path / "out", synthetic=True)


@pytest.mark.parametrize("value", [None, 5, [None], []])
def test_unusable_input_paths_are_problems_not_crashes(setup, value):
    check, *_ = setup
    assert "orig_path must be a file path" in "\n".join(check(orig_path=value))
