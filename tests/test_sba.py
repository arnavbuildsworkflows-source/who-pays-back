import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from who_pays_back.sample import public_sample
from who_pays_back.sba import (
    CATEGORICAL,
    COLUMNS,
    NUMERIC,
    STUDIES,
    Study,
    cohorts,
    evaluate_study,
    prepare,
    read_loans,
    severity,
    shift_to_rate,
)
from who_pays_back.sba_export import export_sba_scene
from who_pays_back.sba_memo import write_sba_memo


def _row(**changes):
    base = {"GrossApproval": "100000", "SBAGuaranteedApproval": "75000", "ApprovalDate": "2006-05-10",
            "ProcessingMethod": "7a General", "TermInMonths": "84", "NaicsCode": "722511", "FranchiseCode": None,
            "BusinessType": "CORPORATION", "BusinessAge": "Existing, 5 or more years", "LoanStatus": "P I F",
            "ChargeOffDate": None, "GrossChargeOffAmount": "0"}
    return base | changes


def _load(tmp_path, *rows):
    pd.DataFrame(rows)[COLUMNS].to_csv(tmp_path / "FOIA_7a_TEST.csv", index=False)
    return read_loans(tmp_path, ["FOIA_7a_TEST.csv"])


def test_default_is_a_charge_off_up_to_and_including_month_36(tmp_path):
    off = {"LoanStatus": "CHGOFF", "GrossChargeOffAmount": "50000"}
    loans = _load(tmp_path, _row(), _row(**off, ChargeOffDate="2009-05-10"), _row(**off, ChargeOffDate="2009-05-11"),
                  _row(LoanStatus="EXEMPT"), _row(**off), _row(LoanStatus="CANCLD"), _row(LoanStatus="COMMIT"))
    frame, undated = prepare(loans)
    assert frame.defaulted.tolist() == [0, 1, 0, 0]  # never funded and undated loans are left out
    assert undated == 1
    assert frame.sector.iloc[0] == "food_lodging" and frame.guarantee_share.iloc[0] == 0.75


def test_fields_updated_after_approval_are_not_features():
    assert "odd_term" not in NUMERIC + CATEGORICAL
    assert not {"CollateralInd", "RevolverStatus", "SoldSecMrktInd", "JobsSupported"} & set(COLUMNS)


def test_outcomes_must_be_known_before_the_test_window():
    frame = pd.DataFrame({"approved": pd.to_datetime(["2010-05-01"])})
    with pytest.raises(ValueError, match="known before"):
        cohorts(frame, Study("x", ("2010-01", "2010-12"), ("2011-01", "2011-12"), ("2015-02", "2015-12")))
    for study in STUDIES.values():
        cohorts(frame, study)


def test_severity_is_balance_weighted_and_capped():
    frame = pd.DataFrame({"defaulted": [1, 1, 0], "amount": [100.0, 300.0, 50.0], "charged_off": [150.0, 150.0, 0.0]})
    assert severity(frame) == pytest.approx(250 / 400)


def test_shift_reaches_the_rate_and_keeps_the_order():
    scores = pd.Series([0.01, 0.05, 0.2])
    moved = shift_to_rate(scores, 0.3)
    assert moved.mean() == pytest.approx(0.3) and moved.is_monotonic_increasing
    ratio = lambda p: p / (1 - p)
    assert np.ptp(np.log(ratio(moved) / ratio(scores))) == pytest.approx(0, abs=1e-9)


def test_real_rows_still_need_a_public_domain_source():
    rows = pd.DataFrame({"pd": [0.1], "bucket": [1], "defaulted": [0], "vintage": [2006]})
    with pytest.raises(PermissionError):
        public_sample(rows, synthetic=False)
    assert len(public_sample(rows, synthetic=False, public_domain=True)) == 1


def _result(tmp_path):
    rng = np.random.default_rng(1)
    n = 9000
    approved = pd.to_datetime(rng.choice(["2001-03-01", "2002-08-01", "2006-09-01"], n))
    size = rng.normal(5, 0.5, n)
    rate = 1 / (1 + np.exp(3 + 2 * (size - 5) - 1.5 * (approved.year == 2006)))
    bad = (rng.random(n) < rate).astype(int)
    frame = pd.DataFrame({
        "approved": approved, "defaulted": bad, "amount": 10**size, "charged_off": bad * 0.5 * 10**size,
        "log10_amount": size, "guarantee_share": rng.uniform(0.5, 0.9, n), "new_business": rng.integers(0, 2, n) * 1.0,
        "franchise": rng.integers(0, 2, n) * 1.0, "program": rng.choice(["a", "b"], n),
        "business_type": rng.choice(["x", "y"], n), "sector": rng.choice(["r", "s"], n),
        "odd_term": np.where(rng.random(n) < 0.9, bad, 1 - bad) * 1.0})
    return evaluate_study(frame, STUDIES["crisis"], tmp_path, grid=[{"max_depth": 2, "min_leaf": 100}])


def test_study_reports_level_shift_and_leakage(tmp_path):
    result = _result(tmp_path)
    checks = result["checks"]
    assert checks["actual_over_predicted"] > 2  # the level moved
    assert checks["hindsight_shift"]["failed_buckets"] < 4  # and a constant shift repairs most of it
    assert checks["leakage"]["auc_with"] > checks["leakage"]["auc_without"] + 0.1
    assert result["settings"]["lgd_assumed"] == pytest.approx(0.5)


def test_shifted_scores_are_tested_on_the_original_groups_of_loans(tmp_path):
    result = _result(tmp_path)
    shifted = result["checks"]["hindsight_shift"]["buckets"]
    assert [row["n"] for row in shifted] == [row["n"] for row in result["models"]["logistic"]["buckets"]]
    before = [row["pd_mean"] for row in result["models"]["logistic"]["buckets"]]
    assert all(after["pd_mean"] > was for after, was in zip(shifted, before))  # every group's forecast rose


def test_memo_and_app_read_the_study(tmp_path, monkeypatch):
    result = _result(tmp_path)
    path = tmp_path / "result.json"
    path.write_text(json.dumps(result))
    assert write_sba_memo(result, tmp_path / "memo.pdf").read_bytes().count(b"/Type /Page\n") == 2
    monkeypatch.setenv("WHO_PAYS_BACK_RESULT", str(path))
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app" / "streamlit_app.py"), default_timeout=60).run()
    assert not app.exception and not app.error
    assert "public domain" in app.info[0].value and "charged off within 36 months" in app.caption[0].value
    assert app.metric[2].value.endswith("x")


def test_site_scene_validates_and_carries_the_shifted_buckets(tmp_path):
    result = _result(tmp_path)
    scene = json.loads(export_sba_scene(result, tmp_path / "out" / "scene2_credit.json", "abc1234").read_text())
    assert scene["meta"]["schema"] == "scene2_credit/1.1" and scene["study"] == "crisis"
    shifted = scene["checks"]["hindsight_shift"]["buckets"]
    assert [row["b"] for row in shifted] == list(range(1, 11))
    assert sum(row["verdict"] == "fail" for row in shifted) == scene["checks"]["hindsight_shift"]["failed_buckets"]
    assert len(scene["loans"]) <= 2000 and set(scene["loans"][0]) == {"pd", "bucket", "defaulted", "vintage"}
    with pytest.raises(PermissionError):
        export_sba_scene(result | {"rights": None}, tmp_path / "out" / "x.json", "abc1234")
