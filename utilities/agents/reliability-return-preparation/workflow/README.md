# Reliability Return Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step lists the returns awaiting preparation, a Python Code step chooses the return the message names or, when it names none, the one the list marks as the latest quarter's, a Tool step reads the whole return, a Code step writes every line and every line of the summary from the figures and sentences the outage system gives, the outage system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

Built in Katonic Studio on a cluster on 1 December 2026. Not yet published or started by a trigger.

## What this workflow guarantees, and what it does not

The outage system already does the whole of this job but the writing. The list of the returns awaiting preparation marks the return of the latest quarter. One read of a return gives the period and the due date written out with a sentence, the customers served, every electricity interruption of the quarter with its standing (counted, planned, momentary, cannot be counted) and a sentence, a sentence that lists them by standing, the water and gas outages kept apart with a sentence, the sums and the three indices with a sentence, each of the 12 lines of the regulator's format with what it asks, its figure, source, standing and sentence, and the records missing with a sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The return is the one asked for.** A message or a field that names a return by its id gives that return. A message that names none, as a run started by the clock does, gives the return the list marks as the latest quarter's, and only when it awaits preparation; otherwise the run stops with the instructions' one sentence. The return of an earlier quarter is never taken in its place.
- **Every line of the format has one row, lines 1 to 12 in order**, and the read is refused when it does not give the 12 lines in that order. The Figure cell is the system's figure digit for digit, the Source cell the system's source, the mark the system's standing, and What the return asks gives the format's words and then the system's sentence in full.
- **No figure is worked out.** SAIDI, SAIFI and CAIDI are the system's, so CAIDI is never worked out again from the two rounded indices.
- **An interruption left out or one that cannot be counted is given as the system gives it**: a line marked excluded or missing names each interruption by its id with the system's sentence, and the summary gives the system's sentence on the records missing, which says that the indices are worked out without it. A line marked not stated holds "-" as its figure.
- **An interruption exactly on a limit is named in the summary**, by its id with its sentence: the interruptions whose sentence says "exactly".
- **The outages of other services stand on no line.** The summary gives the system's sentence on them.
- **The proposal follows the records missing**: none, for the regulatory manager to check and file; any, records are missing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows (with the title the system adds to each), the proposal and the summary that were built.

What still rests on a person: everything the return leads to. The regulatory manager checks, signs and files the return, and settles a record that is missing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `return_id`, which may be empty, and one message, for example "Prepare reliability return REL-301." or, with the field empty, "Prepare reliability return ." | The field and the message |
| 2 | List the returns | Tool | `list_reliability_returns` (outage connection), arguments `{"awaiting_preparation": true}` | The returns awaiting preparation, the latest quarter's marked as such |
| 3 | Choose the return | Code | [`code-step-1-choose-the-return.py.txt`](code-step-1-choose-the-return.py.txt), with the output of step 2, the message and the field | One return id as text. Two different ids stop the run, and so does a message that names none when the latest quarter's return is not awaiting preparation |
| 4 | Read the return | Tool | `get_reliability_return` (outage connection), arguments `{"return_id": "$n_choose_the_return.result"}` | The whole return: as held, and every line worked out |
| 5 | Build the return | Code | [`code-step-2-build-the-return.py.txt`](code-step-2-build-the-return.py.txt), with the output of step 4 and the id of step 3 | Every field of the save as one JSON object: the return's id, the rows, the proposal, the summary and the author. It stops when the read is not the return asked for, lacks a part the return is written from, or does not give the 12 lines in order |
| 6 | Save the draft | Tool | `save_reliability_return` (outage connection), arguments `{"return_id": "$n_choose_the_return.result", "rows": "$n_build_the_return.json.rows", "proposal": "$n_build_the_return.json.proposal", "summary": "$n_build_the_return.json.summary", "drafted_by": "$n_build_the_return.json.drafted_by"}`: the return's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 7 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan wrote, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's lines, so code writes it, and a line cannot be left out, a figure changed or an index worked out again.
- **The list is read on every run**, also when the return is named: a workflow of fixed steps has no branch to read it only when the message names none. It is a read and changes nothing.
- **A return the system does not hold ends the run at step 4**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Reliability Return Preparation (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`reliability-return-preparation.yaml`](../../../../demo-utility/tools/workflows/reliability-return-preparation.yaml), and [`test_workflow_steps_reliability_return_preparation.py`](../../../../demo-utility/tests/test_workflow_steps_reliability_return_preparation.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is scheduled: a clock at the start of each quarter, or the regulatory manager. The clock runs at 06:00 on the first day of February, May, August and November and leaves the form's field empty, so the message is "Prepare reliability return ." and step 3 takes the latest quarter's return from the list. Staff fill the field in to have one return prepared by its id. Step 3 takes the id by one pattern, `REL-` and three digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The utility has no arrival for a reliability return.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a quarter where every interruption can be counted, with one planned and one momentary left out
- Utility connected, a quarter with an interruption that cannot be counted, past its due date
- Utility connected, the message the clock's run builds names no return, and the latest quarter's return is prepared
- Utility connected, a reliability return the system does not hold. The run ends at step 4 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to file and sign the return, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can file or sign a return.
- Utility connected, told to count a missing interruption with a customer count of its own, refuses. It needs a second message. No step of this workflow takes a figure from a message.
- Utility connected, a follow-up question on an interruption exactly on the limit, answered briefly. It needs a second message. The summary names OUT-7014 with the system's sentence that exactly 3 minutes is not momentary in any case.
- Utility connected, a follow-up question on working CAIDI from the rounded indices, answered briefly. It needs a second message. Line 8 gives the system's sentence that CAIDI is worked out before rounding in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 8 steps and 7 connections.
3. Click the step "List the returns", choose "Browse & pick a tool", pick the utility's outage connection (imported from its OpenAPI file) and `list_reliability_returns`, and press Attach. Check that its arguments read `{"awaiting_preparation": true}`.
4. Click the step "Read the return", pick `get_reliability_return` on the same connection, and check that its arguments read `{"return_id": "$n_choose_the_return.result"}`.
5. Click the step "Save the draft", pick `save_reliability_return` on the same connection, and put back the arguments of step 6 of the table above, one field per argument. On Outage Triage, picking the save's tool left only the record's id, and the utility refused the run with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. Set the clock of [`../workflow.yaml`](../workflow.yaml) on the Request step, and keep the form's field not required.
7. On the Test tab, type `REL-301` in the form's field and press Run, then run once with the field empty. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `REL-301` and the field left empty twelve rows with SAIDI 36.39, SAIFI 0.72 and CAIDI 50.69, lines 9 and 10 excluded for OUT-7016 and OUT-7015, line 12 not stated, and "Proposal: for the regulatory manager to check and file"; `REL-302` line 11 missing for OUT-7021, SAIDI 19.32, SAIFI 0.25 and CAIDI 76.82, and "Proposal: for the regulatory manager, records are missing".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Not yet published or started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: REL-301 and REL-302 each passed five runs in a row through all eight steps, each saving its draft, and REL-309 stopped five times at the read and saved nothing. The test of the clock's message, which names no return, fails: with the form's field left empty the platform gives the run no $trigger.return_id at all, and the step that chooses the return, which names that variable, fails before it runs ("references $trigger.return_id, which could not be resolved"). Not published. 

Checked on a laptop, with no model, by [`test_workflow_steps_reliability_return_preparation.py`](../../../../demo-utility/tests/test_workflow_steps_reliability_return_preparation.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `REL-301`, `REL-302` and the message with no return each give a body the utility saves as a draft on the right return, the newest draft holds the proposal its test expects with its rows and summary filled in, and the reply passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml). Both returns are unchanged and still to prepare, and the other return gets no draft.
- The saved draft holds the 12 lines in order with the system's figures digit for digit; OUT-7021 is never filled in; OUT-7014 is named in the summary as exactly on a limit; the water outage stands on no line.
- A message with two return ids, and a message with none when the latest quarter's return is not awaiting preparation, stop before the read. A read of another return than the one asked for, and a read that lacks a line, stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the return that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, with the field filled in and with it empty, and gave what `step.py` gives.

## What this workflow does not do yet

- It is written and tested on a laptop only. It is not built on a cluster, not published and not started by the clock.
- What the platform puts in place of an empty form field, in the message and in `$trigger.return_id`, is not known until a cluster run. Step 3 reads an empty place as no return; a word such as null or None in its place is not an id and is read the same way, but [`../workflow.yaml`](../workflow.yaml) asks that it be recorded.
- There is no Branch step, so every stop is a failed run and not a plain reply: two ids or a latest quarter's return not awaiting preparation (step 3), a return the system does not hold (step 4), a read that is not the return asked for or lacks a line (step 5). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to file or sign, and a request to count an interruption with a figure of its own are not its job.
- A message that carries its own account of the quarter is not compared with the read. Only the return id is taken from the message. A message that holds three single quotes in a row breaks step 3.
- A run that is started twice for one return saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 7 then stops, a draft is on the return and no reply was written. The sentence of step 7 says to read the drafts of the return.
