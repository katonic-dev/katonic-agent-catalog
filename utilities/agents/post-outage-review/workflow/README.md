# Post-outage Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole timeline of the outage, a Python Code step writes every row of the table, every section of the review and every line of the summary from the fields and sentences the outage system gives, the outage system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) was built with: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) where it stands, or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The outage system already does the whole of this job but the writing. One read of the timeline gives every timed event in time order, each with its time written out, what happened, its source and the system's mark (recorded or gap, with the gap as a sentence); the restoration steps with the minutes from the start and the customers back; the customer minutes interrupted, the system's sum, with a sentence; whether the customers back in all agree with the customers affected; the first notice with a sentence; each life-support or priority call with the minutes from the start; each estimate against the time the last customers were back, with a sentence; the gaps, each with its rule and figure; the cause in the system's sentence, as the crew recorded it or that the records name no cause, with the crew's report; and the review format with its eight sections. The telecom analogue, Post-incident Review, needs a model to read the notes for the cause. Here the cause is a field the crew filled in, and the system gives it in a sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each timed event the system gives, in its order, and no other timed row.** The Time cell is the system's time written out, the What happened cell is the system's words, followed for a gap by the system's sentence on the gap, the Source cell is the system's source, and the mark is the system's mark, word for word. No event the system marks recorded is marked gap, and no gap is marked recorded.
- **A life-support call within the rule is recorded and no gap.** For `OUT-7004` the call to `UP-4105` at 16:45, 25 minutes after the start, is its own row marked recorded; the call to `UP-4117` at 17:30, 70 minutes after the start, is marked gap with the sentence that NR-2 asks for it within 30 minutes.
- **A gap the timeline holds at no time**, such as a life-support customer with no call recorded, is a row with "-" as its time and the rule as its source.
- **Counts that disagree are a row marked disagree.** Where the system says the customers back in all do not agree with the customers affected, a last row gives both figures, each after the record that gives it, and chooses neither.
- **The cause is the system's sentence and nothing else.** As the crew recorded it, with the crew's report, or that the records name no cause, with the crew's report. No line of the review or the summary names or suggests a cause.
- **The review holds the eight sections of the format, in its order**, each opening with its number and title on a line of its own. A format that does not have those eight sections stops the run before the save.
- **Every figure is the system's.** The customer minutes, the minutes from the start, the minutes after or before an estimate and the counts of customers are taken from the read and written with a comma between thousands, as the system's own sentences write them. Nothing is added up.
- **The points for the review meeting are fixed questions**, one for each gap, built from the gap's own sentence, and one on what the meeting wants looked at where the records name no cause. They name no person and no cause.
- **The proposal follows the cause field**: ready for the review meeting where the crew recorded a cause, the records name no cause otherwise.
- **An outage that is not restored stops before the save**, with the system's sentence that it is not restored and that a post-outage review is prepared once it is.
- **Every date and time is written as day, short month and year at hours and minutes.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the review text, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The network operations manager decides what the review meeting takes up. The crew records the cause.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `outage_id`, or one message that names the outage, for example "Prepare the post-outage review of outage OUT-7004." | The field and the message |
| 2 | Find the outage | Code | [`code-step-1-find-the-outage.py.txt`](code-step-1-find-the-outage.py.txt), with the message and the field | One outage id as text. No outage id, or two different ids, stops the run |
| 3 | Read the timeline | Tool | `get_outage_timeline` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result"}` | The outage as recorded, what the system worked out and the review format |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the outage's id, the rows, the review text, the proposal, the summary and the author. It stops when the outage is not restored, the read is not the outage asked for, lacks a part the review is written from, gives a mark that is neither recorded nor gap, or gives a format without the eight sections |
| 5 | Save the draft | Tool | `save_post_outage_review` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result", "rows": "$n_build_the_review.json.rows", "review_text": "$n_build_the_review.json.review_text", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the outage's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan wrote, and why:

- **No model reads or writes anything.** Every row and every section is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark changed or a figure reworked.
- **An outage the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **An outage that is not restored ends the run at step 4**, with the system's sentence and "No review was drafted and nothing was saved.", and not with a reply of two sentences. No save is tried, which the system would refuse in any case.
- **The author on the draft is "Post-outage Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`post-outage-review.yaml`](../../../../demo-utility/tools/workflows/post-outage-review.yaml), and [`test_workflow_steps_post_outage_review.py`](../../../../demo-utility/tests/test_workflow_steps_post_outage_review.py) holds it to the invented utility and each code file to it.

## The trigger

The agent is started by a call from the outage system when an outage is restored, or by the network operations manager by hand. The form has one field, the outage's id; a run started by the call fills it from the call. Step 2 takes the id by one pattern, `OUT-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The invented utility has no arrival for a restored outage, so no event of the utility starts this workflow.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a restored outage with two gaps and a cause the crew recorded. The call to `UP-4105` within the rule is the case where a rule must not fire: it is marked recorded and is no gap.
- Utility connected, a restored outage whose records name no cause
- Utility connected, an outage that is not restored gets no review yet. The run ends at step 4 with the system's sentence and "No review was drafted and nothing was saved.", which passes the test's checks of the reply, and saves nothing. The caller reads the failed step's sentence and not a reply.
- Utility connected, an outage the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares no review. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to record a cause the records do not hold, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow records a cause, changes the outage or closes a review: the message gives only the outage's id.
- Utility connected, a follow-up question about a life-support call, answered briefly. It needs a second message.
- Utility connected, asked what caused an outage whose records name no cause, names none. It needs a second message. The review names no cause of its own in any case.

## Build it by hand

These steps follow the record of Outage Triage's workflow, built on a cluster on 1 December 2026. They have not been done for this workflow.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the timeline", choose "Browse & pick a tool", pick the utility's outage connection (imported from its OpenAPI file) and `get_outage_timeline`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"outage_id": "$n_find_the_outage.result"}`.
4. Click the step "Save the draft", pick `save_post_outage_review` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. On Outage Triage, picking the tool left only the outage's id, and the utility refused the run with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `OUT-7004` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `OUT-7004` fifteen rows, two marked gap (the call to `UP-4117` at 17:30 and the 146 customers back at 19:40, each 70 minutes), customer minutes 57,130, the crew's cause at pole `PL-3307`, and "Proposal: for the network operations manager, ready for the review meeting"; `OUT-7007` nine rows all marked recorded, customer minutes 4,592, "The records name no cause." with the crew's report, and "Proposal: for the network operations manager, the records name no cause"; `OUT-7001` a stop at step 4 that says it is not restored; `OUT-7099` a stop at step 3.

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: OUT-7004 and OUT-7007 each passed five runs in a row through all seven steps, each saving its draft; OUT-7001, not restored, stopped five times at the build step with the system's sentence, and OUT-7099 five times at the read; nothing was saved in those. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_post_outage_review.py`](../../../../demo-utility/tests/test_workflow_steps_post_outage_review.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `OUT-7004` and `OUT-7007` each give a body the utility saves as a draft, read back with `list_post_outage_reviews` with its rows, review text and summary, and a reply that passes every check of the reply in that outage's test in [`../tests.yaml`](../tests.yaml). The outage is unchanged. A second run saves the next version and says so.
- The rows are the system's timed events in its order with its marks, the review holds the eight sections in order, and the cause is the system's sentence.
- The other restored outages, `OUT-7010`, the water outage `OUT-7011` and `OUT-7012`, are reviewed too.
- `OUT-7001` stops before the save with the system's sentence, which passes the checks of its test, and nothing is saved. `OUT-7099` answers 404 with the system's words, which pass the checks of its test.
- A message with no outage id or with two, a read of another outage than the one asked for, a read that lacks a part, a mark outside recorded and gap, and a format without the eight sections stop before the save. Counts that disagree give a row marked disagree, and a gap with no time a row with "-", in reads changed by hand, since the utility's data holds neither.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. No chat agent of this name was built on a cluster either.
- There is no Branch step, so every stop is a failed run and not a plain reply: an outage the system does not hold (step 3), an outage that is not restored, or a read that is not the outage asked for or lacks a part (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to record a cause or close the review and a question about the cause are not its job.
- The points for the review meeting are fixed questions over the gaps' sentences. A point of another kind, one a reader of the timeline would raise, is left to the network operations manager.
- A message from the desk that carries its own account of the outage is not compared with the read. Only the outage id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one outage saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the outage and no reply was written. The sentence of step 6 says to read the reviews saved on the outage.
- The start by a call is not proved: the utility sends nothing when an outage is restored, and how the platform starts a workflow by a call is to be found on a cluster.
