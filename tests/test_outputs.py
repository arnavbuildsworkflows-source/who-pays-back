import json

import pytest

from who_pays_back import outputs
from who_pays_back.export import PublicationBlocked
from who_pays_back.outputs import build


def test_demo_builds_all_outputs_apart_from_real_ones(tmp_path):
    out = build(tmp_path, per_year=1500)
    assert out == tmp_path / "outputs" / "demo"
    for name in ("result.json", "scene2_credit.json", "memo.pdf", "tune.json"):
        assert (out / name).is_file(), name
    scene = json.loads((out / "scene2_credit.json").read_text())
    assert scene["headline"] == json.loads((out / "result.json").read_text())["headline"]
    assert not (tmp_path / "outputs" / "real").exists()


def test_empty_champion_bucket_keeps_the_memo_and_withholds_the_scene(tmp_path, monkeypatch):
    out = build(tmp_path, per_year=1500)
    result = json.loads((out / "result.json").read_text())
    result["models"]["logistic"]["buckets"][0].update(
        n=0, defaults=0, pd_mean=None, default_rate=None, ci=None, binom_p=None,
        verdict="unavailable")
    monkeypatch.setattr(outputs, "run_demo", lambda *args: result)
    with pytest.raises(PublicationBlocked, match=r"bucket\(s\) 1 empty"):
        build(tmp_path, per_year=1500)
    assert (out / "memo.pdf").is_file() and not (out / "scene2_credit.json").exists()


def test_failed_run_leaves_nothing_from_an_earlier_run(tmp_path, monkeypatch):
    out = build(tmp_path, per_year=1500)

    def broken(folder, per_year):
        raise ValueError("boom")

    monkeypatch.setattr(outputs, "run_demo", broken)
    with pytest.raises(ValueError, match="boom"):
        build(tmp_path, per_year=1500)
    for name in ("result.json", "scene2_credit.json", "memo.pdf", "tune.json"):
        assert not (out / name).exists(), name


def test_failed_real_rerun_keeps_the_previous_outputs_aside(tmp_path):
    real = tmp_path / "outputs" / "real"
    real.mkdir(parents=True)
    names = ("result.json", "memo.pdf", "tune.json")
    for attempt in ("first", "second"):
        for name in names:
            (real / name).write_text(f"{attempt} {name}")
        with pytest.raises(FileNotFoundError):
            build(tmp_path, str(tmp_path / "absent.json"))
        assert not any((real / name).exists() for name in names)  # nothing looks current
    for name in names:
        kept = sorted(p.read_text() for p in (real / "previous").rglob(f"*{name}"))
        assert kept == [f"first {name}", f"second {name}"]
