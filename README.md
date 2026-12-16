# who-pays-back

SYNTHETIC data: the logistic model scores AUC 0.76 on 4,000 later loans and fails calibration in 1 of 10 buckets.

This is a **synthetic** result: it shows the validation method working and says nothing
about real mortgages. No real loan data has been used.

![Calibration by bucket, synthetic data](docs/calibration.svg)

## Question
Which loans default, and is the model that says so right on later loans?

## Method
- Default: 90+ days past due, status RA, or zero-balance code 02, 03, 09, within 24 months
  ([definition](docs/credit.md)).
- Logistic regression champion; Gini decision tree written from scratch as challenger.
- Chronological train, validation and test cohorts; labels must be known before use.
- AUC, KS, PSI, ten-bucket exact binomial calibration with Wilson intervals, expected loss.
- Ratings use unadjusted p-values; Holm-adjusted values are reported alongside.

## Run
Needs [uv](https://docs.astral.sh/uv/) and a sibling checkout of `diversification-fails`
(it provides `riskcore`; to be replaced by a pinned tag).

    uv sync
    uv run pytest -q
    uv run python pipelines/run.py --demo
    uv run streamlit run app/streamlit_app.py

Outputs go to `outputs/demo/`: `result.json`, `memo.pdf` (the validation memo),
`scene2_credit.json` and `tune.json`.

## Data and rights
The intended source is the Freddie Mac Single-Family Loan-Level Dataset. Its terms
restrict redistribution ([quoted clauses](docs/data_terms.md)): real rows are never
published and publication of real aggregates is undecided. To run on your own copy,
write `data/raw/config.json` (see [configuration](docs/configuration.md)).

## Limitations
LGD is an assumed 35% and exposure is the original balance. The binomial test treats
defaults as independent. Loans with unknown outcomes are excluded and counted.
The release workflow has never been executed and tests in CI cannot yet install
`riskcore`.
