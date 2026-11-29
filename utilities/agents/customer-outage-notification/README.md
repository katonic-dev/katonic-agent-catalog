# Customer Outage Notification

For an outage, lists who must be told under the notice rules, with how each is told, the rule, the last time to send and the standing the system gives, and writes each notice and each life-support or priority phone call from the template the system names. It prepares the notices for the duty manager and never sends one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An outage being opened or changed, or handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the whole notice case of an outage in one read, with the notice rules and templates |
| Changes | Saves the notices as a draft. The draft sends nothing. In the workflow that wraps the agent, recording the notices as sent waits for the duty manager's approval |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the notice case of the outage. One read gives who is affected, the life-support and priority customers by name, the estimates with the minutes each moved, the notices and calls already recorded, a measure for each notice rule, and the rows: who is to be told, how, under which rule, the last time to send and the standing.
- Writes one row for each row the system gives, with the system's standing as the mark: due now, inside the term, term missed, no notice needed or not stated. It counts no minutes and no working days itself.
- Gives every life-support or priority customer a row of its own and drafts the phone call to it.
- Writes each notice from the template the system names, as the text the system gives for its row with every gap already worked out (the area, the times, the estimate held now or the next update, the work in words for customers, the bottled water point), word for word. It composes no value of its own.
- Still drafts the notices where a planned notice term is missed, and gives the system's last day and days past it.
- Drafts nothing for a restored outage, or for an outage whose customers cannot be told yet, and says why in the system's words.
- Saves the notices as a draft, and says it was saved only if the system's reply says so, with the version.
- Ends with one proposal line: for the duty manager to approve and send; for the duty manager, a notice term is missed; or for the duty manager, no area notice is needed.

## What it does not do

- Send a notice, make a phone call, or record a notice as sent. The duty manager approves and sends.
- Write a time by which supply will be back that the outage does not hold.
- Move planned work, or propose a new date, to keep a notice term.
- Work out a last time to send of its own.
- Guarantee the same words on every run. The notices are a draft for the duty manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold `send_outage_notices`.
- The Outage and field desk, which sends the outage's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_outage_notices` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft customer notices. For the duty manager. Not issued.", a six-column table (the sixth column is called Mark), the heading "The notices" with each notice on a line that starts "Notice 1", "Notice 2", and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). This is the pack's one workflow that shows a hold: the agent drafts, and nothing is recorded as sent until the duty manager approves. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Customer Outage Notification (automation)".
- **The form.** One field, "Outage": the outage's id.
- **The work step.** It hands the agent the message "Prepare the customer notices for outage" with that id. It is the same message the tests send, so what was tested is what runs. The agent drafts the notices and saves them, and its summary ends with the line "Saved: version" and the version the utility gave.
- **The approval step.** It follows the work step. The duty manager may approve. The page shows the work step's text: the table of who is told and each notice. If the duty manager declines, nothing is sent and the draft stays on file.
- **The send step.** It runs only after an approval. It is the utility's change `send_outage_notices`, which the agent itself never holds. What it needs from the work step is the saved draft's version, the number after "Saved: version". It also takes the outage's id from the form and, as `sent_by`, the name of the duty manager who approved. The invented utility sends nothing real: it records which version was sent, by whom and to which parties.
- **When there is nothing to approve.** An outage the system does not hold, a restored outage, an outage whose customers cannot be told yet, or a draft with no notice (a fault at one premises) ends the run at the work step.
- **The result.** The workflow's result stays the work step's text, after an approval and after a decline. It is never the approval record.
- **What else starts it.** A webhook. When the control room opens an outage at the utility, the arrival `outage` calls the workflow's webhook with the outage's id. On the invented utility, `POST /admin/simulate/outage` makes one arrive. Such an outage is a fault at one premises, so the run drafts no notice. The utility has no arrival for an outage that changes, such as an estimate that moves: the duty manager starts the workflow by hand for that.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test; that a run waits at the approval step and nothing is recorded as sent before a person decides; one run a person approves and one a person declines, with what the utility holds after each; that the send step gets the version the work step saved; and one real start by the arrival. Whether the platform's steps can end a run early and read the version from the work step's text is not yet known.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `OUT-7001`: an unplanned outage behind `REC-1211`. The life-support customers `UP-4105` and `UP-4117` have had no phone call: two rows due now under `NR-2`, last time 07:22. The estimate moved by 120 minutes, the system's figure, so an update to the 410 other customers is due now under `NR-3`. Proposal: for the duty manager to approve and send.
- `OUT-7005`: planned work on `TX-641` on 3 Dec 2026. The last day to send was 27 Nov 2026, and the term is missed for every row, the life-support customer `UP-4112` included. The notices are still drafted. Proposal: for the duty manager, a notice term is missed.
- `OUT-7006`: a water burst with no estimate. The notice gives the next update, 09:00 on 30 Nov 2026, and no restoration time. The priority customer `UP-4121` gets a phone call that gives the bottled water point, Kiln Street car park.
- `OUT-7008`: planned work on `TX-633`, inside its term, last day 4 Dec 2026. No life-support row.
- `OUT-7003`: a fault at one premises. No area notice; the customer care team calls the customer. Proposal: for the duty manager, no area notice is needed.
- `OUT-7002` and `OUT-7004`: no row to draft, because who is off supply cannot be told yet, or because supply is back. Nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The duty manager approves the notices and sends them after approving. In the workflow, nothing is recorded as sent until the duty manager approves. Where a notice term is missed, the duty manager decides what follows. The agent sends nothing and calls no one.
