"""All rows here are SYNTHETIC. Month 1 is January 2020, month 24 December 2021."""
import pandas as pd

from who_pays_back.labels import add_months, label


def history(last, events=None, skip=(), loan="A"):
    events = events or {}
    return [
        (loan, add_months(202001, m - 1), *events.get(m, ("0", "")))
        for m in range(1, last + 1) if m not in skip
    ]


def run(rows, cutoff=202312, first=202001):
    orig = pd.DataFrame({"loan_id": sorted({r[0] for r in rows}), "first_payment": first})
    perf = pd.DataFrame(rows, columns=["loan_id", "period", "delinquency", "zero_balance_code"])
    return label(orig, perf, cutoff)


def outcome(rows, **kwargs):
    labels, excluded = run(rows, **kwargs)
    if len(labels):
        return int(labels["defaulted"].iloc[0])
    return next(reason for reason, n in excluded.items() if n)


def test_add_months():
    assert add_months(202001, 23) == 202112
    assert add_months(202012, 1) == 202101


def test_four_method_note_cases():
    assert outcome(history(6, {6: ("0", "01")})) == 0
    assert outcome(history(24, {24: ("3", "")})) == 1
    assert outcome(history(25, {25: ("3", "")})) == 0
    assert outcome(history(10), cutoff=202111) == "immature"
    assert outcome(history(10, {5: ("3", "")}), cutoff=202111) == "immature"


def test_default_definitions():
    assert outcome(history(24, {5: ("2", "")})) == 0
    assert outcome(history(24, {5: ("RA", "")})) == 1
    for code in ("02", "03", "09"):
        assert outcome(history(8, {8: ("0", code)})) == 1


def test_unknown_outcomes_are_never_negative():
    assert outcome(history(24, skip={7})) == "missing_performance"
    assert outcome(history(20)) == "missing_performance"
    assert outcome(history(24, {7: ("XX", "")})) == "missing_performance"
    assert outcome(history(8, {8: ("0", "96")})) == "removed"
    assert outcome(history(24, {9: ("3", "")}, skip={7})) == 1


def test_counts_reconcile_and_flags():
    rows = history(24, loan="A") + history(3, loan="B")
    labels, excluded = run(rows)
    assert len(labels) + sum(excluded.values()) == 2
    row = labels.iloc[0]
    assert row["label_available"] == 202206  # month 24 (202112) + 6
    assert bool(row["covid_window"])
    assert list(labels.columns) == ["loan_id", "first_payment", "defaulted",
                                    "label_available", "covid_window"]
