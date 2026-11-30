# Quote Comparison

For a closed request for quotation, sets out each quote received in the order received, so that the category manager starts from a complete picture: whether it came by the closing time, whether it is compliant, and its score on each criterion and weighted, each with the company procurement system's sentence, then whether the required number of compliant quotes was reached. A quote received after the closing time is named as a control point in a row of its own, as the record that holds it, accusing no one. When the records allow an award, it drafts the award recommendation and the award notice to the supplier. The workflow then stops for the category manager, who approves or declines; only on approval is the award recorded, with the notice as sent, in the category manager's name. It awards nothing, raises no purchase order and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A request for quotation closing, or the request handed to the desk |
| How people meet it | A request for quotation: the Requisitions and sourcing desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the request with its criteria, weights, mandatory requirements and the number of compliant quotes it needs, each quote with its time, total, lead time, panel scores and records, and the system's measure of each quote and of the required number, in one read |
| Changes | Saves a draft comparison, with the award notice where an award is drafted. The draft awards nothing and sends nothing. The workflow records the award only after the category manager approves |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, with the category manager's Approve step before the award is recorded. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request, every time. One read gives the request as held (the criteria and weights, the mandatory requirements, the number of compliant quotes needed, the closing time, the category manager and the buyer), each quote in the order received, and what the system worked out: whether each quote is in time and compliant, every score each way the rules ask for, the count against the number needed, the highest weighted score, a standing and a sentence for each quote and for the required number, and the figures of the award notice where an award is drafted.
- Writes one row for each quote, in the order received, and one for the required number, with the system's sentence and its standing as the mark: scored, highest score, recommended, not compliant, control point, reached, not reached, disagree or rules silent. It works out no score and judges no row again.
- Scores a quote received exactly at the closing time, and marks exactly the number of compliant quotes needed as reached, with the system's sentence.
- Where the supplier portal entry and the quote document give a different total, gives the scores each way and chooses neither.
- Where a quote's price may change after the award, gives the scores with it and without it, and marks it rules silent.
- Names a quote received after the closing time in a row of its own, marked control point, not scored, and names no person and no motive.
- Only where the system gives the figures of an award, writes the award notice in a fixed pattern from those figures.
- Saves the comparison as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: an award is drafted; back to the buyer, too few compliant quotes; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Award a request, record an award, send the notice, raise a purchase order or write to a supplier.
- Invite a supplier, or score a quote the system does not score.
- Work out a score, a weighted score, a ranking or a difference in price of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The comparison is a draft for the category manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent never holds `record_award`: that is the workflow's step after the category manager's approval.
- The Requisitions and sourcing desk, which sends the request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply and the notice, no model step, since the system gives every finding and every figure of the notice, then an Approve step for the category manager and the Tool step that records the award. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_quote_comparison` in Studio, Tool approval policies. Leave `record_award` held: it runs only after the Approve step.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft quote comparison. For the category manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Quote or check cell is never a dash) with one row for each quote and one for the required number, the heading "The award notice" with the notice only where an award is drafted, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Quote Comparison (automation)".
- **The form.** One field, "Request for quotation": the request's id.
- **What a run does.** It takes the message "Compare the quotes for" with that id. It is the same message the tests send, so what was tested is what runs. Where the saved draft holds an award, the run stops at an approval step for the category manager, who sees the table and the whole notice. Only on approval does the next step record the award and the notice as sent, in the category manager's name. On a decline nothing is recorded. The workflow's result is the reply, word for word, either way.
- **What else starts it.** A webhook. When a request closes, the arrival `rfq-closed` calls the workflow's webhook with the request's id. On the invented company, `POST /admin/simulate/rfq-closed` makes one arrive, numbered from `RFQ-7770`.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, one approval and one decline by a person, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RFQ-7701`: three compliant quotes, one received exactly at the closing time; `QTE-7803` from Lowmoor Metals has the highest weighted score, 93.41. The award notice is drafted. Proposal: an award is drafted.
- `RFQ-7702`: one quote offers 5 trucks against 6, so 2 of the 3 compliant quotes needed. Proposal: back to the buyer, too few compliant quotes.
- `RFQ-7703`: `QTE-7810` came 40 minutes after the closing time, USD 2,500.00 below the lowest compliant quote in time, and is not scored: a control point. Proposal: a control point first.
- `RFQ-7704`: the supplier portal entry and the quote document of `QTE-7812` give USD 31,500.00 and USD 32,700.00, and the highest score changes with them: disagree. Proposal: the records disagree.
- `RFQ-7705`: `QTE-7816` is priced by a steel index, and with it or without it the result changes: rules silent. Proposal: the rules do not cover it.
- `RFQ-7706`: closes on 3 Dec 2026 at 12:00. The system's sentence, and nothing is saved.
- `RFQ-7799`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The category manager approves an award before it is recorded, settles a disagreement between two records of a quote, and decides where the rules are silent. The buyer raises the purchase order, and invites more suppliers where too few compliant quotes came in. The agent decides nothing, judges no one and changes nothing.
