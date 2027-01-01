# who-pays-back

Which loans default, and is the model that says so right on later loans?

**On real loans the model's ranking is weak but stable; its probabilities are wrong, badly so in a crisis.**
On 152,833 SBA loans approved 2006-04 to 2007-12, the logistic model ranks with AUC 0.62, predicts 3.2% defaults against 12.3% observed, and fails calibration in 10 of 10 buckets. On 42,453 SBA loans approved 2016-04 to 2016-12, the logistic model ranks with AUC 0.65, predicts 1.3% defaults against 2.0% observed, and fails calibration in 6 of 10 buckets.

![Calibration, crisis test](docs/calibration_sba_crisis.svg)

| Test | Trained on | Test loans | AUC logistic | AUC tree | Predicted | Observed | Buckets failing | After a hindsight level shift | PSI | AUC with a leaky field |
|---|---|---|---|---|---|---|---|---|---|---|
| calm | 2010-2012 | 42,453 | 0.65 | 0.64 | 1.3% | 2.0% | 6/10 | 6/10 | 0.02 | 0.90 |
| crisis | 2001-2002 | 152,833 | 0.62 | 0.63 | 3.2% | 12.3% | 10/10 | 7/10 | 0.29 | 0.82 |

What this shows and why: [docs/concepts.md](docs/concepts.md). Definitions and leakage evidence: [docs/sba.md](docs/sba.md).

Three things to take from it:
1. **Ranking and calibration are different properties.** In the crisis test riskier buckets still defaulted more,
   but defaults were 3.8 times the prediction. Moving every score by one constant
   (possible only with hindsight) repairs the three safest buckets and leaves 7 of 10 failing: the level
   was the largest error, and the shape was wrong as well.
2. **A model trained in good years cannot know a recession is coming.** Nothing in the loan file carries the
   economy. That is why expected loss was 197 million USD against 1,002 million charged off.
3. **A too-good AUC is a warning.** One field that the lender rewrites after the outcome lifts AUC from
   0.62 to 0.82. It is excluded. Both honest models fail the 0.70 bar, and that is reported as is.

## Data
US Small Business Administration 7(a) loan files (FOIA release as of 2026-09-30, US public domain). Put
`FOIA_7a_FY2000_FY2009_asof_260930.csv` and `FOIA_7a_FY2010_FY2019_asof_260930.csv` in one folder. The files are
not included. Default: the loan was charged off within 36 months of approval. Charge-off comes after missed payments, so this is later than 90 days past due.

## Method
- Logistic regression champion; Gini decision tree written from scratch as challenger, tuned on validation only.
- Features known at approval: amount, guarantee share, program, business type, sector, new business, franchise.
- Two tests of the same recipe: calm (approved 2016) and crisis (approved 2006-07). Every development outcome
  is known before the first test loan is approved.
- AUC, KS, PSI, ten-bucket exact binomial calibration with Wilson intervals, expected loss.

## Run
Needs [uv](https://docs.astral.sh/uv/) and a sibling checkout of `diversification-fails` (it provides `riskcore`).

    uv sync
    uv run pytest -q
    uv run python pipelines/run.py --sba ../open-data/raw   # real loans, under a minute
    uv run python pipelines/run.py --demo                   # synthetic mortgages, offline
    uv run streamlit run app/streamlit_app.py

Outputs go to `outputs/sba/calm` and `outputs/sba/crisis` (or `outputs/demo`): `result.json`, `memo.pdf`, `tune.json`.

## Limitations
No credit score, cash flow or collateral value is in the file, which caps ranking power. Charge-off is a late
and lender-driven event; loans still active count as non-defaults. Loss severity is the charged-off share before
recoveries. The binomial test treats defaults as independent, which a recession breaks. The crisis test window
was chosen with hindsight to show the effect. The original Freddie Mac mortgage design (docs/credit.md,
docs/data_terms.md) is still supported but has no data; its demo is synthetic.
