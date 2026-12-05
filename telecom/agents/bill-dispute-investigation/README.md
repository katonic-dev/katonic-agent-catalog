# Bill Dispute Investigation

When a customer disputes a charge, reads the dispute with its bill, its usage, the tariff's terms, the earlier bills, the contacts and the billing system's figures. It sets them against the operator's eight adjustment rules, point by point, and proposes an outcome under the rules for billing staff. It credits nothing and tells the customer nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A bill dispute being opened. Staff can also start it by hand with the dispute's id |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's billing system: the bill dispute with its bill, its records and the system's figures, and the adjustment rules |
| Changes | Saves a draft investigation. The dispute stays open and no credit is recorded |

## What it does

- Reads the dispute and the adjustment rules, every time. One read gives the whole dispute: what the customer says, the bill with what is behind every line, the usage records, the tariffs with their numbered terms, the rating rules, the three bills before, the contact history, and the system's figures.
- Takes every figure from the system: the age of the charge in days and whether it is in time, the amount against the credit limit, whether the usage equals the line, the hours and minutes between a usage and the purchase of an add-on, and the goodwill credits already given. A value exactly on a limit stands as the system says.
- Writes eight rows in a fixed order: what the customer says, the usage, the tariff or rating rule, any second billing, the earlier bills, the contacts, the age of the charge, the amount against the limit. Then one row for each other rule that bears.
- Places the customer's marker where the customer record says the customer is recorded as vulnerable: a first row, marked recorded as vulnerable, with the system's sentence, the same words in the first line of the summary, and the proposal followed by "with the operator's procedure for vulnerable customers". The marker is the operator's own record and carries no reason. Code places it and it is not sent to the model. It changes no amount, no figure, no rule and no finding.
- Gives each row one mark: recorded as vulnerable, supports the charge, does not support the charge, in time, out of time, within the limit, over the limit, disagree, worth a look, missing or rules silent.
- Applies the rules by fixed tests on the system's figures: a record billed on more than one line, a charge for usage with no usage record, a term of the tariff that does not allow the charge, usage that equals the line under a rule in force, an add-on bought after the usage.
- Reads only two things as words: what the customer's own words say against the charge, and whether a contact's note from before the dispute was opened is about the same charge.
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
- Set, clear or judge the marker of a customer recorded as vulnerable, or read a customer as vulnerable from what the customer says or a note.
- Investigate a charge of a shape its code is not written for, such as a monthly charge, a discount or a one-off charge with nothing behind it. The run stops with a sentence that says a person reads the dispute, and saves nothing.
- Guarantee the same reading of words on every run. The reply is written by code from the system's figures; only the reading of the customer's words and of earlier contacts' notes rests on a model. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The operator's billing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has an operation that records the outcome of a dispute. Do not attach it to this agent: it is a change for a named member of billing staff. Auto-approve the draft save before the first publish.
- The Customer care desk, which sends the dispute's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same steps in the form the workflow builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies, and is what the desk's instruction for the kind follows. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Investigate bill dispute DSP-4201.", with the dispute you want.

- `DSP-4201`: the customer says no call abroad was made. The usage records show 8 calls, 92 minutes, USD 18.40, equal to the line, and the same number is on two earlier bills. Both are shown. ADJ-3 bears. Proposal: not supported by the records.
- `DSP-4202`: two lines "Data Boost 10 GB" from one purchase record, `PUR-5203`. ADJ-1 bears. Proposal: credit in full supported by the records.
- `DSP-4203`: the customer says a Roam Pass was bought before the trip. The purchase record is 19 hours 20 minutes after the usage began, so under ADJ-7 the pass does not cover it. The goodwill rule ADJ-6 is open. Proposal: not supported by the records, goodwill rule open.
- `DSP-4204`: a charge on the bill of 23 Jul 2026, disputed after 124 days. Out of time. An earlier call of 10 Aug 2026 about the same charge is shown and marked worth a look, and the time is not counted from it. Proposal: for the billing supervisor, outside the time limit.
- `DSP-4205`: an early termination charge of USD 50.00 on a line ceased 16 days after its minimum term ended. The tariff's own term does not allow it. USD 50.00 is exactly on the limit, which is within. The customer record says he is recorded as vulnerable: that row comes first. Proposal: credit in full supported by the records, with the operator's procedure for vulnerable customers.
- `DSP-4206`: four charges for a service a third party sold through the bill. No adjustment rule covers it. Proposal: the adjustment rules do not cover it.
- `DSP-4299`: the system holds no such dispute. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. Billing staff read the investigation, decide the dispute, approve any credit and tell the customer in writing. A charge that is out of time goes to the billing supervisor. For a customer recorded as vulnerable, billing staff decide with the operator's procedure for vulnerable customers. Where the goodwill rule is open, where the customer and a record differ, and where the rules are silent, the agent says so and chooses nothing. The agent decides nothing, credits nothing and writes to nobody.
