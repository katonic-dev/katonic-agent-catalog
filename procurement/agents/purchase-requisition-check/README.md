# Purchase Requisition Check

Checks a purchase requisition when it is submitted, one row for each line and each check, so that the approver named on the requisition starts from a complete picture: the catalogue and contract prices against the price asked, the contract's supplier, the budget left on the cost centre, the quotes the value needs, the approver's purchase order limit and place in the requester's management line, a split requisition, and the supplier in the register, each with the company procurement system's sentence. An approver who is the requester, and a split requisition, are each named as a control point in a row of its own, as the records that hold it, accusing no one. It approves nothing, raises no purchase order and asks no supplier for anything.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A purchase requisition being submitted, or the requisition handed to the desk |
| How people meet it | A purchase requisition: the Requisitions and sourcing desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the requisition with its requester, approver, supplier, lines and quotes, the catalogue and contract prices, the purchasing budget, the approver's limit, the split check and the system's measure of each line and check, in one read |
| Changes | Saves a draft requisition check. The draft approves nothing and leaves the requisition in its state |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the requisition, every time. One read gives the requisition as held (the requester from the register, the time submitted, the approver named, the supplier proposed, the lines and the quotes attached) and what the system worked out: the line values, every catalogue and contract price held for each item with the difference, the total, the budget left before and after, the quotes needed and held, the approver's limit on the date submitted, the management line, the split check over 14 days, the supplier in the register, and a standing and a sentence for each line and check.
- Writes one row for each line and check the system measures, with the system's sentence and its standing as the mark: met, within, not met, over, control point, nothing found, does not apply, disagree or rules silent. It judges no row again and works out no price difference, budget or count of quotes.
- Marks a total exactly equal to the budget left as within, with the system's sentence.
- Where the catalogue and a contract price line give a different price for the same item, shows both and chooses neither.
- Where a charge recurs by the month, gives every figure by the month and by the term and marks those rows rules silent.
- Names an approver who is the requester, and a split requisition, each in a row of its own, marked control point, with the records that hold it, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to approve; back to the requester for corrections; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve or reject a requisition, raise or change a purchase order, or choose a supplier.
- Ask a supplier for a quote or a price, or ask a requester for anything.
- Work out a price difference, a percentage, a budget left or the quotes needed of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the approver. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the requester and approver from the register, the catalogue and contract prices, the budget and the other requisitions of the split check, so the agent reads neither the register nor the budget apart.
- The Requisitions and sourcing desk, which sends the requisition's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_purchase_requisition_check` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft requisition check. For the approver. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Line or check cell is never a dash) with one row for each line and check, and a last line that starts "Proposal:".
6. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Purchase Requisition Check (automation)".
- **The form.** One field, "Purchase requisition": the requisition's id.
- **What a run does.** It takes the message "Check purchase requisition" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A webhook. When a requisition is submitted, the arrival `purchase-requisition` calls the workflow's webhook with the requisition's id. On the invented company, `POST /admin/simulate/purchase-requisition` makes one arrive, numbered from `PRQ-7670`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PRQ-7601`: two lines at the contract price from the contract's supplier, and a total exactly the USD 5,000.00 left on the budget, which is within. Proposal: ready to approve.
- `PRQ-7602`: beam lock pins USD 4.50 a box above the catalogue, and one quote held where USD 8,700.00 priced by quote needs three. Proposal: back to the requester for corrections.
- `PRQ-7603`: the approver named is the requester, and with `PRQ-7613` four days earlier a split requisition, together USD 9,450.00: two control points. Proposal: a control point first.
- `PRQ-7604`: an isolation valve below the catalogue price and above the contract price: disagree. Proposal: the records disagree.
- `PRQ-7605`: a software subscription by the month for 24 months, within the budget by the month and over it by the term: rules silent. Proposal: the rules do not cover it.
- `PRQ-7699`: the system holds no such requisition. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The approver named on the requisition approves it, settles a disagreement between the catalogue and a contract price, and decides where the rules are silent. A buyer then sources it. The agent decides nothing, judges no one and changes nothing.
