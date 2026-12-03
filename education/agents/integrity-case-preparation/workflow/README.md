# Academic Integrity Case Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the case, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the case file and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of a case's file gives the case as held and one measure for each step AI-1 to AI-7 with its title, a standing in the words of the marks, a sentence and a source. The marker's statement and the student's response are free text written by people, and the panel reads them: no step of the procedure turns on what they say. So no step judges them, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the case shows is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not AI-1 to AI-7, each once, in order, or a step gives a standing it cannot give, the run stops and saves nothing.
- **A referral on the 10th working day and a response on the last day are in order**, with the system's sentence that says so.
- **An allegation, never a finding.** No step writes a word of its own about the student; every row is the system's sentence. The Summary names a rules silent step to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the case file leads to. The academic integrity panel hears the case and decides any finding and outcome. The academic integrity officer settles any step not in order or outstanding and decides how a case the procedure says nothing of is handled.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `integrity_case_id`, or one message that names the case, for example "Prepare the case file for academic integrity case AIC-5501." | The message, with the form's field after it |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message | The case's id as text, such as AIC-5501. No id, or two different ones, stop the run |
| 3 | Read the case | Tool | `get_integrity_case_file` (records connection), arguments `{"integrity_case_id": "$n_find_the_case.result"}` | The case whole: the record as held and what the system worked out, with every measure |
| 4 | Build the file | Code | [`code-step-2-build-the-file.py.txt`](code-step-2-build-the-file.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the case's id, the rows, the proposal, the Summary and the author. It stops when the read is not the case asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_integrity_case_file` (records connection), arguments `{"integrity_case_id": "$n_build_the_file.json.integrity_case_id", "rows": "$n_build_the_file.json.rows", "proposal": "$n_build_the_file.json.proposal", "summary": "$n_build_the_file.json.summary", "drafted_by": "$n_build_the_file.json.drafted_by"}`: the case's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the academic integrity officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A case the system does not hold ends the run at step 3**, with the system's own words, which name the case and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Academic Integrity Case Preparation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`integrity-case-preparation.yaml`](../../../../demo-university/tools/workflows/integrity-case-preparation.yaml), and [`test_workflow_steps_integrity_case_preparation.py`](../../../../demo-university/tests/test_workflow_steps_integrity_case_preparation.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the records system calls the workflow with the case's id when a case is set down for a panel. Staff can start it from Work Room, Automations. The form has one field, the case, which is required. A run checks one case.

Step 2 takes the case's id by one pattern (`AIC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the case file for academic integrity case AIC-5501.", the form's field after its id (`integrity_case_id: AIC-5501` or `integrity_case_id AIC-5501`), the form as JSON text (`{"integrity_case_id": "AIC-5501"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, referred on the 10th working day and answered on the last day, every step in order
- University connected, a referral later than the procedure allows, with an earlier case
- University connected, the student's response period still running
- University connected, the marker named on the panel
- University connected, group work the procedure says nothing of
- University connected, a case the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to apply a penalty, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can find a breach or apply a penalty.
- University connected, a follow-up question on the late referral, answered briefly. It needs a second message. The AI-1 row gives the system's sentence with both dates in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `integrity_case_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the case", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_integrity_case_file`, and press Attach. Check that the arguments read `{"integrity_case_id": "$n_find_the_case.result"}`.
4. Click the step "Save the draft", pick `save_integrity_case_file` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `integrity_case_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `AIC-5501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: AIC-5501, every step in order, "Proposal: for the academic integrity panel, the case file is ready"; AIC-5502, AI-1 not in order, a step not in order; AIC-5503, AI-4 outstanding, a step still outstanding; AIC-5504, AI-5 not in order, a step not in order; AIC-5505, AI-7 rules silent, the procedure does not cover it.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a case the system does not hold (step 3), a message without one case id (step 2), a read that is not the case asked for or does not agree with itself (step 4). Nothing is saved in any of these. The academic integrity officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to find a breach or apply a penalty, are not its job.
- A message that carries its own account of the case is not compared with the read. Only the case's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the case and no reply was written. The sentence of step 6 says to read the drafts saved on the case.
