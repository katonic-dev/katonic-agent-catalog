## Table row

| receivables | /receivables | Customer invoices and credit notes with disputes and promises, receipts, sales orders, payment history, credit records and credit limit requests with CR-1 to CR-9; dunning letters with DN-1 to DN-9; budget lines by cost centre with actuals, explanations, overrides and revision memos and BV-1 to BV-7 | 0 |

## Things to know

- Three reads give a whole case each: `get_credit_limit_review` (by customer), `get_collections_list` (by day and, if named, entity, worked out from the records as they stood at 08:00 that day; no list is stored) and `get_variance_commentary` (by cost centre and month). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- Three saves are drafts (`save_credit_limit_review`, `save_collections_list` with the letter, `save_variance_commentary`). One change, for a named person: `send_dunning_letter` with `sent_by`, which records the letter of the latest saved draft as a new DUN- letter; refused with 409 when no draft holds a letter, the day is not today, the first account has no stage due, or the same stage went to the same customer today.
- The collections read gives the figures of the letter (`letter`) for the account first in the order when its stage is due and its row is neither disagree nor rules silent.
- A variance commentary covers a month whose ledger close task CL-20 is done; the budget holder recorded on the line is the manager the commentary goes to.
- Days past due, days since a letter and days to pay count calendar days; percentages and days sales outstanding are to one decimal, rounded half up.
- Arrival: `credit-limit-request` adds a request for the next of CUS-640 to CUS-644 (CLR-9540 upward) with an order (SO-9370 upward), replacing that customer's earlier arrival request.

## Where the built service differs from finance/spec/03-receivables-and-planning.md

- CUS-604: SI-9112 (due 21 Oct 2026) was paid on 23 Oct 2026, 2 days late, so the payment history shows 1 late payment, not none. CR-3 is still met. Corrected sentence: "CR-3 met: 1 late payment (SI-9112, 2 days)."
- CUS-605: SI-9127 (due 31 Oct 2026) was paid on 4 Nov 2026, 4 days late, so the payment history shows 1 late payment, not none. CR-3 is still met. Corrected sentence: "CR-3 met: 1 late payment (SI-9127, 4 days)."
- A credit limit request has the id prefix CLR-: the cases CLR-9501 to CLR-9505, closed requests CLR-9511 to CLR-9514, arrivals CLR-9540 upward. 00 gives no prefix.
- The budget line names its budget holder. The register's cost centre manager is the department head, which differs for CC-115 (EMP-3032 in the register, EMP-3033 on the line), CC-109 (EMP-3023 and EMP-3024) and CC-123 (EMP-3045 and EMP-3046). Corrected sentence: "the budget line BUD-<cost centre>-<period> with the cost centre from the register and the budget holder recorded on the line".
- A collections list for a day ahead answers 200 with the sentence and no rows; a save for it is refused with 409. A credit limit review saved for a customer with no open request is refused with 409.
- Ids the area file does not fix: payment history lines PHL-0001 to PHL-0014 (PHL-0010 to PHL-0014 paid on time), credit records CRD-<customer number>, saved collections lists COL-<date>-<entity or ALL>, the receipts of the arrival customers' invoices RCT-9480 to RCT-9484, the stop override OVR-109-6400, the reason of CLR-9504 ("more housing repair contracts"). RCT-9401 carries the reference BPM-SO-9302 and RCT-9403 LFS-0389.
