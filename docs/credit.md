# Default definition and eligibility

Fixed before any scoring. Data so far are SYNTHETIC; calendar cutoffs for real data
are fixed after inspecting coverage and before fitting.

## Outcome
Month 1 is the month of the first scheduled payment. The horizon is months 1 to 24,
counted from calendar periods (the provider's loan age resets on modification).

Default: within the horizon, delinquency status 3 or more (90+ days past due) or `RA`,
or zero-balance code 02, 03 or 09 (third-party sale, short sale or charge-off, REO
disposition).

## Rows read
The performance cutoff is the last month the file covers. Before any duplicate check,
performance rows after the cutoff or outside months 1 to 24 of their loan are set aside
and counted (`rows_after_cutoff`, `rows_outside_horizon`, and loans with a repeated month among
them as `duplicate_month_loans_outside_window`), so later data cannot change
which loans a historical cohort holds. A duplicate month inside the interval still
removes the loan. Origination rows are bounded by the cutoff only: a second row for the
same loan identifier dated after the loan's horizon but not after the cutoff is an
identity conflict and still removes the loan. The cutoff is coverage, not publication: a label becomes usable only
at its availability month below.

## Malformed input
A row with the wrong number of fields stops the run wherever it is dated, naming the
file and line. A lost or extra delimiter shifts the fields, so neither its loan nor its
month can be trusted: it cannot be shown to be later than the cutoff, and skipping it
could remove a historical default. Fix the source (usually by downloading it again).
An unreadable date also stops the run. Cutoff invariance therefore holds for well-formed
later rows, not for damaged ones.

## Eligibility, applied in this order
| Case | Treatment |
|---|---|
| Month 24 is after the performance cutoff | excluded `immature`, even if already defaulted, so defaults are not over-represented |
| Default observed in the horizon | default (also if other months are missing) |
| A month missing or status `XX` before the loan leaves or reaches month 24 | excluded `missing_performance` |
| Prepaid or matured (01) first | non-default |
| Removed for another reason (15, 16, 96) first | excluded `removed` |
| All 24 months observed, never 90+ | non-default |

So an early payoff is a non-default, a default in month 24 counts, a default in
month 25 does not, and an immature loan is excluded. No unknown outcome is ever
labelled non-default. Excluding `missing_performance` and `removed` loans assumes they
are not informative about default; their counts are reported.

## Label availability
A label is known 6 months after month 24 (assumed publication lag). A model used from
date t is fitted only on labels known by t. A cohort's decision date is taken as two
months before its earliest first-payment month (assumed origination lag).

## COVID forbearance
Loans whose horizon overlaps March 2020 to September 2021 are flagged `covid_window`:
forbearance shows as delinquency and is not the same event as ordinary default.

## Public demo and private results
The demo, its 2,000-loan sample and the README chart come only from
`synthetic.py`, whose hand-set constants were written without any real record and must
not be tuned to one. The demo reads no file outside its own output folder. It shows that
the method runs; it is not a validation finding. Real findings exist only in
`outputs/real/`, hold no loan sample, and are refused in public folders. A result not
marked `synthetic: true` is treated as private.

## Features
Only fields fixed at origination (see `features.py`). Missing-value codes become
missing; numeric gaps are filled with the training median plus a missing indicator.
The logistic fit drops any column that is a linear combination of earlier ones (on the
synthetic data `cltv` equals `ltv`) and lists it in `settings.logistic_dropped_columns`.
