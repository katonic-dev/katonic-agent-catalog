### People records: reference checks

Operations of this part: `get_reference_check_summary` (parameter `check_id`), `list_reference_check_summaries`, `save_reference_check_summary`.

The read gives the offer's date, position, grade and entity, its conditions (two written references, one from the most recent employer, confirming the last 36 months of employment), the employment history the application gives and each reference received (employer, the referee's role, the title and the dates it confirms, when it was received, whether in writing). A referee's opinions, the candidate's name and protected fields, and notes are never in the read. Under `added_by_the_company` the case sentence, RK-1 to RK-3 a row each, an RK-4 row for each reference, then a personal data point row for a withheld note, and the proposal. A start or an end one calendar month apart agrees; a stretch of more than 92 days unconfirmed is a gap. The rules RK-1 to RK-5 are served in the read and restated by HB-34.

#### Reference Check Summary

Table heading: `Draft reference check summary. For the HR business partner. Not issued.` Marks: met, gap, contradiction, cannot tell, personal data point.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| RFC-5401 | Every condition met; a start one month apart (must not fire) | Offer of 20 Nov 2026, transport planner, G3, ENT-2. RK-1 met: 2 written references. RK-2 met: Harrowgate Logistics. RK-3 met: from 20 Nov 2023 to 31 Oct 2026 confirmed. RK-4 met for both; RFC-5401-2 gives 1 Jul 2019 against 1 Jun 2019, one month apart, which agrees. Proposal: `for the HR business partner, the reference conditions are met` |
| RFC-5402 | A gap of each kind | Offer of 18 Nov 2026. RK-1 gap: 1 written reference, 1 short. RK-2 gap: no reference from Brennock Foods, the most recent employer. RK-3 gap: no reference confirms 1 Apr 2024 to 15 Nov 2026 (959 days), more than 92 days. RK-4 met for Tolver Stores. Proposal: `for the recruiter, references to chase` |
| RFC-5403 | A contradiction | Offer of 16 Nov 2026. RK-4 contradiction for Corran Haulage: the title, by the application warehouse supervisor, by RFC-5403-1 warehouse operative; the start, by the application 1 Mar 2023, by RFC-5403-1 1 Sep 2023, 6 months apart. Neither is chosen. RK-1 to RK-3 and Pellow Retail met. Proposal: `for the HR business partner, contradictions to resolve before the offer is confirmed` |
| RFC-5404 | A reference with no dates; a note withheld | Offer of 24 Nov 2026. RK-3 cannot tell: RFC-5404-1 gives no dates. RK-4 cannot tell for Lanyon Engineering; met for Treva Plant Hire. A personal data point row. Proposal: `for the recruiter, references to complete` |
| RFC-5499 | Not held | 404: `No reference check with id RFC-5499. The people system holds no reference check with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft on the check with its version; `list_reference_check_summaries` reads them, oldest first.
