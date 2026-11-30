# Trouble Ticket Enrichment

Sets out what the operator's records hold about a trouble ticket, so that the engineer who owns it starts with the whole picture: the alarms and where each one sits, the changes on the same equipment, what depends on it, the other open tickets and the similar past tickets. It names no cause as found and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A trouble ticket being opened, or handed to it |
| How people meet it | An application: the Network operations desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's assurance system: the trouble ticket with its whole case in one read |
| Changes | Saves a draft enrichment. The draft leaves the status and the notes of the ticket as they were |
| State | Built on a cluster as a draft, not passed: test 2 passed three of five, and tests 9 to 11 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the ticket, every time. One read gives the whole case: the ticket, the equipment and service it names, every alarm of the network in the window around the ticket, the changes on the same equipment, what depends on it, the other open tickets and the similar past tickets.
- Takes where each alarm sits from the system: on the ticket's equipment, at an end of its link, downstream, at the same site, or elsewhere. The first three are listed as related. An alarm at the same site of another kind is listed once as at the same site. An alarm elsewhere is left out.
- Names an alarm raised during planned work with the change's id, and never lists it as related.
- Keeps an alarm that fired many times as one row, with the system's count.
- Says "not in the alarm reference" where the reference does not hold an alarm's specific problem, and does not say what the alarm means.
- Puts a change that was carried out before the fault first among the points worth a look, with the system's count of hours, and never says it caused the fault.
- Lists apart a change that is approved and not carried out. An approved change is not a change that happened.
- Shows both where the ticket names one site and the alarms are at another, and chooses neither.
- Writes what depends on the equipment in the system's four groups: affected, with the alarm, outage or open ticket that proves it; checked, nothing found; changed in the window for another reason, with the change's id; not checked. Each affected service has a row of its own in the table, marked related, with its proof and the proof's id. To rest on the faulty equipment is "depends on it", never by itself "affected".
- Gives every count as the system gives it. It adds up nothing and counts no time.
- Saves the enrichment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the engineer who owns the ticket; or for the engineer, with a point that needs settling first. The second is used when two records disagree or something needed is missing.

## What it does not do

- Name a cause as found, or say which alarm is the root cause. It may say what a similar past ticket recorded as its cause, with that ticket's id. The engineer decides.
- Close a ticket, change its status or add a note to it.
- Run a test, or restart or change equipment.
- Call a service affected because it rests on the faulty equipment.
- Tell a customer anything.
- Guarantee the same words on every run. The summary is a draft for the engineer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's assurance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the inventory: the read of a ticket already returns the equipment, the service and what depends on them.
- The Network operations desk, which sends the ticket's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_ticket_enrichment` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft ticket summary. For the engineer who owns the ticket. Not issued.", a five-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Trouble Ticket Enrichment (automation)".
- **The form.** One field, "Trouble ticket": the ticket's id.
- **What a run does.** One work step hands the agent the message "Prepare the summary of trouble ticket" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a trouble ticket arrives at the operator, the arrival `trouble-ticket` calls the workflow's webhook with the new ticket's id. On the invented operator, `POST /admin/simulate/trouble-ticket` makes one arrive, numbered from `TT-6201`. Such a ticket has no alarm in its window, so its summary says so and ends with the proposal that has a point to settle first.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `TT-6001`: a business customer's connection is down. Five related alarms: one on the link `RES-2114`, two at its ends within 4 minutes, two downstream. One similar past ticket, `TT-6012`, whose recorded cause was a fibre cut. Two services affected, each in a row with its proof (`SVC-3001` by the ticket itself, `SVC-3003` by `ALM-5037`), one checked with nothing found, one block of 96 home lines not checked. Proposal: for the engineer who owns the ticket.
- `TT-6002`: the change `CHG-9020` ended 19 whole hours before the first alarm on the same router. It is first among the points worth a look, and the summary does not say it caused the fault. `CHG-9021` is approved and not carried out, and is listed apart.
- `TT-6003`: the ticket names the site `SIT-104` and both alarms are at `SIT-107`. Marked disagree, and neither is chosen. One alarm's specific problem is not in the alarm reference. Proposal: for the engineer, with a point that needs settling first.
- `TT-6004`: three related alarms, one of which fired 37 times and is one row. The door alarm of the site is listed once as at the same site. An alarm raised under `CHG-9022` is named with that change. A fan alarm in another region is left out. No service is affected.
- `TT-6005`: a customer reports slow service. No alarm in the window, no change, no similar ticket, and no service test on record. Marked missing. Proposal: for the engineer, with a point that needs settling first.
- `TT-6006`: a cabinet's line terminal does not respond. 212 home lines depend on it, as the system counts them, and no business customer.
- `TT-6999`: the system holds no such ticket. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The engineer who owns the ticket decides the cause and the fix, and closes the ticket. Where two records disagree, or something needed is missing, the engineer settles that first. An engineer decides whether to run a test. The agent decides nothing and changes nothing.
