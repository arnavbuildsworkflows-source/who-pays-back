"""Private or unclassified results never reach a committed or served folder."""
import runpy
from pathlib import Path

import pytest

from who_pays_back import app_data, outputs
from who_pays_back.export import export_scene
from who_pays_back.memo import write_memo
from who_pays_back.release import check
from who_pays_back.run import run

CHART = str(Path(__file__).parents[1] / "pipelines" / "readme_chart.py")


@pytest.mark.parametrize("folder", ["web", "docs", "public", "static"])
def test_real_run_and_memo_refuse_public_folders(tmp_path, folder):
    (tmp_path / "o.txt").write_text("x")
    config = tmp_path / "c.json"
    config.write_text(f'{{"orig_path": "{tmp_path}/o.txt", "perf_path": "{tmp_path}/o.txt"}}')
    out = tmp_path / folder / "out"
    with pytest.raises(ValueError, match="public folder"):
        run(config, out)
    with pytest.raises(ValueError, match="public folder"):
        write_memo({"synthetic": False}, out / "memo.pdf")
    assert not out.exists()


def test_real_build_into_a_public_folder_deletes_nothing(tmp_path):
    old = tmp_path / "web" / "outputs" / "real" / "result.json"
    old.parent.mkdir(parents=True)
    old.write_text("{}")
    with pytest.raises(ValueError, match="public folder"):
        outputs.build(tmp_path / "web", "config.json")
    assert old.read_text() == "{}"


@pytest.mark.parametrize("flag", [{}, {"synthetic": False}, {"synthetic": "false"},
                                  {"synthetic": None}])
def test_unclassified_results_are_treated_as_private(tmp_path, monkeypatch, flag):
    result = flag | {"headline": "h"}
    with pytest.raises(PermissionError):
        export_scene(result, tmp_path / "scene.json", "0000000")
    with pytest.raises(RuntimeError, match="not cleared"):
        check(result, "h", dry_run=True)
    monkeypatch.setattr(app_data, "load_result", lambda path: result)
    monkeypatch.setattr(Path, "write_text", lambda *a, **k: pytest.fail("chart written"))
    with pytest.raises(SystemExit, match="synthetic"):
        runpy.run_path(CHART, run_name="__main__")
