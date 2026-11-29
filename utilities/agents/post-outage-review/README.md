# Post-outage Review

For a restored outage, sets out the timeline from the utility's records, lists the gaps the system finds against the notice rules and the estimates, and drafts the review in the utility's review format, so that the network operations manager comes to the review meeting with the whole record. It gives a cause only as the crew recorded it and records nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call when an outage is restored, or a person starting it by hand |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the whole timeline of an outage with the review format, in one read |
| Changes | Saves a draft review. The draft leaves the outage as it was and records no cause |
| State | Written. Not yet built on a cluster |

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

- A model for the Reasoning tier.
- The utility's outage system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The timeline's read already carries the review format.
- The Outage and field desk, which sends the outage's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_post_outage_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft post-outage review. For the network operations manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark), the heading "The review" with the eight sections of the format, and a last line that starts "Proposal:".
5. The eight tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Post-outage Review (automation)".
- **The form.** One field, "Outage": the outage's id.
- **What a run does.** One work step hands the agent the message "Prepare the post-outage review of outage" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call from the outage system when an outage is restored. The invented utility makes no such call and has no arrival for a restored outage, so the call is checked by making it by hand once.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one start by a call made by hand.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `OUT-7004`: the recloser `REC-1211` locked out on 27 Nov 2026 at 16:20 and supply was fully back at 19:40. Customer minutes interrupted 57,130, the system's sum. Two gaps of 70 minutes each: the life-support call to `UP-4117` (NR-2 asks for 30) and the last 146 customers back after the estimate of 18:30. The call to `UP-4105`, 25 minutes after the start, is no gap. The cause as the crew recorded it: a branch on the overhead line at pole `PL-3307`. Proposal: ready for the review meeting.
- `OUT-7007`: a lockout of `REC-1311` closed by the control room after 41 minutes. No gap. The crew's patrol found nothing, and the records name no cause. Proposal: the records name no cause.
- `OUT-7001`: not restored. A short reply, and nothing is saved.
- `OUT-7099`: the system holds no such outage. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The network operations manager decides what the review meeting takes up. The crew records the cause. The agent decides nothing and changes nothing.
