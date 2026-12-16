"""Rebuild result, scene file and memo in one pass; demo and real never share a folder."""
import subprocess
from pathlib import Path

from riskcore.web import require_private

from who_pays_back.app_data import is_synthetic
from who_pays_back.export import export_scene
from who_pays_back.memo import write_memo
from who_pays_back.run import run, run_demo

REPO = Path(__file__).resolve().parents[2]


def _commit() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


def build(root: Path, config: str | None = None, per_year: int = 4000) -> Path:
    out = Path(root) / "outputs" / ("real" if config else "demo")
    # Clear earlier artifacts first, so a run that stops part-way leaves none behind.
    names = ("result.json", "scene2_credit.json", "memo.pdf", "tune.json")
    if config:
        for name in names:
            require_private(out / name)
    for name in names:
        (out / name).unlink(missing_ok=True)
    result = run(config, out) if config else run_demo(out, per_year)
    write_memo(result, out / "memo.pdf")
    if is_synthetic(result):
        export_scene(result, out / "scene2_credit.json", _commit())
    return out
