"""python pipelines/readme_chart.py  (draws docs/calibration.svg from the demo run)"""
import sys
from pathlib import Path

from who_pays_back.app_data import is_synthetic, load_result

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    result = load_result(ROOT / "outputs" / "demo" / "result.json")
    if not is_synthetic(result):
        sys.exit("the README chart is drawn from synthetic results only")
    model = result["models"]["logistic"]
    rows = [r for r in model["buckets"] if r["n"]]
    top = max(r["ci"][1] for r in rows)
    x = lambda v: 60 + 420 * v / top
    y = lambda v: 440 - 400 * v / top
    marks = "".join(
        f'<line x1="{x(r["pd_mean"]):.1f}" x2="{x(r["pd_mean"]):.1f}" y1="{y(r["ci"][0]):.1f}" '
        f'y2="{y(r["ci"][1]):.1f}" stroke="#555"/><circle cx="{x(r["pd_mean"]):.1f}" '
        f'cy="{y(r["default_rate"]):.1f}" r="4" fill="{"#c0392b" if r["verdict"] == "fail" else "#1f5f99"}"/>'
        for r in rows)
    (ROOT / "docs" / "calibration.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="520" height="500" font-family="sans-serif" '
        'font-size="13"><rect width="520" height="500" fill="white"/>'
        f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(top):.1f}" y2="{y(top):.1f}" stroke="#999" '
        f'stroke-dasharray="5"/>{marks}<path d="M60 40V440H480" fill="none" stroke="black"/>'
        '<text x="60" y="22">SYNTHETIC data: observed default rate (95% CI) by PD bucket</text>'
        f'<text x="200" y="478">mean predicted PD (axes 0 to {top:.0%})</text></svg>\n')
