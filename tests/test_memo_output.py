import copy

import pytest

from who_pays_back.memo import _page_two, _sections, findings, write_memo
from who_pays_back.run import run_demo


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    return run_demo(tmp_path_factory.mktemp("m"), per_year=1500)


def test_memo_is_two_pages_with_complete_findings(result, tmp_path):
    path = write_memo(result, tmp_path / "memo.pdf")
    assert path.read_bytes().count(b"/Type /Page\n") == 2


def test_findings_come_from_the_result(result):
    champion = result["models"]["logistic"]
    items = findings(result)
    worst = min((r for r in champion["buckets"] if r["n"]), key=lambda r: r["binom_p"])
    assert f"bucket_{worst['b']}" in items[0].test
    assert f"{worst['defaults']} of {worst['n']}" in items[0].number
    assert items[0].verdict == worst["verdict"] and items[0].fix


def test_real_runs_name_their_configured_source(result):
    real = result | {"synthetic": False, "source": "Provider X snapshot"}
    text = _sections(real)["Question and data"]
    assert "Provider X snapshot" in text and "Freddie" not in text


def test_unavailable_cause_matches_what_is_unavailable(result):
    def cause(name):
        changed = copy.deepcopy(result)
        for test in changed["models"]["tree"]["tests"]:
            test["verdict"] = "unavailable" if test["name"] == name else "pass"
        return findings(changed)[-1].cause_or_limitation

    assert "empty" in cause("bucket_1")
    assert "empty" not in cause("auc") and "could not be computed" in cause("auc")


def test_memo_uses_tables_instead_of_raw_dictionaries(result):
    text, second = _sections(result), _page_two(result)
    assert not any("{" in str(body) for body in [*text.values(), *second.values()])
    models = text["Models on the test cohort"]
    assert [row[0] for row in models[1:]] == ["logistic", "tree"]
    cohorts = {row[0]: row for row in text["Cohorts (first payment month)"][1:]}
    assert cohorts["test"][3] == f"{result['counts']['cohorts']['test']['n']:,}"
    pairs = [row[i:i + 2] for row in text["Excluded and set aside"] for i in (0, 2)]
    assert ["rows_after_cutoff", "0"] in pairs
    assert "last covered performance month 202509" in second["Default definition"]
    assert "02, 03, 09" in second["Default definition"]
    assert len(second["Calibration by PD bucket (logistic)"]) == 11


def test_memo_stays_two_pages_with_large_counts(result, tmp_path):
    changed = copy.deepcopy(result)
    changed["counts"]["preprocessing"]["test"] = {
        "imputed_without_indicator": dict.fromkeys(("dti", "ltv", "cltv", "units"), 123456),
        "unseen_as_reference": dict.fromkeys(("purpose", "channel", "occupancy"), 123456)}
    path = write_memo(changed, tmp_path / "memo.pdf")
    assert path.read_bytes().count(b"/Type /Page\n") == 2
