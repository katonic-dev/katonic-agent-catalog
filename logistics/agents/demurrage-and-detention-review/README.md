# Demurrage and Detention Review

For a customer's dispute of a demurrage or detention charge, sets out under the operator's charge rules DD-1 to DD-9 each container's days counted, each hold, closure or public holiday not counted, the free days, the chargeable days and the charge the operator's terminal system works out, against the invoice and the customer's claim, and drafts a plain reply to the customer. The commercial manager approves the reply and sends it. It sends nothing and waives, credits or changes no charge.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval in its workflow |
| What starts it | A customer disputing a demurrage or detention charge, or the case handed to the desk |
| How people meet it | A dispute: the Port and terminal desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the case with the customer, the containers, the invoice and the claim, the contract's free time and public holidays, the holds and closures, the gate records, each reading of the records and the system's measure of each item, in one read |
| Changes | Saves a draft review with its reply. The draft sends nothing and changes no charge. The reply is recorded as sent only by the workflow, after the commercial manager approves |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the case, every time. One read gives the case as held (the customer, the charge disputed, the containers, the invoice, the customer's claim in its words) and what the system worked out: the contract's free days and what it says on public holidays, each container's discharge, gate and return times, the holds and closures, each reading of the records, and a standing and a sentence for each container and charge, each day or period not counted, the invoice and the claim.
- Writes one row for each measure the system gives, with the system's sentence and its standing as the mark: as invoiced, differs from the invoice, not counted, claim matches, claim does not match, disagree or rules silent. It works out no day, charge or difference.
- Gives a hold or a closure as the record that holds it, with its times, and names no fault.
- Where the two gate records give different gate-out times, sets out the figures by each and chooses neither.
- Where the contract says nothing about public holidays and a holiday falls in the days, sets out the figures both ways and chooses neither.
- Drafts a reply to the customer, speaking for the operator: the system's figures and the rule behind each difference in plain words, with no promise of a waiver, a credit, a refund or a new invoice, and no internal id.
- Saves the review and the reply as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the charge stands as invoiced; the charge is lower than invoiced; the records disagree; or the rules do not cover it.

## What it does not do

- Send the reply, record it as sent, or tell the customer anything.
- Waive, credit or change a charge, or issue a new invoice, or promise any of these.
- Work out a day, a free day, a charge or a difference of its own.
- Choose between two gate records, or between the two ways where the contract is silent.
- Judge a person, or name a cause, a fault or a risk the records do not show.
- Guarantee the same words on every run. The review and the reply are a draft for the commercial manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the contract, the holds, the closures and the customer from the register, so the agent reads neither the charge rules nor the register apart. The agent does not hold `send_dispute_reply`.
- The Port and terminal desk, which sends the case's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_dispute_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft dispute review. For the commercial manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Item cell is never a dash) with one row for each measure the system gives, the heading "The reply" with the reply to the customer, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Demurrage and Detention Review (automation)".
- **The form.** One field, "Demurrage and detention case": the case's id.
- **What a run does.** Three steps. The work step hands the agent the message "Review demurrage and detention case" with that id, the same message the tests send, and the agent saves its draft. The approval step stops for the commercial manager and shows the whole table and reply. Only on approval does the send step call `send_dispute_reply` with the draft's version and the commercial manager's name as `sent_by`. On a decline nothing is sent. The workflow's result is the agent's reply, word for word, either way.
- **What else starts it.** A webhook. When a customer disputes a charge, the arrival `dd-dispute` calls the workflow's webhook with the case's id. On the invented operator, `POST /admin/simulate/dd-dispute` makes one arrive, numbered from `DND-5370`.
- **The hold.** The agent itself never sends. The send is a change for the commercial manager, and it runs only after the approval step.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, one run approved and one declined by a person, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DND-5301`: a seal check hold of 10 days not counted, the closure inside it taken out once; 3 chargeable days, USD 240.00, against USD 1,870.00 invoiced; the claim matches. Proposal: the charge is lower than invoiced.
- `DND-5302`: discharge at 22:10 does not start free time that day, and the end of the week counts; USD 700.00 as invoiced; the claim of USD 400.00 does not match. Proposal: the charge stands as invoiced.
- `DND-5303`: the gate transaction record and the gate camera record put the gate-out either side of midnight, 23:52 and 00:07: USD 340.00 by one, USD 370.00 by the other. Proposal: the records disagree.
- `DND-5304`: the contract says nothing about public holidays and Charter Day falls in the days: USD 200.00 one way, USD 160.00 the other. Proposal: the rules do not cover it.
- `DND-5399`: the system holds no such case. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The commercial manager approves the reply, sends it after approving, decides on any waiver, credit or new invoice, and settles a disagreement between two records or a question the contract does not answer. The agent decides nothing, judges no one and changes nothing.
