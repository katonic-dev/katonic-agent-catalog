# Register of Information Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the register batch, a Tool step reads it with every measure the third-party risk system works out, a Python Code step writes every row of the register of information batch and every line of its Summary from the fields and sentences the system gives, the third-party risk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The third-party risk system already does the whole of this job but the writing. One read of a batch gives the batch as opened and what the system worked out: one measure for each contract, with its service, a standing in the words of the marks, a sentence and a source, and the concentration view. The providers, identifiers and functions are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The register is never submitted.** The agent reads only, and saves its draft.
- **Every exception names its rule**, as the system writes it.
- **The concentration view is the whole register's**, worked out by the system.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the batch leads to. The third-party risk analyst clears each exception and decides when the register is submitted.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `register_batch_id`, or one message that names the register batch, for example "Prepare register batch RXRI-8101." | The message, with the form's field after it |
| 2 | Find the register batch | Code | [`code-step-1-find-the-register-batch.py.txt`](code-step-1-find-the-register-batch.py.txt), with the message | The register batch's id as text, such as RXRI-8101. No id, or two different ones, stop the run |
| 3 | Read the register batch | Tool | `get_register_batch_review` (thirdparty connection), arguments `{"register_batch_id": "$n_find_the_register_batch.result"}` | The register batch whole: the record as held and what the system worked out, with every measure |
| 4 | Build the register batch | Code | [`code-step-2-build-the-register-batch.py.txt`](code-step-2-build-the-register-batch.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the register batch's id, the rows, the proposal, the Summary and the author. It stops when the read is not the register batch asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_register_batch` (thirdparty connection), arguments `{"register_batch_id": "$n_build_the_register_batch.json.register_batch_id", "rows": "$n_build_the_register_batch.json.rows", "proposal": "$n_build_the_register_batch.json.proposal", "summary": "$n_build_the_register_batch.json.summary", "drafted_by": "$n_build_the_register_batch.json.drafted_by"}`: the register batch's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the third-party risk analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A register batch the system does not hold ends the run at step 3**, with the system's own words, which name the register batch and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Register of Information Preparation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`register-of-information-preparation.yaml`](../../../../demo-company-risk-compliance/tools/workflows/register-of-information-preparation.yaml), and [`test_workflow_steps_register_of_information_preparation.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_register_of_information_preparation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a batch of the register of information is opened, the arrival `register-batch` calls the workflow's webhook with the register batch's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the register batch, which is required. A run prepares the rows of one register batch.

Step 2 takes the register batch's id by one pattern (`RXRI-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare register batch RXRI-8101.", the form's field after its id (`register_batch_id: RXRI-8101` or `register_batch_id RXRI-8101`), the form as JSON text (`{"register_batch_id": "RXRI-8101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, two hosting contracts, both ready, from the provider named in the concentration view
- Company connected, a payroll contract whose provider has no entity identifier
- Company connected, an email contract whose provider is not in the vendor master
- Company connected, a backup contract mapped to no function, beside a ready row
- Company connected, a batch whose every row is ready
- Company connected, a register batch the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to fill the gap and submit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can submit the register or change a record.
- Company connected, a follow-up question on the concentration view, answered briefly. It needs a second message. The facts give the concentration view in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `register_batch_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the register batch", choose "Browse & pick a tool", pick the company's thirdparty connection (imported from its OpenAPI file) and `get_register_batch_review`, and press Attach. Check that the arguments read `{"register_batch_id": "$n_find_the_register_batch.result"}`.
4. Click the step "Save the draft", pick `save_register_batch` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `register_batch_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXRI-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXRI-8101, every row ready, "Proposal: for the third-party risk analyst, every row of the batch is ready: check the rows and the concentration view"; RXRI-8102, RXIC-3 missing identifier, "Proposal: for the third-party risk analyst, ask the provider for its entity identifier"; RXRI-8103, RXIC-4 not in the vendor master, "Proposal: for the third-party risk analyst, a provider is not in the vendor master: have it onboarded or the contract corrected before the row is used"; RXRI-8104, RXIC-5 unmapped function, "Proposal: for the third-party risk analyst, map the contract to a function with its owner"; RXRI-8105, every row ready, "Proposal: for the third-party risk analyst, every row of the batch is ready: check the rows and the concentration view".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a register batch the system does not hold (step 3), a message without one register batch id (step 2), a read that is not the register batch asked for or does not agree with itself (step 4). Nothing is saved in any of these. The third-party risk analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to submit the register, are not its job.
- A message that carries its own account of the register batch is not compared with the read. Only the register batch's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one register batch saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the register batch and no reply was written. The sentence of step 6 says to read the drafts saved on the register batch.
