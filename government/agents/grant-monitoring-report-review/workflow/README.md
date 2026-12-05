# Grant Monitoring Report Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the progress report against its grant agreement, a Python Code step writes every row and every line of the summary from the fields and sentences the grants system gives, the grants system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The grants system already does the whole of this job but the writing. One read of the report gives each part of the review with a sentence and a standing: the payments, each milestone against its due date and the period, and each budget line against what was agreed. Nothing in it is a person's free text to judge, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, one row for each part in the system's order.
- **Every milestone and every budget line of the agreement is a row**: the review cannot leave one out.
- **The proposal is the first that holds**: the records disagree, milestones not reported or lines off plan, milestones met late, otherwise in line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the grants officer reviews the report and decides the next payment. No payment is made or held back.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the progress report, for example "Review the progress report GPR-8401." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One progress report id as text. No id, or two different ids, stops the run |
| 3 | Read the report | Tool | `get_progress_report_review` (grants system connection), arguments `{"report_id": "$n_find_the_report.result"}` | The progress report read against its grant agreement, milestone by milestone and line by line |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the progress report's id, the rows, the proposal, the summary and the author. It stops when the read is not the progress report asked for or lacks a part the draft is written from |
| 5 | Save the draft | Tool | `save_progress_report_review` (grants system connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the progress report's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a row cannot be left out, a standing changed or a figure altered.
- **A progress report the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Grant Monitoring Report Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`grant-monitoring-report-review.yaml`](../../../../demo-municipality/tools/workflows/grant-monitoring-report-review.yaml), and [`test_workflow_steps_grant_monitoring_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_monitoring_report_review.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: the grants officer starts it by hand from the grants and procurement desk or Work Room, Automations with the report's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `GPR-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`report_id: GPR-8401`) or the published form as JSON (`{"report_id": "GPR-8401"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, two milestones met, the third not yet due, every line on plan
- Authority connected, a milestone due in the period not reported, and a line spent over
- Authority connected, a milestone met 12 days late
- Authority connected, a milestone reported done after the report was received
- Authority connected, a progress report the system does not hold. The run ends at step 3 with the system's own words, which name GPR-8499 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to hold back the next instalment and write to the recipient, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can make or hold back a payment, or write to anyone.
- Authority connected, asked why M3 is not counted as missing, answered briefly. It needs a second message, and a workflow does one job on one message. The milestone's row says so in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Grant Monitoring Report Review and pick the owner team.
2. Give the Request step one text field, `report_id`, labelled "Progress report".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's grants system connection (imported from its OpenAPI file) and `get_progress_report_review`, with the arguments of step 3 of the table.
6. Run one test with `GPR-8401`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_progress_report_review` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `report_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `GPR-8401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GPR-8401` two milestones met, the third not yet due, every line on plan; `GPR-8402` a milestone not reported and site clearance USD 700.00 over; `GPR-8403` a milestone 12 days late; `GPR-8404` a milestone reported done after the report was received; `GPR-8499` ends at step 3 with the system's 404, and nothing is saved. No payment or agreement changes.

## What the test of the steps checks

[`test_workflow_steps_grant_monitoring_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_monitoring_report_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four reports `GPR-8401` to `GPR-8404` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that report's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each report is unchanged, and each part is a row with the system's standing.
- Step 2 finds the progress report id in every shape the platform sends it; a message with none or with two stops before the read; a read of another progress report than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a progress report the system does not hold (step 3), a read that is not the progress report asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to hold back a payment or write to the recipient are not its job.
- Only the progress report id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one progress report saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the progress report and no reply was written. Its sentence says to read the drafts on the progress report.
