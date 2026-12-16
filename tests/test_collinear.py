"""SYNTHETIC loans. The generator sets cltv equal to ltv, an exact linear dependence."""
import pandas as pd

from who_pays_back.features import CATEGORICAL, NUMERIC
from who_pays_back.logistic import LogisticPD
from who_pays_back.run import DEMO_COHORTS, ORIG_HEADER, PERF_HEADER, _prepare, run_demo
from who_pays_back.synthetic import CUTOFF, write_synthetic


def development(folder):
    orig, perf = write_synthetic(folder, per_year=500)
    parts, _ = _prepare({
        "orig_path": orig, "perf_path": perf, "orig_header": ORIG_HEADER,
        "perf_header": PERF_HEADER, "orig_map": dict(zip(ORIG_HEADER, ORIG_HEADER)),
        "perf_map": dict(zip(PERF_HEADER, PERF_HEADER)), "cutoff": CUTOFF,
        "cohorts": DEMO_COHORTS})
    return pd.concat([parts["train"], parts["validation"]])


def test_fit_survives_leaving_out_any_loan_and_names_the_dropped_column(tmp_path):
    data = development(tmp_path)
    for loan in data.index[:40]:
        model = LogisticPD(NUMERIC, CATEGORICAL).fit(data.drop(index=loan))
        assert model.dropped == ["cltv"], loan


def test_run_records_the_dropped_columns(tmp_path):
    assert run_demo(tmp_path, per_year=500)["settings"]["logistic_dropped_columns"] == ["cltv"]
