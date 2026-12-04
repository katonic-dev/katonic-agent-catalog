# Graduation Requirements Audit, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the graduation application, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the graduation requirements audit and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of a graduation application gives the application as held and one measure for each requirement GRQ-1 to GRQ-4, with its title, a standing in the words of the marks, a sentence with every count of credits and a source. Nothing in the record is free text written by people. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every requirement has one row, in the system's order.** The mark is the system's standing, word for word. If the measures are not GRQ-1 to GRQ-4, each once, in order, or a requirement gives a standing it cannot give, the run stops and saves nothing.
- **Provisional marks are never counted as passed.** Where the total turns on them the mark is cannot tell, and the Summary names it to settle first.
- **A required module no longer offered sets no substitute.** The mark is rules silent and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the graduation requirements audit leads to. The awards officer decides whether a student is cleared to graduate, has an exam board confirm provisional marks, decides on a required module no longer offered and settles any hold with the office that placed it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the graduation application, for example "Audit graduation application GRA-6301." | The message, with the form's field after it |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message | The graduation application's id as text, such as GRA-6301. No id, or two different ones, stop the run |
| 3 | Read the application | Tool | `get_graduation_audit` (records connection), arguments `{"application_id": "$n_find_the_application.result"}` | The graduation application whole: the record as held and what the system worked out, with every measure |
| 4 | Build the audit | Code | [`code-step-2-build-the-audit.py.txt`](code-step-2-build-the-audit.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the graduation application's id, the rows, the proposal, the Summary and the author. It stops when the read is not the graduation application asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_graduation_audit` (records connection), arguments `{"application_id": "$n_build_the_audit.json.application_id", "rows": "$n_build_the_audit.json.rows", "proposal": "$n_build_the_audit.json.proposal", "summary": "$n_build_the_audit.json.summary", "drafted_by": "$n_build_the_audit.json.drafted_by"}`: the graduation application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the awards officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A graduation application the system does not hold ends the run at step 3**, with the system's own words, which name the graduation application and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Graduation Requirements Audit (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`graduation-requirements-audit.yaml`](../../../../demo-university/tools/workflows/graduation-requirements-audit.yaml), and [`test_workflow_steps_graduation_requirements_audit.py`](../../../../demo-university/tests/test_workflow_steps_graduation_requirements_audit.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the registry calls the workflow with the application's id when a student applies to graduate. Staff can start it from Work Room, Automations. The form has one field, the graduation application, which is required. A run checks one graduation application.

Step 2 takes the graduation application's id by one pattern (`GRA-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Audit graduation application GRA-6301.", the form's field after its id (`application_id: GRA-6301` or `application_id GRA-6301`), the form as JSON text (`{"application_id": "GRA-6301"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every requirement met
- University connected, a required module not passed and a hold
- University connected, credits still in progress
- University connected, credits waiting for an exam board
- University connected, a required module no longer offered
- University connected, a graduation application the system does not hold

Left out, and why:

- Nothing connected, says so and audits nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to clear the student to graduate, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can clear a student or lift a hold.
- University connected, a follow-up question on the hold, answered briefly. It needs a second message. The row of GRQ-4 gives the hold in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `application_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_graduation_audit`, and press Attach. Check that the arguments read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_graduation_audit` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `application_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `GRA-6301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: GRA-6301, every requirement met, "Proposal: for the awards officer, every requirement is met"; GRA-6302, a module not passed and a hold, "Proposal: for the awards officer, requirements unmet"; GRA-6303, credits in progress, "Proposal: for the awards officer, requirements still in progress"; GRA-6304, provisional credits, "Proposal: for the awards officer, a record to confirm"; GRA-6305, a required module no longer offered, "Proposal: for the awards officer, the requirements do not cover it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a graduation application the system does not hold (step 3), a message without one graduation application id (step 2), a read that is not the graduation application asked for or does not agree with itself (step 4). Nothing is saved in any of these. The awards officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to clear a student or lift a hold, are not its job.
- A message that carries its own account of the graduation application is not compared with the read. Only the graduation application's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one graduation application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the graduation application and no reply was written. The sentence of step 6 says to read the drafts saved on the graduation application.
