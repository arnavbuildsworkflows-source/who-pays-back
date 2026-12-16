"""Two-page validation memo, written only from the run result."""
from pathlib import Path

from riskcore.report import Finding, Scorecard, TestResult, render_memo
from riskcore.web import require_private

from who_pays_back.app_data import is_synthetic

from who_pays_back.labels import AVAILABILITY_LAG, DEFAULT_DEFINITION


def _cause(flagged: list[dict]) -> str:
    missing = [t["name"] for t in flagged if t["verdict"] == "unavailable"]
    empty = [name for name in missing if name.startswith("bucket_")]
    other = [name for name in missing if name not in empty]
    text = []
    if empty:
        text.append(f"{', '.join(empty)} unavailable because the bucket is empty.")
    if other:
        text.append(f"{', '.join(other)} could not be computed.")
    if len(missing) < len(flagged):
        text.append("Cause of the other exceptions is not established.")
    return " ".join(text)


def _names(tests: list[str]) -> str:
    buckets = [n.removeprefix("bucket_") for n in tests if n.startswith("bucket_")]
    other = [n for n in tests if not n.startswith("bucket_")]
    return ", ".join(other + ([f"bucket{'s' if len(buckets) > 1 else ''} {', '.join(buckets)}"] if buckets else []))


def findings(result: dict) -> list[Finding]:
    champion, challenger = result["models"]["logistic"], result["models"]["tree"]
    rows = [r for r in champion["buckets"] if r["n"]]
    worst = min(rows, key=lambda r: r["binom_p"])
    holm_p = champion["holm_p"][worst["b"] - 1]
    out = [Finding(
        f"bucket_{worst['b']} binomial calibration (logistic)",
        f"{worst['defaults']} of {worst['n']} defaulted ({worst['default_rate']:.2%}) against a "
        f"mean PD of {worst['pd_mean']:.2%}; p={worst['binom_p']:.4f}, Holm p={holm_p:.4f}",
        worst["verdict"],
        "Cause not established. A systematic error here would misstate expected loss for "
        "this bucket.",
        "Check this bucket on a further cohort; recalibrate on development data only.",
    )]
    for name, model in (("logistic", champion), ("tree", challenger)):
        flagged = [t for t in model["tests"] if t["verdict"] != "pass"]
        if not flagged:
            continue
        verdicts = {t["verdict"] for t in flagged}
        verdict = next(v for v in ("fail", "watch", "unavailable") if v in verdicts)
        numbers = "; ".join(  # p-values are in result.json and the calibration table
            f"{v}: {_names([t['name'] for t in flagged if t['verdict'] == v])}"
            for v in ("fail", "watch", "unavailable") if v in verdicts)
        out.append(Finding(
            f"{name} scorecard exceptions", numbers, verdict,
            _cause(flagged),
            "Do not retune on this test set; review on the next out-of-time cohort.",
        ))
    return out


def _show(value, form: str = ".3f") -> str:
    return "unavailable" if value is None else format(value, form)


def _cohorts(counts: dict) -> list[list[str]]:
    rows = [["Cohort", "First month", "Last month", "Loans", "Defaults", "Labels known by",
             "COVID overlap", "Label not yet known"]]
    for name, c in counts["cohorts"].items():
        rows.append([name, str(c["first_month"]), str(c["last_month"]), f"{c['n']:,}",
                     f"{c['defaults']:,}", str(c["latest_label_available"]),
                     f"{c['covid_window']:,}", str(counts["label_not_yet_known"].get(name, "-"))])
    return rows


def _set_aside(counts: dict) -> list[list[str]]:
    values = counts["excluded"] | counts["load"]
    for kind, cells in counts["preprocessing"]["test"].items():
        values[f"test cells {kind}"] = sum(cells.values())  # by column in result.json
    cells = [[name, f"{n:,}"] for name, n in values.items()]
    cells += [["", ""]] * (len(cells) % 2)  # two reasons per row keeps page one short
    return [["Reason", "Count"] * 2] + [a + b for a, b in zip(cells[::2], cells[1::2])]


def _sections(result: dict) -> dict:
    label = "SYNTHETIC data; not evidence about real mortgages." if is_synthetic(result) else \
        f"Data: {result['source']}. Local use only; publication is not cleared."
    models = [["Model", "AUC", "KS", "PSI", "Expected loss (USD)"]] + [
        [name, _show(m["auc"]), _show(m["ks"]), _show(m["psi"], ".4f"),
         f"{m['el']['total']:,.0f}"] for name, m in result["models"].items()]
    return {
        "Question and data": f"Which loans default, and is the PD model right? {label}",
        "Results": result["headline"],
        "Models on the test cohort": models,
        "Cohorts (first payment month)": _cohorts(result["counts"]),
        "Excluded and set aside": _set_aside(result["counts"]),
        "Method and thresholds": "Development is train plus validation. Pass: AUC >= 0.70, all "
        "ten buckets pass an exact binomial test at 5%, PSI < 0.10. Watch: one or two buckets "
        "fail or PSI 0.10-0.25. Fail: AUC < 0.70, three or more buckets fail or PSI > 0.25. "
        "Ratings use unadjusted p-values: each test has a 5% false-alarm rate, so with ten "
        "buckets the chance of at least one false alarm is higher (about 40% if independent). "
        "Holm-adjusted p-values are for information only.",
    }


def _page_two(result: dict) -> dict:
    champion = result["models"]["logistic"]
    rows = [["Bucket", "Loans", "Defaults", "Mean PD", "Observed", "p", "Holm p", "Verdict"]]
    for bucket, holm_p in zip(champion["buckets"], champion["holm_p"]):
        rows.append([str(bucket["b"]), f"{bucket['n']:,}", f"{bucket['defaults']:,}",
                     _show(bucket["pd_mean"], ".2%"), _show(bucket["default_rate"], ".2%"),
                     _show(bucket["binom_p"], ".4f"), _show(holm_p, ".4f"), bucket["verdict"]])
    return {
        "Default definition": f"{DEFAULT_DEFINITION} Month 1 is the first payment month. A loan "
        f"is eligible once month 24 is at or before the last covered performance month "
        f"{result['settings']['cutoff']}; its label is usable {AVAILABILITY_LAG} months after "
        "month 24.",
        "Calibration by PD bucket (logistic)": rows,
        "Assumptions and limitations": f"LGD is assumed at "
        f"{result['settings']['lgd_assumed']:.0%}; exposure is original balance. The binomial "
        "test uses the bucket mean PD and treats defaults as independent. Excluding unknown "
        "outcomes assumes they are uninformative.",
    }


def write_memo(result: dict, path) -> Path:
    if not is_synthetic(result):
        require_private(path)
    cards = [
        Scorecard(name, [TestResult(**t) for t in model["tests"]], model["rating"])
        for name, model in result["models"].items()
    ]
    title = "Validation memo: who-pays-back" + (" (SYNTHETIC)" if is_synthetic(result) else "")
    return render_memo(title, cards, findings(result), _sections(result), path, compact=True,
                       page_two=_page_two(result))
