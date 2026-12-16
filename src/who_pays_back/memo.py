"""Two-page validation memo, written only from the run result."""
from pathlib import Path

from riskcore.report import Finding, Scorecard, TestResult, render_memo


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
        numbers = "; ".join(
            f"{t['name']} {t['verdict']}" + (f" (p={t['p_value']:.3g})" if t["p_value"] is not None
                                             else "") for t in flagged)
        out.append(Finding(
            f"{name} scorecard exceptions", numbers, verdict,
            _cause(flagged),
            "Do not retune on this test set; review on the next out-of-time cohort.",
        ))
    return out


def _sections(result: dict) -> dict[str, str]:
    champion, tree = result["models"]["logistic"], result["models"]["tree"]
    cohorts, counts = result["settings"]["cohorts"], result["counts"]
    label = "SYNTHETIC data; not evidence about real mortgages." if result["synthetic"] else \
        f"Data: {result['source']}. Local use only; publication is not cleared."
    calibration = "; ".join(
        f"{r['b']}: {r['pd_mean']:.1%}/{r['default_rate']:.1%} {r['verdict']}" if r["n"]
        else f"{r['b']}: empty" for r in champion["buckets"])
    show = lambda v: "unavailable" if v is None else f"{v:.3f}"
    metrics = "; ".join(
        f"{n}: AUC {show(m['auc'])}, KS {show(m['ks'])}, PSI {m['psi']:.4f}, EL USD "
        f"{m['el']['total']:,.0f}" for n, m in (("logistic", champion), ("tree", tree)))
    return {
        "Question and data": f"Which loans default, and is the PD model right? {label} Default is "
        "90+ days past due, or a credit-event payoff code, within 24 months.",
        "Cohorts (first payment month)": f"Development {cohorts['train'][0]}-"
        f"{cohorts['validation'][1]} (train and validation), test {cohorts['test'][0]}-"
        f"{cohorts['test'][1]}, {counts['cohorts']['test']['n']:,} loans, "
        f"{counts['cohorts']['test']['defaults']:,} defaults, {counts['cohorts']['test']['covid_window']:,} overlapping COVID forbearance. "
        f"Excluded: {counts['excluded']}. Test-cohort cells filled or coded without a "
        f"training precedent: {counts['preprocessing']['test']}.",
        "Results": result["headline"] + " " + metrics,
        "Logistic buckets (mean PD / observed)": calibration,
        "Method and thresholds": "Pass: AUC >= 0.70, all ten buckets pass an exact binomial test "
        "at 5%, PSI < 0.10. Watch: one or two buckets fail or PSI 0.10-0.25. Fail: AUC < 0.70, "
        "three or more buckets fail or PSI > 0.25. Ratings use unadjusted p-values: each test "
        "has a 5% false-alarm rate, so with ten buckets the chance of at least one false alarm "
        "is higher (about 40% if independent). Holm-adjusted p-values control that family-wise "
        "rate and are reported for information only.",
        "Assumptions and limitations": f"LGD is assumed at {result['settings']['lgd_assumed']:.0%}; "
        "exposure is original balance. The binomial test uses the bucket mean PD and treats "
        "defaults as independent. Excluding unknown outcomes assumes they are uninformative.",
    }


def write_memo(result: dict, path) -> Path:
    cards = [
        Scorecard(name, [TestResult(**t) for t in model["tests"]], model["rating"])
        for name, model in result["models"].items()
    ]
    title = "Validation memo: who-pays-back" + (" (SYNTHETIC)" if result["synthetic"] else "")
    return render_memo(title, cards, findings(result), _sections(result), path)
