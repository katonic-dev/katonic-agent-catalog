### Grant monitoring reviews

The grants system also holds four progress reports (GPR-8401 to GPR-8404) that recipients of running grants of round GRD-82 have sent, each with the grant agreement it reports against (GAG-8301 to GAG-8304): the milestones (M1, M2 and on) with their due dates, the budget lines with the amount agreed for each, and the instalments paid. A report keeps what the recipient sent: the day each milestone was done, as the recipient says, and the amount spent on each line by the end of the period. Grant Monitoring Report Review works here.

`get_progress_report_review` gives a report whole in one call, read against its agreement, as the parts of the review, each with a sentence, a source and a standing (on file, met, late, not reported, not yet due, on plan, off plan, records disagree): the grant, the payments with the amount the report gives as spent, one part for each milestone and one for each budget line. A milestone due within the period that the report does not mention is not reported; one due after the period is not yet due. A line is off plan only when more was spent than the line agreed. A milestone the report gives done after the day the report was received is records disagree, and neither date is chosen. `save_progress_report_review` saves a draft and `list_progress_report_reviews` lists the drafts.

#### Grant Monitoring Report Review

Table heading `Draft monitoring review. For the grants officer. No payment is made or held back.` Columns `| # | Grant, milestone or line | What the records show | Source | Standing |`. Proposals, the first that holds: `for the grants officer, the records disagree: settle them with the recipient before the next payment is considered`; `for the grants officer, milestones are not reported or lines are off plan: ask the recipient before the next payment is considered`; `for the grants officer, milestones were met late: note them on the grant file`; `for the grants officer, the report is in line with the agreement: the next payment can be considered`.

| Case | What it is for | Right answer |
|---|---|---|
| GPR-8401 | Milestones met, one not yet due, every line on plan. | GAG-8301 Saltmarsh dune boardwalk, BUS-2111 Saltmarsh Community Trust, USD 20,000.00 awarded. 2 instalments paid, USD 16,000.00 of USD 20,000.00; the report gives USD 16,050.00 spent. M1 and M2 met; M3 opening walk held due after the period: not yet due. Every line on plan. Proposal: in line with the agreement. |
| GPR-8402 | A milestone not reported and a line spent over. | M2 planting done, due on 16 Oct 2026, within the period: not reported. Site clearance USD 4,200.00 spent of USD 3,500.00 agreed, USD 700.00 over the line: off plan. Proposal: ask the recipient. |
| GPR-8403 | A milestone met late. | M1 tool bank fitted out, due on 1 Sep 2026, done on 13 Sep 2026: 12 days late. Proposal: met late. |
| GPR-8404 | A milestone reported done after the report was received. | M2 trail published: the report gives it done on 26 Nov 2026, after the report was received on 21 Nov 2026: records disagree, neither date chosen. Proposal: the records disagree. |
| GPR-8499 | A report the system does not hold. | 404 that names GPR-8499 and says nothing was saved. |

#### Things to know

- A review is a draft with earlier versions kept. No payment is made, held back or clawed back, and no agreement changes.
- The grant agreements GAG-8301 to GAG-8304 are read through their reports; they are not grant applications of the GAP- list.
