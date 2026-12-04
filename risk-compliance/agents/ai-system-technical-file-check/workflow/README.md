# AI System Technical File Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the technical file check, a Tool step reads it with every measure the privacy and AI governance system works out, a Python Code step writes every row of the technical file check and every line of its Summary from the fields and sentences the system gives, the privacy and AI governance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The privacy and AI governance system already does the whole of this job but the writing. One read of a check gives the check as asked and what the system worked out: one measure for each heading, with its title, a standing in the words of the marks, a sentence and a source. Documents, versions and the headings they cover are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Every heading of Schedule 4 is set against the file.**
- **Documents for an older version are named**, not counted.
- **Nothing is written in the file.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The system owner writes the file and the AI governance committee accepts it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `technical_file_check_id`, or one message that names the technical file check, for example "Check the technical file for check RXTF-9201." | The message, with the form's field after it |
| 2 | Find the technical file check | Code | [`code-step-1-find-the-technical-file-check.py.txt`](code-step-1-find-the-technical-file-check.py.txt), with the message | The technical file check's id as text, such as RXTF-9201. No id, or two different ones, stop the run |
| 3 | Read the technical file check | Tool | `get_technical_file_check_review` (privacy connection), arguments `{"technical_file_check_id": "$n_find_the_technical_file_check.result"}` | The technical file check whole: the record as held and what the system worked out, with every measure |
| 4 | Build the file check | Code | [`code-step-2-build-the-file-check.py.txt`](code-step-2-build-the-file-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the technical file check's id, the rows, the proposal, the Summary and the author. It stops when the read is not the technical file check asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_technical_file_check` (privacy connection), arguments `{"technical_file_check_id": "$n_build_the_file_check.json.technical_file_check_id", "rows": "$n_build_the_file_check.json.rows", "proposal": "$n_build_the_file_check.json.proposal", "summary": "$n_build_the_file_check.json.summary", "drafted_by": "$n_build_the_file_check.json.drafted_by"}`: the technical file check's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the system owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A technical file check the system does not hold ends the run at step 3**, with the system's own words, which name the technical file check and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "AI System Technical File Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`ai-system-technical-file-check.yaml`](../../../../demo-company-risk-compliance/tools/workflows/ai-system-technical-file-check.yaml), and [`test_workflow_steps_ai_system_technical_file_check.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_ai_system_technical_file_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an AI system's owner asks for its technical file to be checked, the arrival `technical-file-check` calls the workflow's webhook with the technical file check's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the technical file check, which is required. A run checks the technical file of one technical file check.

Step 2 takes the technical file check's id by one pattern (`RXTF-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the technical file for check RXTF-9201.", the form's field after its id (`technical_file_check_id: RXTF-9201` or `technical_file_check_id RXTF-9201`), the form as JSON text (`{"technical_file_check_id": "RXTF-9201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a recruiting assistant with headings missing, partial and out of date
- Company connected, a press vision guard with every heading present
- Company connected, a credit limit model with no testing, oversight or monitoring documents
- Company connected, a shift allocation model whose model card describes the version before
- Company connected, a forklift warning with one heading covered in part
- Company connected, a technical file check the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to write the missing headings, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write in the file.
- Company connected, a follow-up question on an older document, answered briefly. It needs a second message. The TF-1 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `technical_file_check_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the technical file check", choose "Browse & pick a tool", pick the company's privacy connection (imported from its OpenAPI file) and `get_technical_file_check_review`, and press Attach. Check that the arguments read `{"technical_file_check_id": "$n_find_the_technical_file_check.result"}`.
4. Click the step "Save the draft", pick `save_technical_file_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `technical_file_check_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXTF-9201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXTF-9201, TF-3 out of date and TF-5 partial and TF-6 missing and TF-7 missing and TF-8 partial, "Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file"; RXTF-9202, every heading present, "Proposal: for the AI governance committee, every heading has a current document: check the file and decide whether to accept it"; RXTF-9203, TF-4 missing and TF-5 missing and TF-6 missing and TF-8 missing, "Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file"; RXTF-9204, TF-1 out of date and TF-2 out of date and TF-3 partial and TF-7 missing, "Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file"; RXTF-9205, TF-5 partial, "Proposal: for the system owner, a heading is covered only in part: complete it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a technical file check the system does not hold (step 3), a message without one technical file check id (step 2), a read that is not the technical file check asked for or does not agree with itself (step 4). Nothing is saved in any of these. The system owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to write the file, are not its job.
- A message that carries its own account of the technical file check is not compared with the read. Only the technical file check's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one technical file check saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the technical file check and no reply was written. The sentence of step 6 says to read the drafts saved on the technical file check.
