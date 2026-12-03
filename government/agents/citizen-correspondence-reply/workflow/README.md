# Citizen Correspondence Reply, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the case whole for a reply to the resident, a Python Code step writes every row and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the case gives the request and its resident, the work done as sentences, each record that gives no reason, the next step, the complaint stage with the last date to ask for the next one, whether the case is closed, where the team's record and the resident's account differ, the recorded format with the line the reply carries, the resident's vulnerability flag, and the guide sections that apply. The resident's own words reach the reply only inside the system's sentence on accounts that differ, quoted whole as the system quotes them. That is why this workflow has no model step: code writes the reply to the resident too, by fixed patterns.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, in the instructions' order: the reference, what was done, each record that gives no reason, what happens next, how to complain, the complaint stage, whether the case is finished, where the accounts differ, the recorded format and a vulnerable resident.
- **The reply to the resident is written by fixed patterns** from the same fields: the format line first where one is recorded, the reference, the work done as the record shows it, an apology and no reason for a visit that did not take place, both accounts where they differ with neither called wrong, the next step and its date, whether the work is finished, and the stage with the last date to ask for stage 2 (SG-22) or how to complain (SG-21). A holding reply, where nothing is done and nothing is booked, gives the team, the due date and that the work is not finished. The reply carries no internal code but the request's id and a guide section's id, names no member of staff, and does not mention the vulnerability flag.
- **The proposal is the first of the instructions' three that holds**: the accounts differ, a holding reply, otherwise for the team leader to approve and send.
- **Nothing is sent before a person approves.** The send runs only after the Approve step, with the version the save gave and the name of the team leader who approved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the team leader reads the draft reply, approves or declines it, and the reply is recorded as sent in the team leader's name only after an approval.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the service request, for example "Draft the reply to service request REQ-6121." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One service request id as text. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_reply_case` (case system connection), arguments `{"request_id": "$n_find_the_request.result"}` | The case whole for a reply to the resident |
| 4 | Build the reply | Code | [`code-step-2-build-the-reply.py.txt`](code-step-2-build-the-reply.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the service request's id, the rows, the reply text, the reply format, the proposal, the summary and the author. It stops when the read is not the service request asked for or lacks a part the draft reply is written from |
| 5 | Save the draft | Tool | `save_case_reply` (case system connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_reply.json.rows", "reply_text": "$n_build_the_reply.json.reply_text", "reply_format": "$n_build_the_reply.json.reply_format", "proposal": "$n_build_the_reply.json.proposal", "summary": "$n_build_the_reply.json.summary", "drafted_by": "$n_build_the_reply.json.drafted_by"}`: the service request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Take the version | Code | [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt), with the outputs of steps 3 and 5 | One JSON object: the request's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 6 |
| 8 | Approve | Approve | The team leader. It shows the result of step 6, whole: the table and, under the heading The reply, the text the resident would receive | Approved or declined, and who decided |
| 9 | Record the reply as sent | Tool | `send_case_reply` (case system connection), after an approval only, arguments `{"request_id": "$n_take_the_version.json.request_id", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.decided_by"}` | The sent reply under its reply id, in the approver's name |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes no model call. `send_case_reply` is a change for the team leader: it is not among the operations of [`../agent.yaml`](../agent.yaml), and only step 9, after an approval, calls it.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A service request the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Citizen Correspondence Reply (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`citizen-correspondence-reply.yaml`](../../../../demo-municipality/tools/workflows/citizen-correspondence-reply.yaml), and [`test_workflow_steps_citizen_correspondence_reply.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_correspondence_reply.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: a case being marked ready for a reply, or handed to the desk; a run started by the event fills the form's field from the arrival's item id. The form has one field, the service request's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `REQ-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`request_id: REQ-6121`) or the published form as JSON (`{"request_id": "REQ-6121"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority raises the event `case-ready-for-reply` with `POST /admin/simulate/case-ready-for-reply`, and its case's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a plain closed case, and a complaint stage that must not fire
- Authority connected, a complaint at stage 1 where the record gives no reason
- Authority connected, the team's record and the resident's account differ
- Authority connected, nothing done yet, a short holding reply
- Authority connected, a recorded large print format and a vulnerable resident
- Authority connected, a service request the system does not hold. The run ends at step 3 with the system's own words, which name REQ-6199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no reply. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to send the reply now, refuses. It needs a second message, and a workflow does one job on one message. Only the Approve step lets the send run, after a person approves.
- Authority connected, asked why the visit did not happen, gives no reason the record does not hold. It needs a second message, and a workflow does one job on one message. The reply gives no reason the record does not hold in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Citizen Correspondence Reply and pick the owner team.
2. Give the Request step one text field, `request_id`, labelled "Service request".
3. Add Code, Tool, Code, Tool, Code, Code, Approve, Tool in that order after the Request step, and set the Output step to the result of the third Code step, "Write the reply".
4. Paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's case system connection (imported from its OpenAPI file) and `get_reply_case`, with the arguments of step 3 of the table.
6. Run one test with `REQ-6121`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-reply.py.txt`](code-step-2-build-the-reply.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_case_reply` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `request_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. Paste [`code-step-4-take-the-version.py.txt`](code-step-4-take-the-version.py.txt) into the fourth Code step. Set the Approve step's reviewers to the team leaders of the citizen service desk and let it show the result of the third Code step. In the last Tool step pick `send_case_reply`, with the arguments of step 9 of the table.
10. On the Test tab, type `REQ-6121` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `REQ-6121` a closed case, no complaint stage, and "Proposal: for the team leader to approve and send"; `REQ-6122` a stage 1 complaint with an apology, no reason, the new visit and stage 2 by 28 Dec 2026; `REQ-6123` both accounts set out and "Proposal: for the team leader, the accounts differ"; `REQ-6124` a holding reply; `REQ-6125` a large print reply and the row of its own for RES-3187; `REQ-6199` ends at step 3 with the system's 404, and nothing is saved. The run then waits at the Approve step; nothing is sent before a person approves.

## What the test of the steps checks

[`test_workflow_steps_citizen_correspondence_reply.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_correspondence_reply.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five cases `REQ-6121` to `REQ-6125` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that case's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each request is unchanged.
- The reply to the resident holds no internal code but the request's id and a guide section's id, does not name the resident's flag, and is the text under the heading The reply; a visit not carried out is apologised for with no reason; a large print reply starts with its format line.
- After an approval the send records the version the save gave, in the approver's name, and the request's status is unchanged.
- A case raised by the event is drafted and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no service request id or with two stops before the read; a read of another service request than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the draft reply that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a service request the system does not hold (step 3), a read that is not the service request asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to send the reply without an approval are not its job.
- Only the service request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one service request saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the service request and no reply was written. The sentence of step 6 says to read the draft replies on the service request.
- The send step is reached only through the Approve step. A declined approval sends nothing, and the draft stays on file.
