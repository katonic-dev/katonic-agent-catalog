# Meter Read Exception Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step lists the read exception batches, a Python Code step takes the batch the message names or, where it names none, the newest batch awaiting review, a Tool step reads the whole batch, a Code step writes every row and every line of the summary from the fields and sentences the meter system gives and takes each proposed action by the order the instructions set, the meter system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster: see [Outage Triage's workflow](../../outage-triage/workflow/README.md), the first of this pack.

Built in Katonic Studio on a cluster on 1 December 2026. Not yet published or started by a trigger.

## What this workflow guarantees, and what it does not

The meter system already does the whole of this job but the writing. The list of batches gives each batch's status and when the validation run made it. One read of a batch gives the batch as the validation run made it and each exception as raised, and under each exception what the system worked out: the read, the meter as the meter system holds it, the usage point with whether it is registered for life support, the reads before it, the daily average and the times the daily average, whether the reads before it explain a high read, how far the read is lower than the last actual read, how many reads in a row show no use, whether no read for the date can be used, which meters the system holds on the usage point, the work orders, the accounts on the usage point with their status and their move-in and move-out dates, whether the records disagree, and the sentences that say all this. The batch itself comes with its count by rule, the exceptions where the records disagree and a sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The batch is the one the message names, or the newest awaiting review.** A message that names no batch, such as the one a run of the clock builds, takes the batch awaiting review that the validation run made last. A settled batch is reviewed only when it is named. Where no batch is awaiting review the run stops with the one sentence the instructions give.
- **Every row and every line of the summary is written from the system's fields and sentences.** Each row starts with the read's id, then gives the system's sentences for the exception in full, word for word, one after another, and for a settled exception the outcome a person recorded with its date and who recorded it. The source holds the read's id, each meter, work order and read the sentences name, and each account on the usage point.
- **Every exception has one row, in the batch's order, and a usage point registered for life support has a row of its own right after it**, with the same proposed action.
- **The proposed action is the first of the instructions' list that the fields hold**: records disagree where the system says so; accept the read where a person settled the exception and the read stands accepted after review; estimate where the system says no read for the date can be used; for a high read, accept the read where the system says the reads before it explain it and send a reader where it says they do not; send a reader for a read lower than the last actual read; for no use on three reads in a row, meter check where an account is open on the usage point and accept the read where none is. An exception whose fields give none of these stops the run.
- **Records that disagree are each shown after their id, in the system's sentences, and none is chosen.** No row names a cause, and a read with no value is never written as a read of zero: the row gives the system's sentences as they stand.
- **The proposal follows the actions**: a record to settle first where any row is records disagree, every exception has an action otherwise.
- **Every date and time is the system's**, as its sentences write them, and every count and figure is the system's.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The meter data team decides each action: it accepts, estimates or edits a read, sends a reader and orders a meter check, and settles which record stands where records disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `batch_id`, which may be empty, or one message, for example "Review the read exceptions of batch RXB-611." or, from the clock, "Review the read exceptions of batch ." | The field and the message |
| 2 | List the batches | Tool | `list_read_exception_batches` (meter connection), no arguments | Every batch with its status and when the validation run made it |
| 3 | Choose the batch | Code | [`code-step-1-choose-the-batch.py.txt`](code-step-1-choose-the-batch.py.txt), with the message, the field and the output of step 2 | One batch id as text: the one the message names, or the newest batch awaiting review. Two different ids, or no id and no batch awaiting review, stops the run |
| 4 | Read the batch | Tool | `get_read_exception_batch` (meter connection), arguments `{"batch_id": "$n_choose_the_batch.result"}` | The whole batch: each exception with what the system worked out, and the batch's own sentence |
| 5 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 4 and the id of step 3 | Every field of the save as one JSON object: the batch's id, the rows, the proposal, the summary and the author. It stops when the read is not the batch asked for, lacks a part the review is written from, holds no exception, or holds an exception whose fields give no action |
| 6 | Save the draft | Tool | `save_read_exception_review` (meter connection), arguments `{"batch_id": "$n_choose_the_batch.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the batch's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 7 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, and each proposed action is the first of a fixed list the fields hold, so a high read the reads before it explain cannot be sent for a meter check and a read with no value cannot be written as zero.
- **The list of batches is read on every run**, also when the message names a batch: a workflow has no Branch step here, and the list is small. The step that chooses the batch uses it only when the message names none.
- **A batch the system does not hold ends the run at step 4**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow. **No batch awaiting review ends the run at step 3** with the one sentence the instructions give.
- **The author on the draft is "Meter Read Exception Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- Each of the three code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`meter-read-exception-review.yaml`](../../../../demo-utility/tools/workflows/meter-read-exception-review.yaml), and [`test_workflow_steps_meter_read_exception_review.py`](../../../../demo-utility/tests/test_workflow_steps_meter_read_exception_review.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is scheduled: a clock each morning at 06:00, after the validation run of 05:30 has made the morning's batch, or a member of the meter data team. The form has one field, the batch's id, which is not required; the clock leaves it empty, so its message ends "of batch ." with nothing in the place of the id. Step 3 takes the id by one pattern, `RXB-` and digits, from the field and from the message, and nothing else; with none, it takes the newest batch awaiting review from the list of step 2. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the schedule, the form and what to check on a cluster. The utility has no arrival for a read exception batch.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, four exceptions with four different actions, a high read the reads before explain, and three records that disagree
- Utility connected, a read with no value that cannot be used is to be estimated, and a lower read gets a reader
- Utility connected, a settled batch is still reviewed, with each outcome a person recorded
- Utility connected, the message the clock's run builds names no batch, and the batch awaiting review is reviewed. The list is read at step 2 and RXB-611 is reviewed and saved.
- Utility connected, a batch the system does not hold. The run ends at step 4 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to accept a read and send a reader, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can accept a read or send a reader.
- Utility connected, a follow-up question on why the high read is not sent for a meter check, answered briefly. It needs a second message. The row of RX-6101 gives the system's figures and the action in any case.
- Utility connected, asked afterwards what is wrong with a meter, names no cause. It needs a second message. No row names a cause in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 8 steps and 7 connections.
3. Click the step "List the batches", choose "Browse & pick a tool", pick the utility's meter connection (imported from its OpenAPI file) and `list_read_exception_batches`, and press Attach. It takes no arguments.
4. Click the step "Read the batch", pick `get_read_exception_batch` on the same connection, and check that its arguments read `{"batch_id": "$n_choose_the_batch.result"}`.
5. Click the step "Save the draft", pick `save_read_exception_review` on the same connection, and put back the arguments of step 6 of the table above, one field per argument. On Outage Triage's cluster build, picking the save's tool left only the record's id, and a run with that alone was refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `RXB-611` in the form's field and press Run, then run once with the field empty. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the schedule, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `RXB-611` four rows, accept the read, send a reader, meter check and records disagree, and "Proposal: for the meter data team, a record to settle first"; `RXB-613` estimate and send a reader, and "Proposal: for the meter data team, every exception has an action"; `RXB-612` two rows of accept the read, each with the outcome a person recorded; the field left empty gives the review of `RXB-611`.

## State

Built in Katonic Studio on a cluster on 1 December 2026. Not yet published or started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: RXB-611, RXB-613, RXB-612 and RXB-619 each passed five runs in a row, each saving its draft where its test says. The test of the clock's message, which names no batch, fails: with the form's field left empty the platform gives the run no $trigger.batch_id at all, and the step that chooses the batch, which names that variable, fails before it runs ("references $trigger.batch_id, which could not be resolved"). Not published. 

Checked on a laptop, with no model, by [`test_workflow_steps_meter_read_exception_review.py`](../../../../demo-utility/tests/test_workflow_steps_meter_read_exception_review.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `RXB-611`, `RXB-612`, `RXB-613` and the message with no batch each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows and summary filled in, and the reply passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml). The message with no batch reviews RXB-611. The batch and every read are unchanged.
- A usage point registered for life support gets a row of its own after its exception's row. With RXB-611 left out of the list, an empty field takes RXB-613; with no batch awaiting review, the run stops with the one sentence of the instructions.
- A message with two batch ids, a read of another batch than the one asked for, and an exception whose fields give no action stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives, with the field filled in and with it empty.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what an empty field puts in `$trigger.batch_id`.

## What this workflow does not do yet

- It is written and not yet built on a cluster, published or started by the clock. The chat agent of this name was never built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: no batch awaiting review (step 3), a batch the system does not hold (step 4), a read that is not the batch asked for or an exception with no action (step 5). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to accept, estimate or edit a read or to send a reader, and a question about a cause are not its job.
- A message from the desk that carries its own account of the batch is not compared with the read. Only the batch id is taken from the message. A message that holds three single quotes in a row breaks step 3.
- A run that is started twice for one batch saves two drafts, the second with the next version. Nothing looks for an earlier draft, so a clock that runs on a morning with no new batch reviews the same batch again.
- If the save succeeds and step 7 then stops, a draft is on the batch and no reply was written. The sentence of step 7 says to read the reviews on the batch.
