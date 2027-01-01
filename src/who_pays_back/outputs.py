"""Rebuild result, scene file and memo in one pass; demo and real never share a folder."""
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from riskcore.web import require_private

from who_pays_back.app_data import is_synthetic
from who_pays_back.export import export_scene
from who_pays_back.memo import write_memo
from who_pays_back.run import run, run_demo
from who_pays_back.sba import run_studies
from who_pays_back.sba_export import export_sba_scene
from who_pays_back.sba_memo import write_sba_memo

REPO = Path(__file__).resolve().parents[2]


def _commit() -> str:
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


def _withdraw(paths: list[Path], keep_in: Path | None) -> None:
    """Demo files are rebuilt, so deleted; real ones are moved aside to stay recoverable."""
    present = [path for path in paths if path.exists()]
    if keep_in is None:
        for path in present:
            path.unlink()
    elif present:
        store = keep_in / datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        store.mkdir(parents=True)
        for path in present:
            path.replace(store / path.name)


def build(root: Path, config: str | None = None, per_year: int = 4000) -> Path:
    out = Path(root) / "outputs" / ("real" if config else "demo")
    # Withdraw earlier artifacts first, so a run that stops part-way leaves none behind.
    names = ("result.json", "scene2_credit.json", "memo.pdf", "tune.json")
    if config:
        for name in names:
            require_private(out / name)
    _withdraw([out / name for name in names], out / "previous" if config else None)
    result = run(config, out) if config else run_demo(out, per_year)
    write_memo(result, out / "memo.pdf")
    if is_synthetic(result):
        export_scene(result, out / "scene2_credit.json", _commit())
    return out


def build_sba(root: Path, folder) -> Path:
    """Both SBA studies (calm and crisis test), each with its result and memo."""
    out = Path(root) / "outputs" / "sba"
    for name, result in run_studies(Path(folder), out).items():
        write_sba_memo(result, out / name / "memo.pdf")
        export_sba_scene(result, out / name / "scene2_credit.json", _commit())
    return out
