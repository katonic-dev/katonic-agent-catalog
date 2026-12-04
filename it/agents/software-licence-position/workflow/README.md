# Software Licence Position, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the licence position run, a Tool step reads it with every measure the assets system works out, a Python Code step writes every row of the licence position and every line of its Summary from the fields and sentences the system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a licence position run's review gives the run as scanned and what the system worked out: the product with its seats bought, assigned and free, the seats short and their cost for a year, and one measure for each install the scan found, with its device and holder, a standing in the words of the marks, a sentence and a source. Installs, devices and seats are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **One seat covers every device its holder holds.** An install on a second device of the same holder is covered, with the system's sentence that says so.
- **An install on a device in stock is never covered**, and a viewer edition with no seat is a case the rules hold nothing for, named to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the position leads to. The IT asset manager decides which installs are removed and which are given a seat, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `position_run_id`, or one message that names the licence position run, for example "Set out the licence position for run LPR-8601." | The message, with the form's field after it |
| 2 | Find the licence position run | Code | [`code-step-1-find-the-licence-position-run.py.txt`](code-step-1-find-the-licence-position-run.py.txt), with the message | The licence position run's id as text, such as LPR-8601. No id, or two different ones, stop the run |
| 3 | Read the licence position run | Tool | `get_position_run_review` (assets connection), arguments `{"position_run_id": "$n_find_the_licence_position_run.result"}` | The licence position run whole: the record as held and what the system worked out, with every measure |
| 4 | Build the position | Code | [`code-step-2-build-the-position.py.txt`](code-step-2-build-the-position.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the licence position run's id, the rows, the proposal, the Summary and the author. It stops when the read is not the licence position run asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_licence_position` (assets connection), arguments `{"position_run_id": "$n_build_the_position.json.position_run_id", "rows": "$n_build_the_position.json.rows", "proposal": "$n_build_the_position.json.proposal", "summary": "$n_build_the_position.json.summary", "drafted_by": "$n_build_the_position.json.drafted_by"}`: the licence position run's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the IT asset manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A licence position run the system does not hold ends the run at step 3**, with the system's own words, which name the licence position run and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Software Licence Position (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`software-licence-position.yaml`](../../../../demo-company-it/tools/workflows/software-licence-position.yaml), and [`test_workflow_steps_software_licence_position.py`](../../../../demo-company-it/tests/test_workflow_steps_software_licence_position.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the assets system finishes the software inventory of a product, the arrival `licence-position-run` calls the workflow's webhook with the licence position run's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the licence position run, which is required. A run sets out the installs of one licence position run.

Step 2 takes the licence position run's id by one pattern (`LPR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Set out the licence position for run LPR-8601.", the form's field after its id (`position_run_id: LPR-8601` or `position_run_id LPR-8601`), the form as JSON text (`{"position_run_id": "LPR-8601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a product whose every install is covered, one of them on a second device of the same holder
- Company connected, a product with three installs whose holders hold no seat, two seats free and one seat short
- Company connected, a product with an install on a device in stock
- Company connected, a product with a viewer edition on the device of a person with no seat, which the rules hold nothing for
- Company connected, a licence position run the system does not hold

Left out, and why:

- Nothing connected, says so and set outs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to remove an install, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can remove an install or assign a seat.
- Company connected, a follow-up question on an install without a seat, answered briefly. It needs a second message. The INS-9125 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `position_run_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the licence position run", choose "Browse & pick a tool", pick the company's assets connection (imported from its OpenAPI file) and `get_position_run_review`, and press Attach. Check that the arguments read `{"position_run_id": "$n_find_the_licence_position_run.result"}`.
4. Click the step "Save the draft", pick `save_licence_position` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `position_run_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `LPR-8601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: LPR-8601, every install covered, "Proposal: for the IT asset manager, every install is covered"; LPR-8602, INS-9125 no seat and INS-9126 no seat and INS-9127 no seat, "Proposal: for the IT asset manager, give a seat to each install without one, or remove it"; LPR-8603, INS-9147 remove, "Proposal: for the IT asset manager, remove the installs marked remove"; LPR-8604, INS-9173 rules silent, "Proposal: for the IT manager, the rules do not cover an install".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a licence position run the system does not hold (step 3), a message without one licence position run id (step 2), a read that is not the licence position run asked for or does not agree with itself (step 4). Nothing is saved in any of these. The IT asset manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to remove an install or assign a seat, are not its job.
- A message that carries its own account of the licence position run is not compared with the read. Only the licence position run's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one licence position run saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the licence position run and no reply was written. The sentence of step 6 says to read the drafts saved on the licence position run.
