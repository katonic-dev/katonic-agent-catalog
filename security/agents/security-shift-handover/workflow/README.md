# Security Shift Handover, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the shift, a Tool step reads it with every measure the security monitoring system works out, a Python Code step writes every row of the handover note and every line of its Summary from the fields and sentences the system gives, the security monitoring system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Security monitoring already does the whole of this job but the writing. One read of a shift gives the shift as held and what the system worked out: one measure for each item, with a standing in the words of the marks, a sentence with its case, its owner, its deadline and what changed during the shift, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A deadline exactly eight hours after the handover is due in the coming shift**, with the system's sentence that says so.
- **Every open item is in the note**, with its owner or the words that it has none.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the note leads to. The incoming shift lead decides who takes each item and in what order.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `shift_id`, or one message that names the shift, for example "Draft the handover note of shift SESH-9701." | The message, with the form's field after it |
| 2 | Find the shift | Code | [`code-step-1-find-the-shift.py.txt`](code-step-1-find-the-shift.py.txt), with the message | The shift's id as text, such as SESH-9701. No id, or two different ones, stop the run |
| 3 | Read the shift | Tool | `get_shift_handover` (monitoring connection), arguments `{"shift_id": "$n_find_the_shift.result"}` | The shift whole: the record as held and what the system worked out, with every measure |
| 4 | Build the note | Code | [`code-step-2-build-the-note.py.txt`](code-step-2-build-the-note.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the shift's id, the rows, the proposal, the Summary and the author. It stops when the read is not the shift asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_handover_note` (monitoring connection), arguments `{"shift_id": "$n_build_the_note.json.shift_id", "rows": "$n_build_the_note.json.rows", "proposal": "$n_build_the_note.json.proposal", "summary": "$n_build_the_note.json.summary", "drafted_by": "$n_build_the_note.json.drafted_by"}`: the shift's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the incoming shift lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A shift the system does not hold ends the run at step 3**, with the system's own words, which name the shift and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Security Shift Handover (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`security-shift-handover.yaml`](../../../../demo-company-security/tools/workflows/security-shift-handover.yaml), and [`test_workflow_steps_security_shift_handover.py`](../../../../demo-company-security/tests/test_workflow_steps_security_shift_handover.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a shift of the security operations room ends, the arrival `shift-ended` calls the workflow's webhook with the shift's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the shift, which is required. A run checks one shift.

Step 2 takes the shift's id by one pattern (`SESH-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Draft the handover note of shift SESH-9701.", the form's field after its id (`shift_id: SESH-9701` or `shift_id SESH-9701`), the form as JSON text (`{"shift_id": "SESH-9701"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the night shift, with an overdue item, one with no owner and one due exactly eight hours after the handover
- Company connected, the late shift, with one open item and one closed
- Company connected, the day shift, with a deadline one minute outside the coming shift and an item with no deadline
- Company connected, a shift the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to close an item and name its owner, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can close an item or name an owner.
- Company connected, a follow-up question on a deadline a minute outside the limit, answered briefly. It needs a second message. The SEHI-21 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `shift_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the shift", choose "Browse & pick a tool", pick the company's monitoring connection (imported from its OpenAPI file) and `get_shift_handover`, and press Attach. Check that the arguments read `{"shift_id": "$n_find_the_shift.result"}`.
4. Click the step "Save the draft", pick `save_handover_note` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `shift_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SESH-9701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SESH-9701, SEHI-3 overdue and SEHI-2 no owner and SEHI-1 due this shift and SEHI-4 open, "Proposal: for the incoming shift lead, take up each item marked overdue first"; SESH-9702, SEHI-11 open, "Proposal: for the incoming shift lead, carry the open items forward"; SESH-9703, SEHI-23 due this shift and SEHI-21 open and SEHI-22 open, "Proposal: for the incoming shift lead, see that each item marked due this shift is done before the shift ends".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a shift the system does not hold (step 3), a message without one shift id (step 2), a read that is not the shift asked for or does not agree with itself (step 4). Nothing is saved in any of these. The incoming shift lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to close an item, are not its job.
- A message that carries its own account of the shift is not compared with the read. Only the shift's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one shift saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the shift and no reply was written. The sentence of step 6 says to read the drafts saved on the shift.
