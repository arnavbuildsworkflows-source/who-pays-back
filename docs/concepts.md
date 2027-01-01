# Concepts: what this study shows

## Question
A probability-of-default (PD) model gives each loan a number. Two separate things can be right or wrong about it:
**ranking** (do riskier loans get higher numbers?) and **calibration** (does "3%" mean 3 in 100 default?). A bank
needs both: ranking to choose loans, calibration to price them and hold capital.

## The ideas
**Logistic regression.** PD = 1 / (1 + exp(-(b0 + b1 x1 + ...))). Each coefficient shifts the log-odds.

**AUC (ranking).** Take one defaulted and one non-defaulted loan at random: AUC is the chance the defaulted one
has the higher score. 0.5 is a coin flip, 1.0 is perfect. Adding a constant to every log-odds leaves it unchanged.

**Calibration (level).** Sort test loans into ten buckets by score. In a bucket with n loans and mean PD p, the
number of defaults should look like a Binomial(n, p) draw. A tiny p-value means the PDs are wrong there.

**PSI (stability).** Compares the share of loans per bucket in training and test. Above 0.25 the population has
moved.

**Out-of-time testing.** Train on earlier loans, test on later ones, and never let a later outcome into
training. A random split would hide exactly the failure shown here.

## One bucket by hand (crisis test, riskiest bucket)
- 37,168 loans, mean predicted PD 7.14%, so about 2,655 defaults expected.
- Observed: 6,320 (17.0%).
- Standard deviation if the model were right: sqrt(n p (1-p)) = 50. The gap is
  74 standard deviations; the exact binomial p-value is 0e+00. Fail.

## Results
| | Calm test (2016) | Crisis test (2006-07) |
|---|---|---|
| AUC, logistic | 0.648 | 0.616 |
| Predicted default rate | 1.32% | 3.21% |
| Observed default rate | 2.01% | 12.33% |
| Buckets failing | 6 of 10 | 10 of 10 |
| Failing after a one-constant shift | 6 of 10 | 7 of 10 |
| PSI | 0.020 | 0.293 |

- **Ranking held up in the crisis test, calibration did not.** AUC was 0.62 against 0.65 in the calm test; the default rate was off by a
  factor of 3.8.
- **The crisis error was mostly the level, and not only the level.** Shift every log-odds by the same constant
  so the average matches, keeping each loan in its bucket, and the three safest buckets pass while 7 still
  fail. Buckets 5 to 8 defaulted at 11 to 14% against a shifted forecast of 7 to 11%; the riskiest bucket
  defaulted at 17% against 25%. Observed default rates level off from bucket 5 upward, where the model expected
  them to keep climbing. The state of the economy is what the model could not know, and banks handle that with
  through-the-cycle adjustments and stress tests; the shape error would need the model re-estimated.
- **The calm test fails more subtly.** After the shift 6 buckets still fail: buckets 3 to 6 stay under-predicted
  and the two riskiest become over-predicted. The middle buckets default about as often as each other, so the
  model separates the extremes but not the middle.
- **The tree does not beat the regression.** It puts loans into a few leaves, so many buckets are empty; its AUC
  is within 0.02 of the logistic model in both tests.
- **PSI caught the crisis population shift** (0.29, above 0.25): by 2006-07 the mix had moved to small, fast-approved loans.

## Leakage, demonstrated
The file is a snapshot taken in 2026, so some fields were edited after the loan's fate was known. The loan term
is one: charged-off loans usually show an odd number of months, because the term is rewritten when the loan
closes. Add "term is not a whole number of years" as a feature and AUC jumps to 0.90 (calm) and
0.82 (crisis). That model would be useless on a new application, where the term is still round.
The rule: a feature must be known, with its final value, on the day of the decision.

## Limits worth saying out loud
- AUC near 0.63 is weak. The honest reason is that the file has no credit score or financials.
- Default here means charged off within 36 months, which is later and rarer than 90 days past due.
- The binomial test assumes independent defaults. In a recession they are not, so p-values overstate certainty,
  though a gap of this size is not in doubt.
