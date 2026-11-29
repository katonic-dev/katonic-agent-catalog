# Outage and field desk

The settings folder that turns the Katonic case desk into the outage and field desk of a utility. Five kinds of case sit in one queue: the triage of an outage for the control room engineer, the customer notices of an outage for the duty manager, the review of a switching plan for the control engineer, the review of a restored outage for the network operations manager, and the summary of a work order for the planner. Each kind goes to its own agent. A person decides.

Quillmoor Utilities (an invented utility), its network, its customers, its outages, its switching plans and its work orders are invented. Nothing here operates a device, issues a permit, sends a notice or schedules work.

## The five kinds of case

| Kind | Agent | Opens with | What the agent does | Who decides |
|---|---|---|---|---|
| Outage | [Outage Triage](../../agents/outage-triage/README.md) | The outage with its calls | Sets out the device every call is fed through, the control system's events on it, what the meters report, the customers and life-support customers behind it, and earlier outages on it. Names no cause | The control room engineer |
| Customer notices | [Customer Outage Notification](../../agents/customer-outage-notification/README.md) | The outage with its estimates, notices and phone calls | Lists who must be told under NR-1 to NR-6 and writes each notice and phone call from the utility's template | The duty manager, who approves the notices and sends them after approving |
| Switching plan | [Switching Plan and Permit Review](../../agents/switching-plan-review/README.md) | The plan with its steps | Sets the plan against the switching rules SR-1 to SR-8, one row for each rule | The control engineer; the control manager for a plan the rules do not cover |
| Outage review | [Post-outage Review](../../agents/post-outage-review/README.md) | The restored outage | Sets out the timeline, the gaps against the rules and the estimates, and drafts the review in the format RVF-1. Gives a cause only as the crew recorded it | The network operations manager |
| Work order | [Work Order Enrichment](../../agents/work-order-enrichment/README.md) | The work order as raised | Gathers the asset and its history, the crew's skills, the materials at the crew's depot and the switching plan | The planner |

The desk sends the agent one message: the instruction for the kind, then the case. Each instruction opens with the request the agent's own tests use ("Triage the outage named in the case below", "Prepare the customer notices for the outage named in the case below", "Review the switching plan named in the case below", "Prepare the post-outage review of the outage named in the case below", "Prepare the summary of the work order named in the case below"), and the case ends with that request in the agent's test words, for example "Triage outage OUT-7001." The agent reads the record itself from the utility's systems.

## What the desk does not do

A decision on this desk is a record of what a person decided, and nothing more. It operates no device, sends no crew, issues no permit, approves no plan, sends no notice, makes no phone call, records no cause, books no meeting, schedules no work, assigns no crew and orders no stock. The desk calls no change operation of the utility. "Approve the notices" records the duty manager's decision; it does not call `send_outage_notices`, the workflow's own send step after the duty manager approves. The person who entered a case cannot decide it.

## What the person sees

- **A queue of cases**, by kind of work in the order of the table above, and within a kind the case a person must see first at the top. Each line has the title (the id, the kind and a few words), when (the start of an outage, the planned work, the window of a plan, the restoration, or when a work order was raised) and the status.
- **A chip of its own for a life-support or priority customer**: "Life support" or "Priority customer", in amber, in the queue and in the head of the case, which also names each one with its premises. A case whose notice term is missed and that has no life-support customer carries a red chip, "Term missed".
- **The case beside the draft.** The desk's account of the case on one side, the agent's draft on the other. On a phone the account is folded, so the draft comes first.
- **Rows with a mark on each**, under a count of the marks, with the agent's summary folded above them and the agent's proposal in one line.
- **Each notice on a card of its own** under the rows, numbered as the agent numbers it, opening with who it is for, the template and how it goes; where no notice is due, one card says so. **The review on a card of its own.** Each card has a line that says it is a draft and not sent or issued.
- **The register** afterwards: who decided what, when, on which version, with the note.

### The marks

| Kind | Mark | Shown as |
|---|---|---|
| Outage | related | Blue, a dot. It names no cause |
| Outage, Work order | worth a look | Amber, an exclamation mark |
| Outage | checked | Quiet: grey, a tick, a thin edge |
| Outage | nothing found | Quiet: grey, a dash |
| Outage, Switching plan, Outage review, Work order | disagree | Red, a not-equal sign. Both accounts are shown and neither is chosen |
| Outage | not checked | Amber, a question mark |
| Customer notices | due now | Amber, an exclamation mark: owed now, not a failure |
| Customer notices | inside the term | Quiet: grey, a tick |
| Customer notices | term missed | Red, a cross |
| Customer notices | no notice needed | Quiet: grey, a dash |
| Customer notices, Switching plan, Work order | not stated | Amber, a question mark |
| Switching plan | met | Quiet: grey, a tick |
| Switching plan, Work order | not met | Red, a cross |
| Switching plan | rules silent | Amber, a diamond, with the words "Rules silent: a person decides" |
| Outage review | recorded | Quiet: grey, a dot |
| Outage review | gap | Red, a cross |
| Work order | ready | Quiet: grey, a tick |

A mark that is not a failure is never red with a cross, and no mark is green.

## What the person decides

| Kind | Decision | What it records |
|---|---|---|
| Outage | Accept the triage | One click. The control room engineer accepts the triage |
| Customer notices | Approve the notices | The duty manager's approval of the notices as drafted or edited, with a line on what was checked. The duty manager sends them |
| Customer notices | Decline the notices | Why. Nothing is sent |
| Switching plan | Accept the review | The control engineer accepts the review, with a line on what was checked |
| Switching plan | Return to the planner | What the planner must change, one item to a line. The case waits; when the planner answers, the answer is added and the agent reviews the plan again |
| Outage review | Accept for the review meeting | One click. The review as accepted can be downloaded |
| Work order | Ready to schedule | The planner's line to keep with it |
| Work order | A point to settle | The point and who settles it. The case waits; when it is settled, the answer is added and the agent reads the work order again |
| Every kind | Send back to the agent | A note the agent sees. The agent drafts again |

A button is marked "Agent's proposal" where the proposal is a step this desk has: the three triage proposals mark Accept the triage; "for the duty manager to approve and send" marks Approve the notices; "for the control engineer, complete" marks Accept the review; "back to the planner" marks Return to the planner; both review proposals mark Accept for the review meeting; "for the planner, ready to schedule" marks Ready to schedule; "for the planner, a point to settle first" and "back to the requester" mark A point to settle. "A notice term is missed", "no area notice is needed" and "the rules do not cover it" mark no button: the person decides what follows. The server refuses a decision the kind does not offer.

## The twenty-six demo cases

In the order of the queue. Every figure is what the invented utility returns for its date of 30 Nov 2026.

| Case | What the agent should find |
|---|---|
| OUT-7001 triage | Every call fed through REC-1211, 412 customers behind it, the lockout SCE-7301 at 06:52, life-support customers UP-4105 and UP-4117 each in a row, OUT-7004 worth a look with its own crew's cause, TX-624 not counted. One likely device |
| OUT-7002 triage | Two feeders with no device in common; the call from UP-4111 and its meter disagree. More than one device |
| OUT-7003 triage | One premises, nothing on the device, the meter reports power. A single premises |
| OUT-7099 triage | Not held: two sentences |
| OUT-7001 notices | Two life-support calls due now (07:22 has passed) and an update to 410 customers, the estimate moved 120 minutes. Approve and send |
| OUT-7006 notices | Water: a call to the priority customer UP-4121 with the bottled water point, and a notice with the next update and no restoration time. Approve and send |
| OUT-7005 notices | Planned: the last day was 27 Nov 2026, term missed for all three rows, the notices still written. A notice term is missed |
| OUT-7008 notices | Planned: last day 4 Dec 2026, inside the term. Approve and send |
| OUT-7003 notices | A fault at one premises: no notice needed. No area notice is needed |
| OUT-7002 notices | No device named, so who is off supply cannot be told: a short reply |
| OUT-7099 notices | Not held: two sentences |
| SWP-8002 | SR-1, SR-2 and SR-6 not met (LV-6411 not in the model; the earth after the permit; UP-4112 not named). Back to the planner |
| SWP-8003 | Gas work: every rule rules silent. The rules do not cover it |
| SWP-8001 | Every rule met. Complete |
| SWP-8004 | SR-5 disagree (45 and 61), SR-8 not met (checked by its author). Back to the planner |
| SWP-8099 | Not held: two sentences |
| OUT-7004 review | Fifteen timed events, two gaps of 70 minutes, 57,130 customer minutes, the crew's cause. Ready for the review meeting |
| OUT-7007 review | Nine events, no gap, 4,592 customer minutes, no cause in the records. The records name no cause |
| OUT-7001 review | Not restored: a short reply |
| OUT-7099 review | Not held: two sentences |
| WO-9003 | MAT-14 short by 1, none at any depot. A point to settle first |
| WO-9001 | No switching plan named; earlier work WO-9011 and WO-9012 worth a look. A point to settle first |
| WO-9002 | CRW-22 lacks transformer fitting. A point to settle first |
| WO-9005 | Every point ready. Ready to schedule |
| WO-9004 | PL-3399 is held by no register: disagree. Back to the requester |
| WO-9099 | Not held: two sentences |

## What the engine cannot do here

- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first. A case that arrives later goes to the top.
- **Only one kind can have a one-click accepting decision by id, and only the outcome the engine calls issued gives a document.** Accept the triage is that decision by id, and Accept for the review meeting is the issued outcome with the review to download. Approve the notices, Accept the review, Ready to schedule and the others take a note (`app.js`, the decision panel, where the approving decision is the one called approve or whose outcome is issued).
- **The accepting decision is the filled button when the proposal names no other step, also on a short reply** (`app.js`, `leansApprove`). So Accept the triage is filled on OUT-7099 triage, and Accept for the review meeting on OUT-7001 review (not restored) and OUT-7099 review.
- **A case shows one chip.** OUT-7005 notices carries "Life support"; its missed term shows in the proposal and the rows, not in a second chip (`app.js`, the first flag that fits).
- **A notice card shows the "For" line as the first paragraph of the notice.** The engine cannot set a line of a card apart. The settings name eight notice cards, "Notice 1" to "Notice 8"; an outage with more than eight notices shows the ninth and later inside the eighth card.
- **An edit is shown as rows only after a decision**, as on the other desks.

## Which engine it needs

The settings-driven case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), at its `main` of 26 November 2026 or later (commit 4510e5e). That version is not published yet. The settings use `routing` with decisions, marks, mark hints and row labels for each kind, `draft.sections` for the notice cards ("Notice 1" to "Notice 8", and "The notices" for the line that no notice is drafted) and the review card, `draft.markIcons`, `draft.quietMarks`, `draft.tallyLabels`, `draft.summaryAboveRows`, `case.flags`, `case.foldOnPhone`, `intake.fields[].shownAs`, `waitingStatuses` with the reply settings, and `desk.documentLinkLabel`.

## Run it

Clone the engine and this catalog side by side, then, in the engine's folder:

```bash
npm ci
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/outage-field/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> \
KATONIC_API_KEY=<a key with the Chat scope> \
OUTAGE_TRIAGE_AGENT_ID=<id of Outage Triage> \
OUTAGE_NOTICE_AGENT_ID=<id of Customer Outage Notification> \
SWITCHING_REVIEW_AGENT_ID=<id of Switching Plan and Permit Review> \
POST_OUTAGE_REVIEW_AGENT_ID=<id of Post-outage Review> \
WORK_ORDER_AGENT_ID=<id of Work Order Enrichment> \
KATONIC_AGENT_ID=<any of the five, for a case of an unknown kind> \
SEED_DEMO=true \
npm start
```

The kind of a case is the value of its "Kind of work" field: `Outage`, `Customer notices`, `Switching plan`, `Outage review` or `Work order`. If a kind's variable is empty, drafting such a case fails and says which variable to set. `DATA_DIR` keeps the records across a restart; `DESK_ENV_FILE` names a shared settings file. Each agent folder's `instructions.md` and the matching `routing` instruction ask for the same reply, and must be changed together.

## Without a platform

The engine's stand-in platform answers from `demo-replies.json`, one canned reply for each demo case, keyed by the start of the case title (for example `OUT-7001 triage:` or `SWP-8002:`). Each follows its agent's Output section and the right answers of the invented utility's scenario list, and every id, date, time, figure and sentence of the system in it is what the utility returns for 30 Nov 2026. Each full reply says it comes from the stand-in and that nothing was saved.

```bash
DESK_CONFIG=../katonic-agent-catalog/utilities/desks/outage-field/desk.config.json PORT=4732 node demo/fake-platform.js
```

Then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:4732`, `PORT=4731`, any value for `KATONIC_API_KEY` and any value for each agent id.

## How a case reaches the desk

A member of the desk enters it, or the utility's systems send it to `POST /api/intake` with the intake token: the outage system when an outage is opened or changes, when a switching plan is submitted and when an outage is restored, and the assets system when a work order is raised. Their events carry an id, not the desk's fields, so a small adapter is needed. It is not written here.

## How it was tested

On 29 November 2026 the desk was run against the stand-in through fifteen scenarios in a headless browser, on the engine's `main` at commit 4510e5e, with the desk on port 4731 and the stand-in on 4732: the shape of the canned replies and of the five instructions, set against the agents' own instructions and tests; the twenty-six demo cases in the order of the queue, with their rows, marks, tones, cards and proposals, each checked against the outage and assets sections of the invented utility's scenario list and against what the utility returns; the life-support and priority chips; which agent and which instruction each kind used, and that the message names the record; a question to the agent; a send-back with a note and an edit of the notices; every decision (accept the triage, approve and decline the notices, accept a switching review, return to the planner and the planner's answer, accept for the review meeting with the review downloaded, ready to schedule, a point to settle and what was settled, send back) on a case it fits; decisions the kind does not allow, refused by the server; the register and its export; filters and search; a case entered by hand, an invalid form and a kind the desk does not know; the three themes, with the contrast of every mark and chip measured in light and in dark; a phone-width window at 390 and 360; and a reload.

The first run passed 12 of the 15 scenarios (664 of 671 checks); the failures were wrong expectations in the test script. After the design review the settings changed (labels on the life-support and priority fields, shorter labels in the case text, wording in the canned replies). The final run passed all 15 scenarios (671 checks), with no console error, page error or failed request. The same day the switching and review agents gained a "#" column so that the engine reads their tables as rows; the desk's two instructions and canned replies followed, and the whole run was repeated: all 15 scenarios passed (699 checks), with the switching plan reviews and post-outage reviews checked row by row. After the notification agent gave each notice a heading of its own, each notice became a card of its own and the whole run was repeated again: all 15 scenarios passed (708 checks).

A person has not yet looked at the desk. The look so far is the test's own screenshots at 1440 and 390 wide, in light and in dark, read at full size by the builder, the long phone pages cut into pieces.

Not yet done: a run against real agents on a platform. None of the five agents is built on a cluster yet.

## Files

| File | What it is |
|---|---|
| `desk.config.json` | Every wording, field, mark, decision, status and register label, and the `routing` setting with the five instructions |
| `cases.json` | The twenty-six demo cases, written last to first |
| `demo-replies.json` | The stand-in's canned reply for each demo case, and a plain default for any other case |
