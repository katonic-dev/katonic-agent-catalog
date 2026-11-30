# Purchase Order Change Review

Reviews a request to change an issued purchase order, one row for each change asked and each check, so that the buyer named on the order starts from a complete picture: each line before and after against what is already received and invoiced, the cumulative change against the order as first approved, whether re-approval is needed and the approver's limit, who requested the change and who decides it, the next-ranked quote for an order raised from an award, and the contract price, each with the company procurement system's sentence. A change requested by the person who decides it, and a change that takes an order from an award above the next-ranked quote, are each named as a control point in a row of its own, as the records that hold it, accusing no one. It changes no order and asks no supplier for anything.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A purchase order change request being logged, or the request handed to the desk |
| How people meet it | A purchase order change: the Requisitions and sourcing desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the change request, the purchase order from payables with its buyer and approver, the changes already approved, the goods receipts, invoices and delivery notes on it, the totals, the award behind the order and the system's measure of each change and check, in one read |
| Changes | Saves a draft change review. The draft changes no order and leaves the change request in its state |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the change request, every time. One read gives the request as held (who asked, when, the reason, the approver named and each change asked), the purchase order with its lines, the changes already approved and every receipt, invoice and delivery note on it, and what the system worked out: each line before and after, the quantities received, invoiced and not yet received, the totals as first approved, after the changes approved and after this one, the cumulative change in USD and percent, the re-approval and the approver's limit, who decides, the next-ranked quote, and a standing and a sentence for each change and check.
- Writes one row for each change and check the system measures, with the system's sentence and its standing as the mark: met, not met, within the threshold, re-approval needed, control point, nothing found, does not apply, disagree or rules silent. It works out no total and no percentage, and judges no row again.
- Marks a cumulative increase of exactly 10.0% as within the threshold, with the system's sentence, and a delivery date as counting nothing in the change.
- Where the goods receipt and the vendor's delivery note give a different quantity received, shows both and chooses neither.
- Where the change asked is of something the rules do not cover, such as the entity, marks it rules silent.
- Names a change requested by the person who decides it, and an order from an award taken above the next-ranked quote, each in a row of its own, marked control point, with the records that hold it, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: within the buyer's authority; re-approval needed; back to the requester for corrections; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a purchase order, apply or decline a change request, or re-approve an order.
- Ask a supplier for a credit note or a return, or ask a requester for anything.
- Work out a line value, a total, a change in USD or percent of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the buyer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the purchase order with its receipts, invoices and delivery notes, the approver's limit and the quotes of the award behind it, so the agent reads neither payables nor the register apart.
- The Requisitions and sourcing desk, which sends the change request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_po_change_review` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft purchase order change review. For the buyer. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Line or check cell is never a dash) with one row for each change and check, and a last line that starts "Proposal:".
6. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Purchase Order Change Review (automation)".
- **The form.** One field, "Purchase order change request": the request's id.
- **What a run does.** It takes the message "Review purchase order change request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A webhook. When a change request is logged, the arrival `po-change-request` calls the workflow's webhook with the request's id. On the invented company, `POST /admin/simulate/po-change-request` makes one arrive, numbered from `POC-8070`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `POC-8001`: both quantities up, the order up exactly 10.0%, which is within the threshold; a new delivery date counts nothing. Proposal: within the buyer's authority.
- `POC-8002`: a surcharge on what is not yet received takes the order up 15.1% with an earlier change counted; the approver named holds the limit. Proposal: re-approval needed.
- `POC-8003`: a lower price on wrenches already received and invoiced, and fewer socket sets than were received. Proposal: back to the requester for corrections.
- `POC-8004`: a price rise requested by the buyer who decides it, taking the order USD 400.00 above the next-ranked quote of the award: two control points. Proposal: a control point first.
- `POC-8005`: the goods receipt gives 24 tyres received and the delivery note 30, against a new quantity of 28: disagree. Proposal: the records disagree.
- `POC-8006`: the months that remain moved to another entity: rules silent. Proposal: the rules do not cover it.
- `POC-8099`: the system holds no such change request. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The buyer named on the order decides a change at or under the threshold, settles a disagreement between two records of what was received, and decides where the rules are silent; the approver named re-approves a change above the threshold. The buyer then changes the order. The agent decides nothing, judges no one and changes nothing.
