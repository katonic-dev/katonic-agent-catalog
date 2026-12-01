# Quote Check

Checks a quote when it is submitted for checking, so that the deal desk manager starts from a complete picture: one row for each line against the price book in force on the quote's date, then the discount and who approves it by the discount matrix, the margin against the floor of 30.0%, the validity, the payment terms and the approver named, each with the company sales system's sentence. An approver named who prepared the quote is named as a control point in a row of its own, as the record that holds it, accusing no one. It approves no discount and sends no quote: the deal desk manager decides, and the approver the matrix names approves a discount above 5.0%.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A quote submitted for checking, or the quote handed to the desk |
| How people meet it | A quote: the Deal desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the quote with its account, preparer, approver named, dates, terms and lines, the quote document sent where one is held, the figures each way the rules ask for, and the system's measure of each line and each quote rule, in one read |
| Changes | Saves a draft check. The draft approves nothing and sends nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the quote, every time. One read gives the quote as held and what the system worked out: the list total at the price book's prices on the quote's date, the total, the discount and the approver it needs, the cost and the margin, each way where two records differ or a line is at no charge, a standing and a sentence for each line and each check, and the proposal the rules give.
- Writes one row for each line and one for each check, in the system's order, with the system's sentence and its standing as the mark: met, not met, within, approval needed, does not apply, control point, disagree or rules silent. It works out no figure and judges no row again.
- Marks a discount of exactly 5.0% within, needing no approval, and a quote valid for exactly 30 days met, with the system's sentences.
- Names the approver the matrix names where a discount needs approval: a route, not a broken rule.
- Where the quote record and the quote document sent give a different price, gives every figure each way and chooses neither.
- Where a line is at no charge, gives the discount and the margin counting it and leaving it out, and marks those rows rules silent.
- Names an approver named who prepared the quote in a row of its own, marked control point, and names no person as to blame and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the quote follows the rules; discount approval needed; back to the account executive for corrections; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve a discount, change a price, a line or the terms, sign or send a quote.
- Write to a customer.
- Work out a total, a discount or a margin of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The check is a draft for the deal desk manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Deal desk, which sends the quote's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_quote_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft quote check. For the deal desk manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Line or check cell is never a dash) with one row for each line and each check, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Quote Check".
- **The form.** One field, "Quote": the quote's id.
- **What a run does.** It takes the message "Check quote" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When a quote is submitted for checking, the arrival `quote-submitted` calls the workflow's webhook with the quote's id. On the invented company, `POST /admin/simulate/quote-submitted` makes one arrive, numbered from `QUO-1870`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `QUO-1801`: both lines at the price book's price; the discount exactly 5.0%, within; valid exactly 30 days, met; margin 37.2%. Proposal: the quote follows the rules.
- `QUO-1802`: PRD-1702 at USD 74.00 where the price book gives USD 78.00 from 15 Nov 2026, and PRD-1709 discontinued from 31 Oct 2026. Proposal: back to the account executive for corrections.
- `QUO-1803`: 14.1% off, so the sales director approves; she is the approver named. Proposal: discount approval needed.
- `QUO-1804`: 8.0% off, and the approver named, the deal desk manager, prepared the quote: a control point. Proposal: a control point first.
- `QUO-1805`: the quote record gives USD 19.40 a valve and QD-1805 USD 17.80, so 9.8% or 17.2% and a margin of 33.5% or 27.5%: disagree. Proposal: the records disagree.
- `QUO-1806`: ten valves at no charge as evaluation units; counting them 10.1% and 29.7%, leaving them out 0.0% and 36.5%: rules silent. Proposal: the rules do not cover it.
- `QUO-1899`: the system holds no such quote. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The deal desk manager decides on the quote, settles a disagreement between the quote record and the document sent, and decides where the rules are silent. The approver the discount matrix names approves a discount above 5.0%. The account executive corrects the quote. The agent decides nothing, judges no one and changes nothing.
