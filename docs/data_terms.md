# Freddie Mac Single-Family Loan-Level Dataset: terms

Accessed 2026-12-15. Source:
<https://capitalmarkets.freddiemac.com/crt/docs/pdfs/fre_terms_conditions_sflld.pdf>
("Website Version (Effective November 2025); Date last updated 11-03-2025", 2 pages).
No account was created and no terms were accepted. This is an engineering reading,
not legal advice.

## Clauses

Permitted use (p.1):

> You may retrieve, copy and use the Single-Family Loan-Level Dataset solely for your
> personal, or for your company's or your organization's internal, purposes related to
> analyzing or researching credit performance of the mortgage assets described in the
> Single-Family Loan-Level Dataset (the "Internal Purpose").

Academic and research publication (p.1):

> You may also use the Single-Family Loan-Level Dataset for academic or research
> purposes, and make your academic or research results and any related Derived Products
> available to the public, provided that any such distribution is solely for
> noncommercial purposes and further provided that the same does not include and cannot
> be used to derive or recreate any part of the Single-Family Loan-Level Dataset or to
> identify any specific individual as prohibited above.

Distribution (p.2):

> You are prohibited from licensing, distributing, providing, re-posting, or otherwise
> making available, with or without charge, the Single-Family Loan-Level Dataset (in
> whole or in part) or any Derived Products to any third party, except as may be
> required by applicable law. If you wish to license or distribute the Single-Family
> Loan-Level Dataset or Derived Products to any third party, you must first enter into a
> separate license and distribution agreement with Freddie Mac.

Linkage (p.1): linking the dataset to other information to identify individuals is
"expressly prohibited".

The same document also applies the general Freddie Mac Web Site Terms and Conditions,
which have not been reviewed here.

## Access

General User Guide, Release 48 (October 2026): "To access the Single-Family Loan-Level
Dataset, register and sign-in to Clarity Data Intelligence". Registration and
acceptance are founder actions. The guide describes an annual sample of 50,000 loans
per full vintage year, in pipe-delimited files without header rows.

## Position taken by this repository

1. No real loan rows are published. A row with `defaulted` and `vintage` includes, or
   lets a reader derive, part of the dataset. The 2,000-loan public sample stays
   synthetic unless Freddie Mac permits otherwise in writing.
2. The p.1 research exception and the p.2 prohibition are in tension for aggregate
   results (bucket table, AUC, expected loss). Publishing real aggregates is blocked
   until the founder decides that this portfolio is noncommercial research under p.1,
   or obtains Freddie Mac's written answer. A job-seeking portfolio is not obviously
   "academic or research".
3. Raw files and row-level outputs stay on the founder's machine. They are not
   committed, uploaded to CI, attached to releases, bundled with an app, or pasted
   into external services.
4. The licence agreement for fee-based distribution is a separate commercial product
   and was not entered into.

Lending Club terms have not been assessed.
