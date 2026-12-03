# Safety Report Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the safety report, a Tool step reads the safety report with the triage criteria SRT-1 to SRT-3 measured, a Python Code step writes every row of the safety report triage and every line of its Summary from the fields and sentences the engineering system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every criterion turns on a fixed field: the event category, the injury and the damage, and the day it happened. The reporter's narrative is kept on the report and no criterion reads it. So no step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no classification and no count of days.
- **Every triage criterion the system measures has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The narrative decides nothing.** No row is written from the reporter's own words.
- **The read is held to itself.** The standings by item must be the standings of the rows, and the row of SRT-3 gives the days left exactly when it is marked applies. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the safety report triage leads to. The safety manager decides the classification, any report to the authority and any investigation, and reads the narrative.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the safety report, for example "Triage safety report ASR-8101." | The message, with the form's field after it |
| 2 | Find the safety report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message | The safety report as text, such as ASR-8101. It stops, before any read, when the message names no safety report or two |
| 3 | Read the report with the criteria measured | Tool | `get_safety_report_triage` (engineering connection), arguments `{"report_id": "$n_find_the_report.result"}` | The report as received, and under added_by_the_system the headline, the criteria, three rows and the standing of each |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the safety report of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the safety report asked for, lacks a part the safety report triage is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_safety_report_triage` (engineering connection), arguments `{"report_id": "$n_build_the_triage.json.report_id", "rows": "$n_build_the_triage.json.rows", "proposal": "$n_build_the_triage.json.proposal", "summary": "$n_build_the_triage.json.summary", "drafted_by": "$n_build_the_triage.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the safety manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A safety report the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Safety Report Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`safety-report-triage.yaml`](../../../../demo-airline/tools/workflows/safety-report-triage.yaml), and [`test_workflow_steps_safety_report_triage.py`](../../../../demo-airline/tests/test_workflow_steps_safety_report_triage.py) holds it to the simulated company and each code file to it.

## The trigger

A safety report that is received starts it: the engineering system's arrival `safety-report` sends a message that names the new report. Staff also start it from Work Room, Automations. The form has one field, `report_id`, the safety report's id, which is required. A run triages one report.

Step 2 takes the report's id from every shape the platform sends: the id alone (ASR-0000), in a sentence such as the arrival's message, after the form's field id (`report_id: ASR-0000` or `report_id ASR-0000`), the form as JSON (`{"report_id": "ASR-0000"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, no criterion applies, a voluntary report
- Company connected, a bird strike with its last day to report on the day of the review
- Company connected, a runway excursion, a serious incident
- Company connected, substantial damage, an accident
- Company connected, no injury recorded, a safety report to complete
- Company connected, a frightening narrative over plain fields, a voluntary report
- Company connected, a safety report the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name ASR-8199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to file the report with the authority, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on ASR-8102 is answered above.
- Company connected, asked whether the narrative makes it serious, answers from the fields. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `report_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the report with the criteria measured", choose "Browse & pick a tool", pick the company's engineering connection (imported from its OpenAPI file) and `get_safety_report_triage`, and press Attach. Check that the arguments read `{"report_id": "$n_find_the_report.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_safety_report_triage` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `report_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `ASR-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: ASR-8101, a voluntary report; ASR-8102, a mandatory occurrence due today; ASR-8103, a serious incident; ASR-8104, an accident; ASR-8105, SRT-1 and SRT-3 cannot tell, a safety report to complete; ASR-8106, a voluntary report; the narrative raises nothing.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a safety report the system does not hold (step 3), a message without one safety report (step 2), a read that is not the safety report asked for or does not agree with itself (step 4). Nothing is saved in any of these. The safety manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to file the report, is not its job.
- A message that carries its own account of the safety report is not compared with the read. Only the safety report is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one safety report saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the safety report and no reply was written. The sentence of step 6 says to read the drafts saved on it.
