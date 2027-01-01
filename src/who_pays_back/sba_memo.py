"""Two-page memo for one SBA study, written only from its result."""
from pathlib import Path

from riskcore.report import Scorecard, TestResult, render_memo

from who_pays_back.memo import _page_two, _show, findings


def sections(result: dict) -> dict:
    checks, counts, windows = result["checks"], result["counts"]["cohorts"], result["settings"]["cohorts"]
    shift, leak = checks["hindsight_shift"], checks["leakage"]
    models = [["Model", "AUC", "KS", "PSI", "Expected loss (USD)"]] + [
        [name, _show(m["auc"]), _show(m["ks"]), _show(m["psi"], ".4f"), f"{m['el']['total']:,.0f}"]
        for name, m in result["models"].items()]
    cohorts = [["Cohort", "Approved", "Loans", "Defaults", "Rate"]] + [
        [name, f"{windows[name][0]} to {windows[name][1]}", f"{c['n']:,}", f"{c['defaults']:,}", f"{c['rate']:.2%}"]
        for name, c in counts.items()]
    return {
        "Question and data": "Which small-business loans default, and is the PD model right on later loans? "
        f"{result['source']} ({result['rights']}).",
        "Results": result["headline"],
        "Models on the test cohort": models,
        "Cohorts (approval month)": cohorts,
        "Level against ranking": f"Predicted default rate {checks['predicted_rate']:.2%}, observed "
        f"{checks['actual_rate']:.2%} (ratio {checks['actual_over_predicted']:.1f}). Expected loss "
        f"{result['models']['logistic']['el']['total']:,.0f} USD against {checks['realised_loss']:,.0f} charged off. "
        "Moving every score by one constant to the observed rate (hindsight, not a usable fix) leaves "
        f"{shift['failed_buckets']} of 10 buckets failing; largest gap {shift['worst_gap']:.1%}.",
        "Leakage check": f"Adding one field that is rewritten after the outcome ({leak['field']}) moves AUC from "
        f"{leak['auc_without']:.3f} to {leak['auc_with']:.3f}. It is excluded, with others (docs/sba.md).",
        "Method and thresholds": "Development is train plus validation; the tree is tuned on validation only. "
        "Pass: AUC >= 0.70, all ten buckets pass an exact binomial test at 5%, PSI < 0.10. Fail: AUC < 0.70, three "
        "or more buckets fail or PSI > 0.25. Otherwise watch. Holm-adjusted p-values are for information.",
    }


def page_two(result: dict) -> dict:
    return {
        "Default definition": f"{result['definition']} Every development outcome is known at least three months "
        "before the first test loan is approved.",
        "Calibration by PD bucket (logistic)": _page_two(result)["Calibration by PD bucket (logistic)"],
        "Assumptions and limitations": f"{result['loss_basis']} The binomial test treats defaults as independent, "
        "which a shared downturn breaks. A loan still active at month 36 is a non-default.",
    }


def write_sba_memo(result: dict, path) -> Path:
    cards = [Scorecard(name, [TestResult(**t) for t in model["tests"]], model["rating"])
             for name, model in result["models"].items()]
    title = f"Validation memo: SBA 7(a) loans, {result['study']} test"
    return render_memo(title, cards, findings(result), sections(result), path, compact=True,
                       page_two=page_two(result))
