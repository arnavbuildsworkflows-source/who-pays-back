import json

from who_pays_back.outputs import build


def test_demo_builds_all_outputs_apart_from_real_ones(tmp_path):
    out = build(tmp_path, per_year=1500)
    assert out == tmp_path / "outputs" / "demo"
    for name in ("result.json", "scene2_credit.json", "memo.pdf", "tune.json"):
        assert (out / name).is_file(), name
    scene = json.loads((out / "scene2_credit.json").read_text())
    assert scene["headline"] == json.loads((out / "result.json").read_text())["headline"]
    assert not (tmp_path / "outputs" / "real").exists()
