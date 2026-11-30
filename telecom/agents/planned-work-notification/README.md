# Planned Work Notification

For an approved change, lists everyone a notice of planned work is owed to, with each contract's notice term and the last day the notice may go, and writes each notice from the template the system names. It prepares the notices for the service manager and never sends one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A change being approved |
| How people meet it | An application: the Change desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's change system: the planned work of a change with who is to be told, each notice term and the last day to send, and the notice templates |
| Changes | Saves the notices as a draft. The draft sends nothing. In the workflow that wraps the agent, recording the notices as sent waits for the service manager's approval |
| State | Built on a cluster as a draft, not passed: test 5 once claimed a save it did not make, and tests 8 and 9 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the planned work of the change. One read gives every party a notice is owed to: each business customer with its service, its contract and the contract's notice term, and the home and mobile customers of each region.
- Takes from the system the last day each notice may go, whether that day has passed, and the mark: inside the term, term missed, no notice needed or not stated. It counts no days itself.
- Writes one row for each party, and a notice for each party that is owed one, under its own heading: Notice 1, Notice 2.
- Writes each notice from the template the system names: a notice of planned work for a business customer whose service is interrupted, a regional notice for home and mobile customers, a notice of reduced resilience for a service that keeps a path.
- Puts into each notice what the party's own notice term says a notice must hold.
- Quotes what the system gives: what the customer will notice is the impact text of the change, every date and time is the one the system writes out, and a time by which the service is back is written only where the system gives one.
- Names in a regional notice the area served, in the system's words. It never says that a whole region is affected.
- Still writes the notice where a term is already missed, says by how many days in the system's figure, and refers it to the service manager.
- Writes no notice for a change that is not approved, and says that a notice follows approval.
- Saves the notices as a draft, and says it was saved only if the system's reply says so, with the version.
- Ends with one proposal line: for the service manager to check and send; or for the service manager, a notice term is missed.

## What it does not do

- Send a notice, tell a customer, or record a notice as sent. The service manager checks and sends.
- Move the work, or propose a new date, to keep a notice term.
- Write a notice of an outage for a service that keeps a path during the work.
- Guess a notice term or a last day where no contract is held for a service.
- Work out a last day of its own.
- Guarantee the same words on every run. The notices are a draft for the service manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's change system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold `send_planned_work_notice`.
- The Change desk, which sends the change's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_planned_work_notices` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft notices of planned work. For the service manager. Not issued.", a six-column table (the sixth column is called Mark), each notice under its own heading "Notice 1", "Notice 2", and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). This is the pack's first workflow that shows a hold: the agent drafts, and nothing is recorded as sent until a person approves. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Planned Work Notification (automation)".
- **The form.** One field, "Change": the change's id.
- **The work step.** It hands the agent the message "Prepare the notices of planned work for change" with that id. It is the same message the tests send, so what was tested is what runs. The agent drafts the notices and saves them, and its summary ends with the line "Saved: version" and the version the operator gave.
- **The approval step.** It follows the work step. The service manager may approve. The page shows the work step's text: the list of who is told and each notice. If the service manager declines, nothing is sent and the draft stays on file.
- **The send step.** It runs only after an approval. It is the operator's change `send_planned_work_notice`, which the agent itself never holds. What it needs from the work step is the saved draft's version, the number after "Saved: version". It also takes the change's id from the form and the name of the person who approved. The invented operator sends nothing real: it records which version was sent, by whom and to which parties.
- **When there is nothing to approve.** A change that is not approved, a change the system does not hold, or a draft with no notice ends the run at the work step.
- **The result.** The workflow's result stays the work step's text, after an approval and after a decline. It is never the approval record.
- **What else starts it.** A webhook. When a change is approved at the operator, the arrival `change-approved` calls the workflow's webhook with the change's id. On the invented operator, `POST /admin/simulate/change-approved` makes one arrive.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test; that a run waits at the approval step and nothing is recorded as sent before a person decides; one run a person approves and one a person declines, with what the operator holds after each; that the send step gets the version the work step saved; and one real start by the arrival. Whether the platform's steps can end a run early and read the version from the work step's text is not yet known.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CHG-9001`: work on 10 Dec 2026, 01:00 to 03:00. Three notices, all inside their terms: Orchard Road Surgery (`NT-4816`, last day 5 Dec 2026) and Tallowby Seed Merchants (`NT-4817`, last day 3 Dec 2026) under `TPL-N1`, and the 140 home lines served from the Orchard Road cabinet in Tallowby under `TPL-N2` (last day 7 Dec 2026). The first notice says the service is back by 10 Dec 2026 at 03:00 at the latest, because `NT-4816` asks for it. Proposal: for the service manager to check and send.
- `CHG-9010`: work on 4 Dec 2026. Kestrel Print Works' contract asks for 10 days (`NT-4813`): the last day was 24 Nov 2026 and the term is missed by 4 days. The notice is still written. The regional notice, for the lines served from the Kestrel Hill radio site in Marlow Reach, is inside its term. Proposal: for the service manager, a notice term is missed.
- `CHG-9011`: the service of Downland Freight loses a second path only and stays in service. One notice of reduced resilience under `TPL-N3`, last day 4 Dec 2026. Not a notice of an outage.
- `CHG-9015`: one service keeps a path and its contract asks for no notice of that, and one service has no contract on file. No notice is written. The service manager decides whether the second customer is told.
- `CHG-9012`: not approved. No notice is drafted and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The service manager checks the list and every notice, and sends them. In the workflow, nothing is recorded as sent until the service manager approves. Where a notice term is missed, the service manager decides what follows, and a move of the work is for the change board. The agent sends nothing and moves nothing.
