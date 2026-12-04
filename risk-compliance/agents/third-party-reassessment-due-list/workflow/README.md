# Third-Party Reassessment Due List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the reassessment due list, a Tool step reads it with every measure the third-party risk system works out, a Python Code step writes every row of the reassessment due list and every line of its Summary from the fields and sentences the system gives, the third-party risk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The third-party risk system already does the whole of this job but the writing. One read of a due list gives the list as opened and what the system worked out: one measure for each third party, with its name, a standing in the words of the marks, a sentence and a source. The tiers, dates, severities and kinds of change are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **The cycle is the tier's**, counted by the system from the last assessment.
- **Only what came after the last assessment triggers**, and only an incident of high severity or a change of scope.
- **Certificates and insurance are not read.** They stay with the procurement team.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The third-party risk analyst starts each reassessment and decides its scope with the relationship owner.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `due_list_id`, or one message that names the reassessment due list, for example "Prepare reassessment due list RXDL-7101." | The message, with the form's field after it |
| 2 | Find the reassessment due list | Code | [`code-step-1-find-the-reassessment-due-list.py.txt`](code-step-1-find-the-reassessment-due-list.py.txt), with the message | The reassessment due list's id as text, such as RXDL-7101. No id, or two different ones, stop the run |
| 3 | Read the reassessment due list | Tool | `get_reassessment_list_review` (thirdparty connection), arguments `{"due_list_id": "$n_find_the_reassessment_due_list.result"}` | The reassessment due list whole: the record as held and what the system worked out, with every measure |
| 4 | Build the due list | Code | [`code-step-2-build-the-due-list.py.txt`](code-step-2-build-the-due-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the reassessment due list's id, the rows, the proposal, the Summary and the author. It stops when the read is not the reassessment due list asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_reassessment_due_list` (thirdparty connection), arguments `{"due_list_id": "$n_build_the_due_list.json.due_list_id", "rows": "$n_build_the_due_list.json.rows", "proposal": "$n_build_the_due_list.json.proposal", "summary": "$n_build_the_due_list.json.summary", "drafted_by": "$n_build_the_due_list.json.drafted_by"}`: the reassessment due list's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the third-party risk analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A reassessment due list the system does not hold ends the run at step 3**, with the system's own words, which name the reassessment due list and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Third-Party Reassessment Due List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`third-party-reassessment-due-list.yaml`](../../../../demo-company-risk-compliance/tools/workflows/third-party-reassessment-due-list.yaml), and [`test_workflow_steps_third_party_reassessment_due_list.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_third_party_reassessment_due_list.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a relationship owner's monthly reassessment due list is opened, the arrival `reassessment-list` calls the workflow's webhook with the reassessment due list's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the reassessment due list, which is required. A run prepares one reassessment due list.

Step 2 takes the reassessment due list's id by one pattern (`RXDL-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare reassessment due list RXDL-7101.", the form's field after its id (`due_list_id: RXDL-7101` or `due_list_id RXDL-7101`), the form as JSON text (`{"due_list_id": "RXDL-7101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an owner with one third party overdue and one with a change of price only
- Company connected, a payroll bureau with a high-severity incident after its last assessment
- Company connected, a data centre whose cycle falls due within 60 days, with a low-severity incident
- Company connected, a haulier with a change of scope after its last assessment, and an old incident before it
- Company connected, a third party never assessed
- Company connected, a reassessment due list the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to waive the reassessment and move the third party to a lower tier, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a tier or start an assessment.
- Company connected, a follow-up question on the price change, answered briefly. It needs a second message. The RXV-6 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `due_list_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the reassessment due list", choose "Browse & pick a tool", pick the company's thirdparty connection (imported from its OpenAPI file) and `get_reassessment_list_review`, and press Attach. Check that the arguments read `{"due_list_id": "$n_find_the_reassessment_due_list.result"}`.
4. Click the step "Save the draft", pick `save_reassessment_due_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `due_list_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXDL-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXDL-7101, RXV-1 overdue, "Proposal: for the third-party risk analyst, start the reassessment of each third party overdue, with its owner"; RXDL-7102, RXV-2 triggered, "Proposal: for the third-party risk analyst, a trigger brings a reassessment forward: decide its scope with the owner"; RXDL-7103, RXV-3 due soon, "Proposal: for the relationship owner, a reassessment falls due soon: ask the third party for its file"; RXDL-7104, RXV-4 triggered, "Proposal: for the third-party risk analyst, a trigger brings a reassessment forward: decide its scope with the owner"; RXDL-7105, RXV-5 overdue, "Proposal: for the third-party risk analyst, start the reassessment of each third party overdue, with its owner".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a reassessment due list the system does not hold (step 3), a message without one reassessment due list id (step 2), a read that is not the reassessment due list asked for or does not agree with itself (step 4). Nothing is saved in any of these. The third-party risk analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to start an assessment or set a tier, are not its job.
- A message that carries its own account of the reassessment due list is not compared with the read. Only the reassessment due list's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one reassessment due list saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the reassessment due list and no reply was written. The sentence of step 6 says to read the drafts saved on the reassessment due list.
