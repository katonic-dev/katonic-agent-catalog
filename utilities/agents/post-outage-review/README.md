# Post-outage Review

For a restored outage, sets out the timeline from the utility's records, lists the gaps the system finds against the notice rules and the estimates, and drafts the review in the utility's review format, so that the network operations manager comes to the review meeting with the whole record. It gives a cause only as the crew recorded it and records nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call when an outage is restored, or a person starting it by hand |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the whole timeline of an outage with the review format, in one read |
| Changes | Saves a draft review. The draft leaves the outage as it was and records no cause |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026 and published. Passes every test the workflow answers five runs in a row; not yet started from Automations or by its trigger |

## What it does

- Reads the timeline of the outage, every time. One read gives every timed event in order with its source and the system's mark, the restoration steps with the customer minutes, the minutes to the first notice and to each life-support call, each estimate against the time supply came back, the gaps, the crew's recorded cause and the review format.
- Writes one row for each timed event, with the system's mark: recorded or gap. A gap carries the system's sentence and figure.
- Gives each life-support or priority call a row of its own, with the system's minutes from the start. A call within the rule is no gap.
- Gives the customer minutes interrupted as the system sums them. It adds up nothing itself.
- Gives the cause only in the system's sentence: as the crew recorded it, or that the records name no cause, with the crew's report.
- Drafts the review in the eight sections of the format, ending with plain questions for the meeting: no blame and no cause the records do not show.
- Says an outage that is not restored gets no review yet, and saves nothing.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the network operations manager, ready for the review meeting; or for the network operations manager, the records name no cause.

## What it does not do

- Name a cause of its own, or turn a crew's report of what it found into a cause.
- Say that a crew, a device or a person was at fault.
- Record or change a cause, change or close an outage, or book the review meeting.
- Count minutes or customers. Every figure is the system's.
- Guarantee the same words on every run. The review is a draft for the network operations manager. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The timeline's read already carries the review format.
- The Outage and field desk, which sends the outage's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `OUT-7004`: the recloser `REC-1211` locked out on 27 Nov 2026 at 16:20 and supply was fully back at 19:40. Customer minutes interrupted 57,130, the system's sum. Two gaps of 70 minutes each: the life-support call to `UP-4117` (NR-2 asks for 30) and the last 146 customers back after the estimate of 18:30. The call to `UP-4105`, 25 minutes after the start, is no gap. The cause as the crew recorded it: a branch on the overhead line at pole `PL-3307`. Proposal: ready for the review meeting.
- `OUT-7007`: a lockout of `REC-1311` closed by the control room after 41 minutes. No gap. The crew's patrol found nothing, and the records name no cause. Proposal: the records name no cause.
- `OUT-7001`: not restored. A short reply, and nothing is saved.
- `OUT-7099`: the system holds no such outage. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The network operations manager decides what the review meeting takes up. The crew records the cause. The agent decides nothing and changes nothing.
