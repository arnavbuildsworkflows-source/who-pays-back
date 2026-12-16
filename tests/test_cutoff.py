"""SYNTHETIC rows. Rows outside a loan's eligible interval must not change history."""
import shutil

import pytest

from who_pays_back.load import load
from who_pays_back.run import (
    DEMO_COHORTS,
    ORIG_HEADER,
    PERF_HEADER,
    _execute,
    _prepare,
    write_synthetic,
)

CUTOFF = 202509


def config(orig, perf):
    return {"orig_path": str(orig), "perf_path": str(perf), "orig_header": ORIG_HEADER,
            "perf_header": PERF_HEADER, "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
            "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)), "cutoff": CUTOFF,
            "cohorts": DEMO_COHORTS}


def test_late_rows_leave_membership_labels_fit_and_predictions_unchanged(tmp_path):
    orig, perf = write_synthetic(tmp_path / "in", per_year=1500)
    before, _ = _prepare(config(orig, perf))
    first = _execute(config(orig, perf), tmp_path / "a", synthetic=True)
    loan = before["train"].index[0]
    late = shutil.copy(perf, tmp_path / "late.txt")
    with open(late, "a") as handle:
        handle.writelines(f"{loan}|{period}|0|\n{loan}|{period}|9|\n" for period in (202601, 202001))
    after, counts = _prepare(config(orig, late))
    for name in before:
        assert after[name].equals(before[name]), name
    second = _execute(config(orig, late), tmp_path / "b", synthetic=True)
    assert second["models"] == first["models"] and second["sample"] == first["sample"]
    assert second["inputs"]["perf"] != first["inputs"]["perf"]
    assert counts["load"]["rows_after_cutoff"] == 2
    assert counts["load"]["rows_outside_horizon"] == 2
    assert counts["load"]["duplicate_month_loans"] == 0


@pytest.mark.parametrize("period,flagged", [(202001, 1), (202112, 1), (201912, 0), (202201, 0)])
def test_duplicates_are_flagged_only_inside_the_horizon(tmp_path, period, flagged):
    (tmp_path / "o.txt").write_text("A|202001\n")
    (tmp_path / "p.txt").write_text(f"A|{period}|0|\n" * 2)
    orig, _, counts = load(
        tmp_path / "o.txt", tmp_path / "p.txt", ["id", "first"], ["id", "period", "dlq", "zb"],
        {"loan_id": "id", "first_payment": "first"},
        {"loan_id": "id", "period": "period", "delinquency": "dlq", "zero_balance_code": "zb"},
        cutoff=CUTOFF)
    assert counts["duplicate_month_loans"] == flagged and len(orig) == 1 - flagged


def test_later_origination_row_cannot_remove_a_historical_loan(tmp_path):
    orig, perf = write_synthetic(tmp_path / "in", per_year=1500)
    before, _ = _prepare(config(orig, perf))
    loan = before["train"].index[0]
    row = next(r for r in orig.read_text().splitlines() if r.startswith(loan + "|")).split("|")
    row[1] = "202601"
    late = shutil.copy(orig, tmp_path / "late.txt")
    with open(late, "a") as handle:
        handle.write("|".join(row) + "\n")
    after, counts = _prepare(config(late, perf))
    for name in before:
        assert after[name].equals(before[name]), name
    assert counts["load"]["origination_rows_after_cutoff"] == 1
    assert counts["load"]["duplicate_origination_loans"] == 0


def test_mapping_and_cohort_configuration_are_hashed(tmp_path):
    orig, perf = write_synthetic(tmp_path / "in", per_year=1500)
    base = config(orig, perf)
    moved = config(shutil.copy(orig, tmp_path / "o2.txt"), shutil.copy(perf, tmp_path / "p2.txt"))
    cohorts = base | {"cohorts": DEMO_COHORTS | {"test": [201701, 201711]}}
    remapped = base | {"orig_map": base["orig_map"] | {"ltv": "cltv"}}
    hashes = [_execute(c, tmp_path / str(i), synthetic=True)["inputs"]["config"]
              for i, c in enumerate((base, moved, cohorts, remapped))]
    assert len(hashes[0]) == 64 and hashes[0] == hashes[1]
    assert len(set(hashes)) == 3


@pytest.mark.parametrize("period", [201912, 202201, 202601])
def test_duplicates_outside_the_window_are_counted_separately(tmp_path, period):
    (tmp_path / "o.txt").write_text("A|202001\n")
    (tmp_path / "p.txt").write_text(f"A|{period}|0|\n" * 2)
    orig, _, counts = load(
        tmp_path / "o.txt", tmp_path / "p.txt", ["id", "first"], ["id", "period", "dlq", "zb"],
        {"loan_id": "id", "first_payment": "first"},
        {"loan_id": "id", "period": "period", "delinquency": "dlq", "zero_balance_code": "zb"},
        cutoff=CUTOFF)
    assert counts["duplicate_month_loans_outside_window"] == 1 and len(orig) == 1
