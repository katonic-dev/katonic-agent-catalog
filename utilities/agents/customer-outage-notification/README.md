# Customer Outage Notification

For an outage, lists who must be told under the notice rules, with how each is told, the rule, the last time to send and the standing the system gives, and writes each notice and each life-support or priority phone call from the template the system names. It prepares the notices for the duty manager and never sends one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An outage being opened or changed, or handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the whole notice case of an outage in one read, with the notice rules and templates |
| Changes | Saves the notices as a draft. The draft sends nothing. In the workflow that wraps the agent, recording the notices as sent waits for the duty manager's approval |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026 and published. Passes every test the workflow answers five runs in a row; a person's approval and decline of a run are not yet done; not yet started by its event |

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

- No model: the workflow has no model step.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold `send_outage_notices`.
- The Outage and field desk, which sends the outage's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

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
