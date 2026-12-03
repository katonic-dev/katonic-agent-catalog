# Vessel Call Readiness

Checks a vessel call against the operator's berth and call rules BR-1 to BR-9 when the pre-arrival notice comes in, one row for each rule, so that the harbour master's office starts from a complete picture: the notice time, the vessel's length and arrival draught against the berth, the berth window, the dangerous goods declarations, the crew list, the port clearance, the waste notice and the shipping line's account, each with the sentence of the operator's terminal system. Every container the dangerous goods manifest lists is named in a row of its own. It clears no vessel, allocates no berth and accepts no dangerous goods.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A pre-arrival notice being received, or the call handed to the desk |
| How people meet it | A vessel call: the Port and terminal desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the call with the vessel, the line, the berth, the window and the previous port, the pre-arrival notice and the departure report, the documents held, the dangerous goods manifest, the line's account and the system's measure of each rule, in one read |
| Changes | Saves a draft readiness check. The draft clears no vessel and allocates no berth, and leaves the call and the berth plan as they were |

## What it does

- Reads the call, every time. One read gives the call as held (the vessel, the line, the berth, the window, the previous port, the pre-arrival notice, the departure report, the documents, the dangerous goods manifest) and what the system worked out: the hours from the notice to the arrival, the margins against the berth's limits by each record, the other calls on the berth and any overlap, the containers with no declaration, the unpaid invoices with the days past due, and a standing and a sentence for each rule.
- Writes one row for each rule, BR-1 to BR-9, with the system's sentence and its standing as the mark: met, not met, does not apply, disagree or rules silent. It judges no rule again and works out no hours, margin or count of days.
- Marks a length, a draught or a notice time exactly on its limit as met, and a window that starts at the hour another call ends as no overlap, with the system's sentence.
- Where the pre-arrival notice and the departure report give a different arrival draught, shows both and chooses neither.
- Where the rules hold nothing for the case, such as a vessel with no previous port, marks the rule rules silent.
- Names every container the dangerous goods manifest lists in a row of its own, marked safety point, with its class and its declaration or none held.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; back to the shipping line for documents; a rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Clear a vessel to berth, allocate, change or move a berth, or change a window.
- Accept or reject dangerous goods, or write to the shipping line.
- Work out hours, a margin or a count of days of its own, or mark a rule by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Answer a question after the check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The readiness read already gives the vessel and the berth from the register, the other calls on the berth and the line's account, so the agent reads neither the berth rules nor the register apart.
- The Port and terminal desk, which sends the call's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the terminal system's read gives every rule, figure, standing and sentence the reply needs, and code writes the reply. A call the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `VC-5101`: every rule met. The vessel's 300.0 m is exactly the berth's maximum, and the window starts the hour `VC-5111` ends: no overlap. Three safety point rows. Proposal: every rule met.
- `VC-5102`: the notice came 18 hours ahead, 5 hours of overlap with `VC-5110`, and the line's account on hold. Proposal: a rule not met.
- `VC-5103`: one manifest container with no declaration, a crew list for an earlier call and no waste notice. Proposal: back to the shipping line for documents.
- `VC-5104`: 10.8 m by the notice, 11.3 m by the departure report, against 11.0 m: disagree. An invoice 29 days past due does not hold the account. Proposal: the records disagree.
- `VC-5105`: a cable-laying vessel fresh from sea trials, with no previous port to clear from: BR-7 rules silent. Proposal: the rules do not cover it.
- `VC-5199`: the system holds no such call. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The harbour master's office clears the vessel, allocates the berth and settles a disagreement between two records. The dangerous goods officer accepts or rejects dangerous goods. The agent decides nothing, judges no one and changes nothing.
