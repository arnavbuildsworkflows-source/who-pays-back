"""PRD rating rule for a PD model. Unadjusted bucket p-values drive the rating."""
from riskcore.report import Scorecard, TestResult

AUC_MIN = 0.70
PSI_WATCH, PSI_FAIL = 0.10, 0.25
FAILED_BUCKETS_FAIL = 3


def scorecard_from(model: str, auc, bucket_verdicts, bucket_p, psi) -> Scorecard:
    if auc is None:
        auc_verdict = "unavailable"
    else:
        auc_verdict = "pass" if auc >= AUC_MIN else "fail"
    if psi is None:
        psi_verdict = "unavailable"
    else:
        psi_verdict = "fail" if psi > PSI_FAIL else "watch" if psi >= PSI_WATCH else "pass"
    tests = [
        TestResult("auc", auc, None, AUC_MIN, auc_verdict),
        TestResult("psi", psi, None, f"<{PSI_WATCH} pass, >{PSI_FAIL} fail", psi_verdict),
    ]
    tests += [
        TestResult(f"bucket_{i}", None, p, 0.05, verdict)
        for i, (verdict, p) in enumerate(zip(bucket_verdicts, bucket_p), start=1)
    ]
    failed = sum(v == "fail" for v in bucket_verdicts)
    if "fail" in (auc_verdict, psi_verdict) or failed >= FAILED_BUCKETS_FAIL:
        rating = "fail"
    elif all(t.verdict == "pass" for t in tests):
        rating = "pass"
    else:
        rating = "watch"
    return Scorecard(model, tests, rating)
