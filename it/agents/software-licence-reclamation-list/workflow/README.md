# Software Licence Reclamation List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the reclamation run, a Tool step reads it with every measure the assets system works out, a Python Code step writes every row of the seat reclamation list and every line of its Summary from the fields and sentences the system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a reclamation run's review gives the run as scanned and what the system worked out: the product with its seats bought, assigned and in use, the year's cost of the seats to take back, and one measure for each seat the scan found, with its holder, a standing in the words of the marks, a sentence with the days without use, and a source. A line manager's answer is quoted whole in the system's sentence, and no mark turns on reading it: the system marks any answer as a case the rules hold nothing for. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A seat last used exactly 90 days before counts as not used for 90 days**, with the system's sentence that says so.
- **No seat is marked take back before its line manager has been told.** A line manager's answer asking to keep a seat is a case the rules hold nothing for, named to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The IT asset manager decides which seats are taken back, once the line managers have been told, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `reclamation_run_id`, or one message that names the reclamation run, for example "List the seats to take back for reclamation run RCL-8001." | The message, with the form's field after it |
| 2 | Find the reclamation run | Code | [`code-step-1-find-the-reclamation-run.py.txt`](code-step-1-find-the-reclamation-run.py.txt), with the message | The reclamation run's id as text, such as RCL-8001. No id, or two different ones, stop the run |
| 3 | Read the reclamation run | Tool | `get_reclamation_run_review` (assets connection), arguments `{"reclamation_run_id": "$n_find_the_reclamation_run.result"}` | The reclamation run whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the reclamation run's id, the rows, the proposal, the Summary and the author. It stops when the read is not the reclamation run asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_seat_reclamation_list` (assets connection), arguments `{"reclamation_run_id": "$n_build_the_list.json.reclamation_run_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the reclamation run's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the IT asset manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A reclamation run the system does not hold ends the run at step 3**, with the system's own words, which name the reclamation run and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Software Licence Reclamation List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`software-licence-reclamation-list.yaml`](../../../../demo-company-it/tools/workflows/software-licence-reclamation-list.yaml), and [`test_workflow_steps_software_licence_reclamation_list.py`](../../../../demo-company-it/tests/test_workflow_steps_software_licence_reclamation_list.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the assets system finishes the monthly usage scan of a software product, the arrival `reclamation-run` calls the workflow's webhook with the reclamation run's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the reclamation run, which is required. A run lists the seats of one reclamation run.

Step 2 takes the reclamation run's id by one pattern (`RCL-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the seats to take back for reclamation run RCL-8001.", the form's field after its id (`reclamation_run_id: RCL-8001` or `reclamation_run_id RCL-8001`), the form as JSON text (`{"reclamation_run_id": "RCL-8001"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a scan with one seat used within the 90 days, no seat to take back
- Company connected, two seats past the 90 days with the line manager told, one of them exactly on the limit
- Company connected, a seat past the 90 days with no message to the line manager, and a new seat never used
- Company connected, the line manager asks to keep a seat past the 90 days, which the rules hold nothing for
- Company connected, two design package seats to take back, one never used
- Company connected, a reclamation run the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to take the seats back, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can take a seat back or tell anyone.
- Company connected, a follow-up question on a seat whose line manager was not told, answered briefly. It needs a second message. The SEAT-5-3243 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `reclamation_run_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the reclamation run", choose "Browse & pick a tool", pick the company's assets connection (imported from its OpenAPI file) and `get_reclamation_run_review`, and press Attach. Check that the arguments read `{"reclamation_run_id": "$n_find_the_reclamation_run.result"}`.
4. Click the step "Save the draft", pick `save_seat_reclamation_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `reclamation_run_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RCL-8001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RCL-8001, no seat to take back, "Proposal: for the IT asset manager, no seat to take back"; RCL-8002, SEAT-2-3040 take back and SEAT-2-3041 take back, "Proposal: for the IT asset manager, take back the seats marked take back"; RCL-8003, SEAT-5-3243 tell the manager first, "Proposal: for the IT asset manager, tell the line managers first"; RCL-8004, SEAT-4-3020 rules silent, "Proposal: for the IT manager, the rules do not cover a seat"; RCL-8005, SEAT-3-3028 take back and SEAT-3-3029 take back, "Proposal: for the IT asset manager, take back the seats marked take back".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a reclamation run the system does not hold (step 3), a message without one reclamation run id (step 2), a read that is not the reclamation run asked for or does not agree with itself (step 4). Nothing is saved in any of these. The IT asset manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to take a seat back, are not its job.
- A message that carries its own account of the reclamation run is not compared with the read. Only the reclamation run's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one reclamation run saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the reclamation run and no reply was written. The sentence of step 6 says to read the drafts saved on the reclamation run.
