import json

import pytest

from who_pays_back.export import PublicationBlocked, export_scene
from who_pays_back.run import run_demo


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    folder = tmp_path_factory.mktemp("demo")
    return folder, run_demo(folder, per_year=1500)


def test_export_matches_the_internal_result(demo):
    folder, result = demo
    path = export_scene(result, folder / "scene2_credit.json", commit="abc1234")
    document = json.loads(path.read_text())
    assert document["meta"]["version"] == "demo" and "sample" in document["meta"]["note"].lower()
    for row, source in zip(document["buckets"], result["models"]["logistic"]["buckets"]):
        assert row["default_rate"] == source["defaults"] / source["n"]
    assert document["el"]["total"] == pytest.approx(sum(r["el"] for r in document["el"]["by_bucket"]))
    assert document["metrics"]["challenger_auc"] == result["models"]["tree"]["auc"]
    assert document["metrics"]["train_period"] == "2009-2013"
    assert set(document["loans"][0]) == {"pd", "bucket", "defaulted", "vintage"}


def test_real_results_and_empty_buckets_are_not_exported(demo, tmp_path):
    result = demo[1]
    with pytest.raises(PermissionError):
        export_scene(result | {"synthetic": False}, tmp_path / "x.json", commit="abc1234")
    empty = json.loads(json.dumps(result))
    empty["models"]["logistic"]["buckets"][0].update(n=0, pd_mean=None, default_rate=None,
                                                     ci=None, binom_p=None, verdict="unavailable")
    with pytest.raises(ValueError):
        export_scene(empty, tmp_path / "x.json", commit="abc1234")
    assert not (tmp_path / "x.json").exists()


def test_note_states_the_expected_loss_basis(demo, tmp_path):
    path = export_scene(demo[1], tmp_path / "s.json", commit="abc1234")
    note = json.loads(path.read_text())["meta"]["note"]
    for phrase in ("24-month", "LGD 35%", "original balance"):
        assert phrase in note


def test_refused_export_removes_an_earlier_scene_at_that_path(demo, tmp_path):
    path = export_scene(demo[1], tmp_path / "s.json", commit="abc1234")
    result = json.loads(json.dumps(demo[1]))
    result["models"]["tree"]["auc"] = None
    with pytest.raises(PublicationBlocked, match="one outcome"):
        export_scene(result, path, commit="abc1234")
    assert not path.exists()
