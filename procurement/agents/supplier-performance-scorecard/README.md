# Supplier Performance Scorecard

For one vendor and one calendar quarter, sets out its scorecard, so that the category manager starts from a complete picture: on-time delivery against the promised dates, quality as the quantity accepted on receipt, invoice accuracy as the invoices matched first time, each against its target, and the weighted score with the action band it falls in, each with the company procurement system's sentence. A goods receipt recorded by the purchase order's requester or approver is named as a control point in a row of its own, as the record that holds it, accusing no one. It changes no vendor's status and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each quarter, once for each vendor with a goods receipt in the quarter, or the vendor and quarter handed to the desk |
| How people meet it | A supplier scorecard: the Supplier desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the vendor's goods receipts and invoices in the quarter with the promised dates, the quantities rejected, the returns, and the system's rates, score, band and measure of each measure and check, in one read |
| Changes | Saves a draft scorecard as SCO-vendor-quarter. The draft changes no vendor's status and sends nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the scorecard, every time. One read gives the records as held (the vendor, each goods receipt in the quarter with its lines and who recorded it, the purchase order's requester and approver, each line's promised date and quantity rejected, each invoice in the quarter with its returns) and what the system worked out: each line on time or late, the on-time, accepted and invoice accuracy rates against their targets, the weighted score and its band, the figures each way where two records disagree or the company moved a promised date, the receipts recorded by the order's requester or approver, and a standing and a sentence for each measure and check.
- Writes one row for each measure and check the system gives, with the system's sentence and its standing as the mark: on target, below target, keep as approved, review, improvement plan, nothing found, control point, disagree or rules silent. It judges no row again and works out no rate, score or band.
- Counts a line received on the promised date as on time, a quality of exactly 98.0% as on target and a score of exactly 75.0 as review, with the system's sentence.
- Where the goods receipt and the vendor's delivery note give a different date, gives the rates, score and band each way and chooses neither.
- Where the company moved a promised date, gives the figures against each date and marks those rows rules silent.
- Names a goods receipt recorded by the order's requester or approver in a row of its own, marked control point, with the records that hold it, and names no motive.
- Saves the scorecard as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: keep as approved; review with the supplier; an improvement plan; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a vendor's status, keep, review or drop a supplier, or start an improvement plan.
- Send a scorecard or write to a supplier.
- Work out a rate, a score or a band of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The scorecard is a draft for the category manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The scorecard read already gives the goods receipts, purchase orders and invoices from payables with the promised dates, quantities rejected and returns procurement keeps beside them, so the agent reads neither payables nor the register apart.
- The Supplier desk, which sends the vendor and the quarter, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps find the vendor and the quarter, check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_supplier_scorecard` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier scorecard. For the category manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Measure or check cell is never a dash) with one row for each measure and check, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Supplier Performance Scorecard (automation)".
- **The form.** Two fields: "Vendor", the vendor's id, and "Quarter", which is left empty for the last complete quarter.
- **What a run does.** It takes the message "Score supplier" with the vendor's id, then "for" and the quarter. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each quarter on the fifth working day after it ends at 07:00, one schedule for each vendor, each leaving the quarter empty.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`, for `2026-Q3`:

- `VEN-504`: every rate on target, a quality of exactly 98.0% and two lines received on the promised date; score 99.4. Proposal: keep as approved.
- `VEN-507`: one line two days late and an invoice returned; score exactly 75.0, which stays in the review band. Proposal: review with the supplier.
- `VEN-511`: every rate below target; score 63.8. Proposal: an improvement plan.
- `VEN-537`: every rate on target, and a goods receipt recorded by the employee who raised the order: a control point. Proposal: a control point first.
- `VEN-512`: the goods receipt and the delivery note give a different date, and the score is 78.5 one way and 98.5 the other: disagree. Proposal: the records disagree.
- `VEN-501`: the company moved a promised date, and the score is 89.7 against the promised date and 99.7 against the date it asked for: rules silent. Proposal: the rules do not cover it.
- `VEN-599`: the register holds no such vendor. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The category manager decides the scorecard's action, settles a disagreement between the goods receipt and the delivery note, and decides which date counts where the company moved a promised date. The agent decides nothing, judges no one and changes nothing.
