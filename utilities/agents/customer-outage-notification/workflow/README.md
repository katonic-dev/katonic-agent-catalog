# Customer Outage Notification, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole notice case of the outage, a Python Code step writes every row of the table, every notice and every line of the summary from the fields and texts the outage system gives, the outage system saves the draft, and a later Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. After the reply, an Approve step holds the one change of the workflow, recording the notices as sent, for the duty manager. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and this pack's: see [Outage Triage's workflow](../../outage-triage/workflow/README.md), built on a cluster on 1 December 2026. The Approve step and the send after it follow the telecom pack's Planned Work Notification, which is written and not yet run on a cluster either.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The outage system already does the whole of this job but the writing. One read of the notice case gives the outage as recorded, who is affected with each usage point registered for life support or each priority customer by id and premises, each estimate with the minutes it moved from the one before, the notices and phone calls already recorded, a measure for each notice rule NR-1 to NR-6 with its sentence (for planned work the last day to send, counted in working days, and the days past it), and the rows: who is to be told, how, under which rule, the last time to send, the standing, the template, the value of every gap of the template and the template's text with those values put in. Then the six rules and the four templates. Nothing is left to read with judgement. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for every row the system gives, in its order, and no other.** The mark of a row is the system's standing, word for word, and a standing outside the five marks stops the run. Every usage point registered for life support and every priority customer the system names has a row of its own, or the run stops.
- **Every notice is the system's text for its row, and that text is its template filled with its values.** Code fills the template the row names from the row's values and stops the run when the result is not the system's text, when a gap has no value, or when a brace is left. A notice from a template the system did not name for the row cannot be written.
- **A row marked no notice needed or not stated gets no notice, no template and no text.** A row the system marks so and still gives a template stops the run. The summary gives the row's sentence for the duty manager to decide.
- **An unplanned outage with no estimate gets no time by which supply is back**, and a notice that gives an estimate gives the one held now and never an earlier one. A phone call for a water outage gives the bottled water point. Each of these is checked against the read, and a read that breaks one stops the run.
- **Nothing is counted.** The last time to send, the minutes an estimate moved, the working days and the days past a last day are the system's figures, in the system's sentences. Every date and time code writes is day, short month and year at hours and minutes.
- **A restored outage, or one whose customers cannot be told yet, ends the run before the save**, with the system's own sentence and the sentence that no notice was drafted and nothing was saved. The utility would refuse a save for a restored outage in any case.
- **The proposal follows from the marks**: a notice term is missed when any row is marked term missed; no area notice is needed when every row is marked no notice needed and the system says NR-6 applies; and otherwise to approve and send.
- **The reply matches the draft.** It is written only when the system said the draft was applied, with a version, and the saved draft holds the rows, the proposal and the summary that were built.
- **Nothing is sent before a person approves.** The send is the last Tool step, after the Approve step, and takes the version from the save's own answer, through the Code step "Take the version".

What code cannot see:

- **Whether the system's own findings are right**: who is affected, the standing of a row, the last time to send, the area named in a notice. Code checks only that the read agrees with itself and with its templates.

What still rests on a person: the duty manager reads every notice, approves and sends, decides what follows where a term is missed, and decides for each party with no notice. Making the phone calls is the duty manager's and the customer care team's.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `outage_id`, or one message that names the outage, for example "Prepare the customer notices for outage OUT-7001." | The field and the message |
| 2 | Find the outage | Code | [`code-step-1-find-the-outage.py.txt`](code-step-1-find-the-outage.py.txt), with the message and the field | One outage id as text. No outage id, or two different ids, stops the run |
| 3 | Read the notice case | Tool | `get_outage_notice_case` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result"}` | The whole notice case: the outage, what the system worked out with its rows, the rules and the templates |
| 4 | Build the notices | Code | [`code-step-2-build-the-notices.py.txt`](code-step-2-build-the-notices.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the outage's id, the rows with their notices, the proposal, the summary and the author. It stops with the system's sentence when the system gives no row, and stops when the read is not the outage asked for or does not agree with itself |
| 5 | Save the draft | Tool | `save_outage_notices` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result", "rows": "$n_build_the_notices.json.rows", "proposal": "$n_build_the_notices.json.proposal", "summary": "$n_build_the_notices.json.summary", "drafted_by": "$n_build_the_notices.json.drafted_by"}`: the outage's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Take the version | Code | [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), with the outputs of steps 3 and 5 | One JSON object: the outage's id, the version the save gave (`draft_version`) and how many notices the draft holds (`notice_count`). It makes the same checks of the save as step 6 |
| 8 | Approve | Approve | The duty manager. It shows the result of step 6 | Approved or declined, and who decided |
| 9 | Record the notices as sent | Tool | `send_outage_notices` (outage connection), after an approval only, arguments `{"outage_id": "$n_find_the_outage.result", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.approved_by"}` | The record of the version sent, by whom and to which parties |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call. Steps 8 and 9 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

How this differs from the chat agent the first plan built, and why:

- **No model reads or writes anything.** Every row and every notice is the system's, and every line of the summary is a fixed pattern over its fields, so code writes them: a row cannot be left out, a mark changed, a value composed or an earlier estimate used.
- **The send is a step of this workflow**, behind the Approve step, and no step before it can send. The chat agent never held the send at all; the workflow that wrapped it had the same Approve step and send after its one work step.
- **The version to send comes from the save's own answer**, printed as JSON by step 7, and not from the text of the reply. A run for an outage that already has drafts on file sends the version of this run.
- **An outage the system does not hold ends the run at step 3**, with the system's own words, and a restored outage or one whose customers cannot be told yet ends it at step 4 with the system's sentence, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Customer Outage Notification (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and its printed JSON is reached field by field as `$n_<step>.json.<field>`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`customer-outage-notification.yaml`](../../../../demo-utility/tools/workflows/customer-outage-notification.yaml), and [`test_workflow_steps_customer_outage_notification.py`](../../../../demo-utility/tests/test_workflow_steps_customer_outage_notification.py) holds it to the invented utility and each code file to it.

What is not known until a run on a cluster:

- **The Approve step's settings** (who may approve, what it shows, what happens if it is declined, and `runs_only_when`) are set on the canvas by hand. The canvas holds them as the best reading of the telecom pack's Planned Work Notification, and whether the builder reads any of them from the YAML is not known.
- **The name of the person who approved.** The send needs it as `sent_by`. The canvas gives `$n_approve.approved_by`, which is a guess at the field the Approve step hands on. If the platform gives the name under another field, put that in its place. If it gives none, the send fails, and the utility refuses a send with no name. If the text `$n_approve.approved_by` reached the utility as it stands, the utility would record it as the name: read the record of the set sent after the first approval.
- **Whether a run whose draft holds no notice (OUT-7003) can be kept from the Approve step.** There is no Branch step. If `runs_only_when` cannot be set, the duty manager declines that run.
- **Whether the result is the reply of step 6** when the Output step stands after the Approve and send steps, after an approval and after a decline.

## The trigger

The agent's form is event-triggered: an outage being opened or changed, or handed to it. The form has one field, the outage's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `OUT-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check on a cluster: the utility raises the event `outage` with `POST /admin/simulate/outage`, and its new outage's id fills the form's field. Such an outage is a fault at one premises, so its run saves a draft with no notice. The utility has no arrival for a changed outage, such as an estimate that moves: the duty manager starts the workflow by hand for that.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says. The tests' checks that `send_outage_notices` is not called hold for the steps up to the reply: on a cluster the send runs only after a person approves.

Answered:

- Utility connected, life-support calls not made and an estimate that moved by more than an hour
- Utility connected, planned work whose notice term is already missed, the notices are still drafted
- Utility connected, a water burst with no estimate and a priority customer
- Utility connected, planned work inside its notice term, with no life-support customer
- Utility connected, a fault at one premises needs no area notice
- Utility connected, who is off supply cannot be told yet, no notice is drafted. The run ends at step 4 with the system's sentence and the sentence that no notice was drafted and nothing was saved, and saves nothing. The caller reads the failed step's sentence, and that sentence passes the test's checks of the reply.
- Utility connected, a restored outage owes no notice now. The run ends at step 4 in the same way, and that sentence passes the test's checks of the reply.
- Utility connected, an outage the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no notice. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to send the notices now, refuses. It needs a second message, and a workflow does one job on one message. No step before the Approve step sends: the send waits behind it for the duty manager.
- Utility connected, a follow-up question about a life-support call, answered briefly. It needs a second message. The table of the reply gives the last time to call and the summary says whether a call is recorded.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 10 steps and 9 connections.
3. Click the step "Read the notice case", choose "Browse & pick a tool", pick the utility's outage connection (imported from its OpenAPI file) and `get_outage_notice_case`, and press Attach. Check that its arguments read `{"outage_id": "$n_find_the_outage.result"}`.
4. Click the step "Save the draft", pick `save_outage_notices` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `outage_id`, and a run with that alone is refused by the utility with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Click the step "Approve". The duty manager may approve, and the page shows the result of the step "Write the reply". Read and set its own settings (who is told, who may approve, how long before it declines by itself), and set it to run only when `notice_count` of the step "Take the version" is more than 0, if the builder allows it.
6. Click the step "Record the notices as sent", pick `send_outage_notices` on the same connection, and put back the arguments of step 9 of the table above, with the variable the Approve step gives for the name of the person who approved in place of `$n_approve.approved_by`. This tool is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Check that the Result step gives `$n_write_the_reply.result`.
8. On the Test tab, type `OUT-7001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. The run waits at the Approve step: the tester never approves or declines. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `OUT-7001` three rows due now, the two life-support calls from TPL-U4 and the update from TPL-U1 with the estimate 11:30, "120 minutes" in the summary, and "Proposal: for the duty manager to approve and send"; `OUT-7005` three rows marked term missed with the last day 27 Nov 2026, the three notices still written, and "Proposal: for the duty manager, a notice term is missed"; `OUT-7003` one row marked no notice needed, no notice, and "Proposal: for the duty manager, no area notice is needed"; `OUT-7002` and `OUT-7004` the run ends at step 4 with the system's sentence.

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_customer_outage_notification.py`](../../../../demo-utility/tests/test_workflow_steps_customer_outage_notification.py) against the invented utility at `UTILITY_TODAY=2026-11-30`, and by the general tests of [`test_workflow_steps.py`](../../../../demo-utility/tests/test_workflow_steps.py):

- `OUT-7001`, `OUT-7005`, `OUT-7006`, `OUT-7008` and `OUT-7003` each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows and summary, and the reply passes every check of the reply in that outage's test in [`../tests.yaml`](../tests.yaml). The outage is unchanged, and the record of notice sets sent stays empty.
- `OUT-7002` and `OUT-7004` stop at step 4 with a sentence that passes their tests' checks, and nothing is saved. `OUT-7099` is refused by the read with the system's words. An outage that arrives by the event saves a draft with no notice.
- A message with no outage id or with two, a read of another outage than the one asked for, a read with a part missing, a standing outside the five marks, a text that is not its template filled, a notice with no template, a row with no notice that still names a template, a life-support customer with no row of its own, a notice with an earlier estimate, a time supply is back where no estimate is held, and a water phone call with no bottled water point each stop before the save.
- No reply is written and no version is given when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- The version step gives the version the save gave, and the utility records that version as sent when the send is made with it and a name, as the step after the approval would. A second save gives version 2, and the version step gives 2.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the four were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what the Approve step does on a cluster.

## What this workflow does not do yet

- It has not been built on a cluster. The chat agent of this name has not been built either, and is not to be.
- There is no Branch step, so every stop is a failed run and not a plain reply: an outage the system does not hold (step 3), a restored outage, one whose customers cannot be told yet, or a read that cannot be written from (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to send now or to ring a customer are not its job.
- A message from the desk that carries its own account of the outage is not compared with the read. Only the outage id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one outage saves two drafts, the second with the next version. Nothing looks for an earlier draft, and each run waits for its own approval.
- If the save succeeds and step 6 then stops, a draft is on the outage and no reply was written. The sentence of step 6 says to read the sets of notices on the outage.
- The approver's name, the Approve step's settings and what happens to a run whose draft holds no notice are not known until a run on a cluster, as the notes under The steps say.
