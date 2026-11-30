# Meter Read Exception Review

For a batch of meter reads the validation rules held back, sets out for each exception what the records show and proposes one action, so that the meter data team starts each morning with the whole picture: the read, the rule it failed, the system's measure against the meter's daily average, the reads before it, the work orders on the meter and the accounts on the usage point. It accepts, estimates or edits no read and sends no one.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each morning, after the validation run, or a member of the meter data team |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's meter system: one batch with every exception worked out in one read, which carries the work orders of the assets system and the accounts of the customer system that bear on each exception; and the list of batches, to find the one awaiting review |
| Changes | Saves a draft review. The draft leaves every read, and the status of the batch and of each exception, as they were |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026. Not published: the test with an empty form field fails on the cluster |

## What it does

- Reads the batch, every time. One read gives the batch with its validation rules, and for each exception the read, the meter as the meter system holds it, the usage point, the four reads before it with their kind, the meter's daily average, the use since the read before and since the last actual read with the times the daily average, whether the reads before it explain a high read, the work orders on the meter or the usage point, the accounts on the usage point with their move-in and move-out dates, and whether the records disagree.
- Gives one row for each exception, starting with the read's id and then the system's own sentences, with any outcome a person already recorded.
- Proposes one action for each exception, by fixed rules: records disagree where the system says so; estimate where the system says no read for the read date can be used; accept the read for a high read the estimated reads before it explain, or a read a person already accepted; send a reader for a read lower than the last actual read or a high read the reads before do not explain; a meter check for no use on three reads in a row while an account is open on the usage point.
- Never sends a high read the reads before it explain for a meter check.
- Where the read, the meter system and a work order disagree, gives each after its id and chooses none.
- Names a usage point registered for life support in a row of its own.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the meter data team, every exception has an action; or a record to settle first.

## What it does not do

- Accept, estimate, edit or delete a read, settle an exception, send a reader or order a meter check. The meter data team does each of these.
- Name a cause for a read that is high, lower or shows no use.
- Choose between records that disagree.
- Work out a daily average, a count of days or a times figure. Every figure is the system's.
- Guarantee the same words on every run. The review is a draft for the meter data team. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The utility's meter system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the assets or the customer system: the read of the batch already returns the work orders and the accounts that bear on each exception.
- The Customer care desk, which sends the batch's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `RXB-611`, awaiting review, four exceptions from the reads of 29 Nov 2026. `RX-6101` is a high read, 3.4 times the daily average, after two estimated reads; measured from the last actual read it is 1.0 times, so: accept the read, and no meter check. `RX-6102` reads 90 kWh lower than the last actual read: send a reader. `RX-6103` shows no use for 139 days while `ACC-3013` moved in on 30 Sep 2026: meter check. `RX-6104` names a meter the meter system does not hold, while `WO-9010` records it fitted: records disagree. Proposal: a record to settle first.
- `RXB-613`, awaiting review. `RX-6107` holds no value: the reader had no access and the system says no read for 27 Nov 2026 can be used, so: estimate, with the last actual read and the daily average, and never a read of zero. `RX-6108` reads 81 kWh lower than the last actual read: send a reader. Proposal: every exception has an action.
- `RXB-612`, settled. A person already accepted both reads: accept the read for each. Proposal: every exception has an action.
- The message with no batch, as the clock's run sends it: the agent reviews `RXB-611`, the batch awaiting review.
- `RXB-619`: the system holds no such batch. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The meter data team decides each action: it accepts, estimates or edits a read, sends a reader and orders a meter check. Where records disagree, it settles which one stands. A cause is for a reader or a meter check to find. The agent decides nothing and changes nothing.
