"""24-month default outcome. Rules are stated in docs/credit.md."""
import pandas as pd

HORIZON = 24
AVAILABILITY_LAG = 6
DEFAULT_CODES = {"02", "03", "09"}
REMOVED_CODES = {"15", "16", "96"}
COVID = (202003, 202109)
# The one wording of the rule below, shown by the app and the memo.
DEFAULT_DEFINITION = (
    f"Default: 90+ days past due, status RA, or zero-balance code "
    f"{', '.join(sorted(DEFAULT_CODES))}, within {HORIZON} months."
)


def add_months(month: int, n: int) -> int:
    year, index = divmod(month // 100 * 12 + month % 100 - 1 + n, 12)
    return year * 100 + index + 1


def _is_default(status: str, code: str) -> bool:
    return code in DEFAULT_CODES or status == "RA" or (status.isdigit() and int(status) >= 3)


def _outcome(first: int, history: dict[int, tuple[str, str]]) -> int | str:
    months = [add_months(first, m) for m in range(HORIZON)]
    if any(_is_default(*history[m]) for m in months if m in history):
        return 1
    for month in months:
        if month not in history:
            return "missing_performance"
        status, code = history[month]
        if code == "01":
            return 0
        if code in REMOVED_CODES:
            return "removed"
        if code or not status.isdigit():
            return "missing_performance"
    return 0


def label(orig: pd.DataFrame, perf: pd.DataFrame, cutoff: int) -> tuple[pd.DataFrame, dict]:
    """One row per eligible loan, and excluded counts by reason."""
    histories: dict[str, dict] = {}
    for loan, period, status, code in perf[
        ["loan_id", "period", "delinquency", "zero_balance_code"]
    ].itertuples(index=False):
        histories.setdefault(loan, {})[period] = (status, code)
    excluded = {"immature": 0, "missing_performance": 0, "removed": 0}
    rows = []
    for loan, first in orig[["loan_id", "first_payment"]].itertuples(index=False):
        end = add_months(first, HORIZON - 1)
        result = "immature" if end > cutoff else _outcome(first, histories.get(loan, {}))
        if isinstance(result, str):
            excluded[result] += 1
            continue
        covid = first <= COVID[1] and end >= COVID[0]
        rows.append((loan, first, result, add_months(end, AVAILABILITY_LAG), covid))
    columns = ["loan_id", "first_payment", "defaulted", "label_available", "covid_window"]
    return pd.DataFrame(rows, columns=columns), excluded
