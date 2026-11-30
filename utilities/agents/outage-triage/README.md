# Outage Triage

Sets out what the utility's records hold about an outage the control room has opened, so that the control room engineer starts with the whole picture: where the calls sit on the network, the device every call is fed through, the control system's events on it, what the meters at the calling premises report, the customers and life-support customers behind the device, and earlier outages on it. It names no cause and operates nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An outage being opened by the control room, or handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the whole triage case of an outage in one read, which carries what the network model and the meter system hold for it |
| Changes | Saves a draft triage. The draft leaves the outage's status, device and counts as they were |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026 and published. Passes every test the workflow answers five runs in a row; started from Work Room, Automations; not yet started by its event |

## What it does

- Reads the triage case of the outage, every time. One read gives the outage, every call, the calls grouped by feeder with the lowest device each group is fed through, the customers behind it as the network model counts them, the life-support customers behind it, the control system's device events on it and its path, the meter events at each calling premises, and earlier outages on the same device in the 90 days before.
- Gives one row for each group of calls, with the system's sentence for the group, and marks it related when more than one premises called, a meter agrees, or the control system has an event on the device.
- Gives each device event its own row, with the system's sentence and its count of minutes before the first call.
- Names every life-support or priority customer behind the device in a row of its own, with its premises and its calls.
- Takes each meter's standing from the system: agrees with the call, disagrees with it, or cannot be told. Where a call and a meter disagree, it shows both and chooses neither. A meter that sent no event says nothing either way about supply, and the triage says so.
- Lists an earlier outage on the same device as worth a look, with the cause its own crew recorded given as the record of that outage, never as the cause of this one.
- Leaves out of every count the transformers on the same feeder that are not behind the device, and says they are not counted.
- Saves the triage as a draft, with the likely device, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the control room, one likely device; more than one device; or a single premises.

## What it does not do

- Name a cause, or say which device or record is the cause. A cause is for the crew to record.
- Operate, open or close a device, send a crew or restore supply.
- Add up customers or count minutes. Every figure is the system's.
- Tell a customer anything. Customer Outage Notification drafts the notices.
- Guarantee the same words on every run. The triage is a draft for the control room engineer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the network model or the meter system: the triage read already returns what they hold for the outage.
- The Outage and field desk, which sends the outage's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_outage_triage` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft outage triage. For the control room engineer. Not issued.", a five-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
5. The eight tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Outage Triage (automation)".
- **The form.** One field, "Outage": the outage's id.
- **What a run does.** One work step hands the agent the message "Triage outage" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When the control room opens an outage at the utility, the arrival `outage` calls the workflow's webhook with the new outage's id. On the invented utility, `POST /admin/simulate/outage` makes one arrive, numbered from `OUT-7051`. Such an outage comes from one call at one premises, so its triage reads it as a single premises. The same arrival starts Customer Outage Notification.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `OUT-7001`: nine calls from eight premises on the Mill Cross feeder, every one fed through the recloser `REC-1211`, which locked out at 06:52 (`SCE-7301`). 412 customers are behind it, and two life-support customers, `UP-4105` and `UP-4117`, each in a row of its own. Three meters sent a last gasp at 06:52. The earlier outage `OUT-7004` on the same recloser is worth a look, with its crew's cause as its own record. `TX-624`, on the same feeder and not behind the recloser, is not counted. Proposal: one likely device.
- `OUT-7002`: calls on two feeders with no device in common. `TX-631` is related for the Tanner Row calls. At Chandlers Walk the call and the meter disagree: both are shown. Proposal: more than one device.
- `OUT-7003`: one call from one premises, no device event, and the meter reports power present. Proposal: a single premises.
- `OUT-7099`: the system holds no such outage. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The control room engineer decides which device to look at, sends the crews and restores supply. Where a call and a meter disagree, the engineer settles it. A cause is for the crew to record. The agent decides nothing and changes nothing.
