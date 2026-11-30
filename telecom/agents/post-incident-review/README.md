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

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the four tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_incident_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft post-incident review. For the incident manager. Not issued.", a five-column table (the fifth column is called Mark; the Time cell of a row with no time holds "no time recorded", never "-", because the desk drops a row whose second cell is a dash), the heading "Review" with the seven sections, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Post-incident Review (automation)".
- **The form.** One field, "Incident": the incident's id.
- **What a run does.** One work step hands the agent the message "Prepare the post-incident review of incident" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call. The incident system calls the workflow with the incident's id when an incident is closed. The invented operator cannot show this: it has no arrival for a closed incident, and sends nothing when one is closed. On a cluster the call is made by hand, once, to check it.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one start by a call made by hand.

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
