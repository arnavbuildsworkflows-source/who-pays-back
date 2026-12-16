"""All rows here are SYNTHETIC."""
import pytest

from who_pays_back.load import load

ORIG = ["id", "first", "upb"]
PERF = ["id", "period", "dlq", "zb"]
ORIG_MAP = {"loan_id": "id", "first_payment": "first", "original_upb": "upb"}
PERF_MAP = {"loan_id": "id", "period": "period", "delinquency": "dlq", "zero_balance_code": "zb"}


def run(tmp_path, orig, perf):
    (tmp_path / "o.txt").write_text(orig)
    (tmp_path / "p.txt").write_text(perf)
    return load(tmp_path / "o.txt", tmp_path / "p.txt", ORIG, PERF, ORIG_MAP, PERF_MAP)


def test_two_months_are_one_origination_and_text_codes_are_kept(tmp_path):
    orig, perf, counts = run(tmp_path, "A|202001|1000\n", "A|202001|0|\nA|202002|1|01\n")
    assert len(orig) == 1 and len(perf) == 2
    assert perf["zero_balance_code"].tolist() == ["", "01"]
    assert perf["period"].tolist() == [202001, 202002]
    assert counts == {"duplicate_month_loans": 0, "duplicate_origination_loans": 0, "orphan_rows": 0}


def test_duplicates_and_orphans_are_flagged_and_removed(tmp_path):
    orig, perf, counts = run(
        tmp_path,
        "A|202001|1\nB|202001|1\nC|202001|1\nC|202002|1\n",
        "A|202001|0|\nA|202001|3|\nB|202001|0|\nC|202001|0|\nZ|202001|0|\n",
    )
    assert orig["loan_id"].tolist() == ["B"] and perf["loan_id"].tolist() == ["B"]
    assert counts == {"duplicate_month_loans": 1, "duplicate_origination_loans": 1, "orphan_rows": 1}


@pytest.mark.parametrize("orig,perf", [("|202001|1\n", ""), ("A|202013|1\n", ""),
                                       ("A|202001|1\n", "A||0|\n"), ("A|202001|1|x\n", "")])
def test_bad_keys_dates_and_column_counts_raise(tmp_path, orig, perf):
    with pytest.raises(ValueError):
        run(tmp_path, orig, perf or "A|202001|0|\n")
