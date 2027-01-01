# SBA 7(a) study: definitions and leakage checks

Fixed in `src/who_pays_back/sba.py` before any model was scored.

## Population and outcome
- Source: SBA 7(a) FOIA files as of 2026-09-30 (US Government work, public domain). One row per approved loan.
- Never-funded loans (status CANCLD, COMMIT) are dropped. Status EXEMPT means still active: kept as non-default.
- Default: the loan was charged off within 36 months of approval. Charge-off comes after missed payments, so this is later than 90 days past due. A charge-off exactly at month 36 counts.
- 15 charged-off loans have no date and cannot be labelled; they are left out and counted.
- The files carry no loan number, so a row number within each file is the identifier.

## Cohorts (approval month)
| Test | Train | Validation | Test |
|---|---|---|---|
| calm | 2010-01 to 2011-12 | 2012-01 to 2012-12 | 2016-04 to 2016-12 |
| crisis | 2001-01 to 2002-06 | 2002-07 to 2002-12 | 2006-04 to 2007-12 |

Each cohort's 36-month outcome plus a 3-month reporting lag ends before the next window opens; the code refuses
windows that break this. The calm test horizon ends in December 2019, before the pandemic.

## Features (all fixed at approval)
log10 of approved amount, SBA guarantee share, processing program (seven largest, else "other"), business type,
sector (first two NAICS digits), new business (under one year or start-up), franchise.

## Fields excluded, and why
Checked on all funded loans in the two files, default = charge-off within 36 months.

| Field | Evidence | Decision |
|---|---|---|
| TermInMonths | Among 2010-16 approvals, 90% of charged-off loans have a term that is not a whole number of years, against 13% of paid loans. 84-month loans show a 0.02% default rate and 49-59 month loans 24.9%. The term is rewritten at closure | Excluded; used only to demonstrate leakage |
| CollateralInd | 2002 approvals: 3% flagged, with a 34.0% default rate against 0.7%. 2012 approvals: 75% flagged, 1.1% against 2.0%. The flag was filled in later for old loans | Excluded |
| SoldSecMrktInd | Blank for 75% of loans; the 4,086 marked "N" default at 46% | Excluded |
| RevolverStatus | Within one program its default gap swings from 10x (1999) to none (2006); reporting changed | Excluded as a precaution |
| JobsSupported | Zero for 39% of 2001 loans and 9% of 2010 loans; self-reported, unaudited | Excluded |
| InitialInterestRate | Missing before 2009 | Excluded (would not exist for the crisis test) |

## Loss
Severity is the charged-off balance over the approved amount for development-cohort defaults (calm 75%,
crisis 72%), before recoveries. Exposure is the approved amount. Both overstate loss relative to what a
lender finally bears after the SBA guarantee.
