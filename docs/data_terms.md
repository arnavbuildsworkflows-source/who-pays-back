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

## General website terms and dataset page

The dataset terms also apply the general Freddie Mac Web Site Terms and Conditions.
The following was relayed on 2026-12-15 from a fetch of <https://www.freddiemac.com/terms>
(shown as updated 2026-09-11) and not independently re-read here:

> You may not redistribute Data, publish Data, or commercially exploit Data or derived
> products/services ... without a separate written agreement or license

The elision is in the relayed text. The same terms are reported to prohibit automated
access, so no further automated requests are made to Freddie Mac sites. The dataset
page is reported to say the data is "free for non-commercial, academic/research and for
limited use, subject to the applicable terms", with registration required.

## Fee-based licence agreement (PDF, not entered into)

"Freddie Mac Single Family Loan Level Data License and Subscription Agreement,
Fee-Based Distribution and Commercial Use". Section 4.1 is headed "No External
Redistribution of the Data or Creation of Derived Products for External Commercial
Purposes by End Users". Its cover page says:

> use of the Contents for non-commercial purposes only, are also licensed by Enterprise
> on a royalty free basis under separate terms and conditions available on the
> Enterprise Website.

Only the passages about redistribution and non-commercial use were read.

## Access

General User Guide, Release 48 (October 2026): "To access the Single-Family Loan-Level
Dataset, register and sign-in to Clarity Data Intelligence". Registration and
acceptance are founder actions. The guide describes an annual sample of 50,000 loans
per full vintage year, in pipe-delimited files without header rows.

## Position taken by this repository

1. No real loan rows are published. A row with `defaulted` and `vintage` includes, or
   lets a reader derive, part of the dataset. The 2,000-loan public sample stays
   synthetic unless Freddie Mac permits otherwise in writing.
2. The research exception (dataset terms p.1) is in tension with the p.2 prohibition
   and with the general website terms for aggregate results (bucket table, AUC,
   expected loss). Publishing any real result, rows or aggregates, is not permitted
   until the founder confirms it, preferably with Freddie Mac's written answer. A
   job-seeking portfolio is not obviously "academic or research".
3. Raw files and row-level outputs stay on the founder's machine. They are not
   committed, uploaded to CI, attached to releases, bundled with an app, or pasted
   into external services. No script downloads the data.
4. The licence agreement for fee-based distribution is a separate commercial product
   and was not entered into.

## Founder actions (unread or unconfirmed)

- Read the general website terms in a browser and confirm the quotation above.
- Read the full licence agreement if a licence is considered; read the user guide's
  remaining sections and obtain the file layout when registering.
- Decide, or ask Freddie Mac, whether any real result may be published.

Lending Club terms have not been assessed.
