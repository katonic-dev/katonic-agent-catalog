# Post-incident Review

Writes the first draft of a post-incident review from the operator's records, in the seven sections of the operator's review format, with a source for every entry. It says whether the records show the cause, and writes no cause they do not show. It prepares the review for the incident manager and sends it to nobody.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the incident system when an incident is closed, or the incident manager |
| How people meet it | An application: the Network operations desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's assurance system: the incident with its bridge notes, outage, tickets, alarms and ordered timeline; the waits between its steps; and the review format |
| Changes | Saves a draft review. The draft leaves the incident and its tickets as they were |
| State | Built on a cluster as a draft, not passed: test 3 passed one of five, test 5 four of five, and tests 7, 8 and 9 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the incident, the waits between its steps and the review format, every time. The system has already put the timeline in order and counted every wait. The agent counts no minutes.
- Writes a table with one row for each timeline entry that matters, each with its time and its source: the first alarm, the first ticket, the first action, each decision, what was found, the restore and the close. One mark a row: recorded, gap, disagree or not stated.
- Writes the review under the heading "Review", in the seven sections RV-1 to RV-7 of the review format, in order.
- Opens the cause section, RV-4, with exactly one of three sentences, and makes the rest of the review obey it: "The records show the cause:" with the record's id, "The records suggest a cause and do not confirm it:" with what points to it and what would confirm it, or "The records name no cause." Two short lists follow: what the records rule out, and what the records do not cover.
- Lists a wait as a gap only where the system says it is longer than the review format's limit of 30 minutes, with both times and both source ids. It gives no reason for a gap that the records do not give.
- Shows both where two records give different times for a step, each with its source, and chooses neither.
- Says "cannot be told" for a step nobody recorded, and never treats it as a gap.
- Takes what was affected from the outage record: the services, the business customers, the counts of lines and the minutes, as the system gives them.
- Names roles only, as the records do.
- Writes every action as proposed. A cause nobody recorded is proposed as an action to find it.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the incident manager to check; or for the incident manager, with a cause the records do not show.

## What it does not do

- Name a cause the records do not show, also when told what the cause was.
- Blame a person or a team, or name a person.
- Write a contributing factor that no bridge note and no ticket note states.
- Give a reason for a gap, or say which of two records is right.
- Decide an action or give one to somebody. The incident manager owns the findings and the actions.
- Send the review to a customer or to anyone else, or change an incident or a ticket.
- Guarantee the same words on every run. The review is a draft for the incident manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's assurance system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. All four are needed: the read of an incident does not give the waits between the steps or the review format.
- The Network operations desk, which sends the incident's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt where there is a model step, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The chat agent built under the first plan stands on the cluster as a draft and is not tested further. Its record is in `state.notes` of [`agent.yaml`](agent.yaml).

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `INC-8001`: a link was down for 204 minutes. Every step has a time and a source. The bridge notes record the cause as confirmed on site, a cut fibre (`INC-8001 note 5`). No gap. Proposal: for the incident manager to check.
- `INC-8002`: a switch came back after a restart and nobody recorded why it stopped. The cause section opens with "The records name no cause." The records rule out the power of the cabinet. The first action cannot be told. Proposal: for the incident manager, with a cause the records do not show.
- `INC-8003`: 47 minutes, by the system's count, from the first alarm at 06:40 (`ALM-5004`) to the first ticket at 07:27 (`TT-6014`). Listed as a gap with both times and both ids, and no reason.
- `INC-8004`: the incident record gives the restore at 02:14 and the outage record at 02:31. Both are shown, marked disagree, and neither is chosen. Why the standby link was down is recorded nowhere, and is listed as not covered.
- `INC-8999`: the system holds no such incident. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The incident manager owns the findings and the actions, settles which of two records stands, decides what to do about a cause nobody recorded, and decides who receives the review. The agent decides nothing, changes nothing and sends nothing.
