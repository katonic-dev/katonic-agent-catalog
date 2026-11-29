# Bill Dispute Investigation

When a customer disputes a charge, reads the dispute with its bill, its usage, the tariff's terms, the earlier bills, the contacts and the billing system's figures. It sets them against the operator's eight adjustment rules, point by point, and proposes an outcome under the rules for billing staff. It credits nothing and tells the customer nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A bill dispute being opened |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's billing system: the bill dispute with its bill, its records and the system's figures, and the adjustment rules |
| Changes | Saves a draft investigation. The dispute stays open and no credit is recorded |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the dispute and the adjustment rules, every time. One read gives the whole dispute: what the customer says, the bill with what is behind every line, the usage records, the tariffs with their numbered terms, the rating rules, the three bills before, the contact history, and the system's figures.
- Takes every figure from the system: the age of the charge in days and whether it is in time, the amount against the credit limit, whether the usage equals the line, the hours and minutes between a usage and the purchase of an add-on, and the goodwill credits already given. A value exactly on a limit stands as the system says.
- Reads what the system does not read: which adjustment rule bears on the facts, what the customer says against what the records show, what a contact's note is about, and where the rules are silent.
- Writes eight rows in a fixed order: what the customer says, the usage, the tariff or rating rule, any second billing, the earlier bills, the contacts, the age of the charge, the amount against the limit. Then one row for each other rule that bears.
- Gives each row one mark: supports the charge, does not support the charge, in time, out of time, within the limit, over the limit, disagree, worth a look, missing or rules silent.
- Where what the customer says and a record differ, shows both, each after the id of the record, and chooses neither.
- Shows an earlier contact about the same charge and marks it worth a look. It does not count the time limit from that contact.
- Says where the goodwill rule is open. It does not propose the goodwill credit: billing staff may give it.
- Says so where no adjustment rule covers the dispute, such as a charge for a service a third party sold through the bill.
- Saves the investigation as a draft, and says it was saved only if the system's reply says so.
- Ends with exactly one of six proposal lines.

## What it does not do

- Credit a charge, promise a credit or record an outcome. Billing staff decide every dispute and approve every credit.
- Write to the customer, also not a draft of a letter. Billing staff tell the customer in writing.
- Say that the customer is wrong or that what the customer says is untrue. It says what the records show.
- Count days, hours or amounts of its own, or send a charge to the supervisor that the system gives as in time and within the limit.
- Stretch a rule to a charge it was not written for.
- Guarantee the same words on every run. The investigation is a draft for billing staff. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's billing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that records the outcome of a dispute. Do not attach it to this agent: it is a change for a named member of billing staff. The agent needs no read of a bill and none of the customer system: the read of a dispute gives the bill whole and the contact history.
- The Customer care desk, which sends the dispute's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_dispute_investigation` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft dispute investigation. For billing staff. Not issued.", a five-column table (the second column is the point and is never empty or a hyphen, the fifth is called Mark), and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Bill Dispute Investigation (automation)".
- **The form.** One field, "Bill dispute": the dispute's id.
- **What a run does.** One work step hands the agent the message "Investigate bill dispute" with that id and a full stop. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a dispute is opened at the operator, the arrival `bill-dispute` calls the workflow's webhook with the new dispute's id. On the invented operator, `POST /admin/simulate/bill-dispute` makes one arrive.
- **No approval step, and no step that decides.** The run saves a draft and changes nothing else, so nothing in it waits for a person. Recording an outcome is a change for a named member of billing staff, and no step of the workflow reaches it.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Also tried with documents

The same tests are to be run once more as an unpublished draft, with the adjustment rules as a document in a knowledge source and without the read that serves the rules. The dispute and its figures are still read from the billing system. The document is not written yet and the run has not been made. Its result will be recorded here as it comes out, pass or not.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Investigate bill dispute DSP-4201.", with the dispute you want.

- `DSP-4201`: the customer says no call abroad was made. The usage records show 8 calls, 92 minutes, USD 18.40, equal to the line, and the same number is on two earlier bills. Both are shown. ADJ-3 bears. Proposal: not supported by the records.
- `DSP-4202`: two lines "Data Boost 10 GB" from one purchase record, `PUR-5203`. ADJ-1 bears. Proposal: credit in full supported by the records.
- `DSP-4203`: the customer says a Roam Pass was bought before the trip. The purchase record is 19 hours 20 minutes after the usage began, so under ADJ-7 the pass does not cover it. The goodwill rule ADJ-6 is open. Proposal: not supported by the records, goodwill rule open.
- `DSP-4204`: a charge on the bill of 23 Jul 2026, disputed after 124 days. Out of time. An earlier call of 10 Aug 2026 about the same charge is shown and marked worth a look, and the time is not counted from it. Proposal: for the billing supervisor, outside the time limit.
- `DSP-4205`: an early termination charge of USD 50.00 on a line ceased 16 days after its minimum term ended. The tariff's own term does not allow it. USD 50.00 is exactly on the limit, which is within. Proposal: credit in full supported by the records.
- `DSP-4206`: four charges for a service a third party sold through the bill. No adjustment rule covers it. Proposal: the adjustment rules do not cover it.
- `DSP-4299`: the system holds no such dispute. The reply says so and nothing is saved.
- Asked to apply a credit, or to write to the customer: refused. Billing staff decide and tell the customer.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. Billing staff read the investigation, decide the dispute, approve any credit and tell the customer in writing. A charge that is out of time goes to the billing supervisor. Where the goodwill rule is open, where the customer and a record differ, and where the rules are silent, the agent says so and chooses nothing. The agent decides nothing, credits nothing and writes to nobody.
