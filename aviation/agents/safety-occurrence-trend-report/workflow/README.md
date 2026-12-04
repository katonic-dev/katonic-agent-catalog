# Safety Occurrence Trend Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the month, a Tool step reads the month's occurrences by event category with each measured against the alert level of the twelve months before, a Python Code step writes every row of the safety occurrence trend report and every line of its Summary from the fields and sentences the engineering system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: a count against an average and a standard deviation. The category is printed as recorded and decides nothing. No step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no average, no standard deviation and no alert level.
- **Every event category the system gives has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The rows come above the alert level first.** Then cannot tell, then within, as the system gives them.
- **The read is held to itself.** The standings by item must be the standings of the rows, each mark must agree with the count and the alert level the row gives, and the rows must come in that order. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the safety occurrence trend report leads to. The safety manager decides what is looked into.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Report the safety occurrence trend for 2026-09." | The message, with the form's field after it |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | The month as text, such as 2026-09, or last when the message names none. It stops, before any read, when the message names two months |
| 3 | Read the month's occurrences measured | Tool | `get_occurrence_trend_report` (engineering connection), arguments `{"month": "$n_find_month.result"}` | The month, and under added_by_the_system the headline, how the alert level is set, one row for each event category and the standing of each |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the month asked for, lacks a part the safety occurrence trend report is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_occurrence_trend_report` (engineering connection), arguments `{"month": "$n_build_the_report.json.month", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the safety manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A month the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Safety Occurrence Trend Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`safety-occurrence-trend-report.yaml`](../../../../demo-airline/tools/workflows/safety-occurrence-trend-report.yaml), and [`test_workflow_steps_safety_occurrence_trend_report.py`](../../../../demo-airline/tests/test_workflow_steps_safety_occurrence_trend_report.py) holds it to the simulated company and each code file to it.

## The trigger

The clock starts it on the 3rd of each month at 06:00 for the month before, and staff start it from Work Room, Automations for any month held. The form has one field, `month`, the month as YYYY-MM or in words, which is not required: left empty, as the clock leaves it, the run reads the month before the company's month. A run reports one month.

Step 2 takes the month from every shape the platform sends: YYYY-MM alone, in words (Mar 2027 or March 2027), in a sentence, after the form's field id (`month: 2027-03` or `month 2027-03`), the form as JSON (`{"month": "2027-03"}`), and the message with the form's field after it. With no month, as the clock sends it, it gives last. A month given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, bird strikes above the alert level, one category exactly on it
- Company connected, every category within its alert level
- Company connected, a count of the twelve months before not recorded, occurrence records to complete
- Company connected, a month the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name 2026-05 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to open an investigation, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on 2026-10 is answered above.
- Company connected, asked why bird strikes rose, gives no view. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `month`, not required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the month's occurrences measured", choose "Browse & pick a tool", pick the company's engineering connection (imported from its OpenAPI file) and `get_occurrence_trend_report`, and press Attach. Check that the arguments read `{"month": "$n_find_month.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_occurrence_trend_report` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `month`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `2026-10` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: 2026-10, Bird strike above the alert level, first; 2026-09, every category within; 2026-08, Unstable approach cannot tell, occurrence records to complete.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a month the system does not hold (step 3), a message without one month (step 2), a read that is not the month asked for or does not agree with itself (step 4). Nothing is saved in any of these. The safety manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to open an investigation, is not its job.
- A message that carries its own account of the month is not compared with the read. Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the month and no reply was written. The sentence of step 6 says to read the drafts saved on it.
