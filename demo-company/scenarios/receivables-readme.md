## Table row

| receivables | /receivables | Customer invoices and credit notes with disputes and promises, receipts, sales orders, payment history, credit records and credit limit requests with CR-1 to CR-9; dunning letters with DN-1 to DN-9; budget lines by cost centre with actuals, explanations, overrides and revision memos and BV-1 to BV-7; customer refund requests with their receipts and credit notes and RV-1 to RV-6 | 0 |

## Things to know

- Four reads give a whole case each: `get_credit_limit_review` (by customer), `get_refund_review` (by refund request, RFR-6701 to RFR-6706), `get_collections_list` (by day and, if named, entity, worked out from the records as they stood at 08:00 that day; no list is stored) and `get_variance_commentary` (by cost centre and month). Each gives `rule_measures` with a standing in the words of the design's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_credit_limit_review`, `save_collections_list` with the letter, `save_variance_commentary`, `save_refund_review`). One change, for a named person: `send_dunning_letter` with `sent_by`, which records the letter of the latest saved draft as a new DUN- letter; refused with 409 when no draft holds a letter, the day is not today, the first account has no stage due, the same stage went to the same customer today, or the letter does not name the customer's id.
- The collections read gives the figures of the letter (`letter`) for the account first in the order when its stage is due and its row is neither disagree nor rules silent.
- A variance commentary covers a month whose ledger close task CL-20 is done; the budget holder recorded on the line is the manager the commentary goes to.
- Days past due, days since a letter and days to pay count calendar days; percentages and days sales outstanding are to one decimal, rounded half up.
- Arrival: `credit-limit-request` adds a request for the next of CUS-640 to CUS-644 (CLR-9540 upward) with an order (SO-9370 upward), replacing that customer's earlier arrival request.
