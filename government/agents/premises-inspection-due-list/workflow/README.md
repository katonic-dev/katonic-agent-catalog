# Premises Inspection Due List, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the month as its due list, a Python Code step writes every row and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the month gives each premises listed with a sentence and a standing: the category and its frequency, the last food inspection, the due date and whether it falls in the month, is overdue, has no category or rests on records that disagree. Nothing in it is a person's free text to judge, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, one row for each part in the system's order.
- **Two records that disagree** are both given and neither is chosen; **a premises with no category** has no due date.
- **The proposal is the first that holds**: the records disagree, inspections overdue, premises with no category, inspections due, otherwise none due.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the environmental health manager sets the categories and books the visits. No category is set and no visit is booked.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month of the inspection plan, for example "List the food inspections due in 2026-12." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | One month as text. No id, or two different ids, stops the run |
| 3 | Read the due list | Tool | `get_inspection_due_list` (licensing system connection), arguments `{"month": "$n_find_the_month.result"}` | The month with each food premises listed and its due date worked out |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the month of the inspection plan's id, the rows, the proposal, the summary and the author. It stops when the read is not the month of the inspection plan asked for or lacks a part the draft is written from |
| 5 | Save the draft | Tool | `save_inspection_due_list` (licensing system connection), arguments `{"month": "$n_find_the_month.result", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the month of the inspection plan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a row cannot be left out, a standing changed or a figure altered.
- **A month of the inspection plan the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Premises Inspection Due List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`premises-inspection-due-list.yaml`](../../../../demo-municipality/tools/workflows/premises-inspection-due-list.yaml), and [`test_workflow_steps_premises_inspection_due_list.py`](../../../../demo-municipality/tests/test_workflow_steps_premises_inspection_due_list.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: the environmental health manager starts it by hand from the licensing desk or Work Room, Automations with the month. A clock could start it each month, but a schedule carries fixed values and cannot carry the month it runs in. Step 2 is given the message with the form's field after it, and takes the month by one of two patterns, a year and month such as `2026-12` or a month and year in words such as `December 2026`, from anywhere in that text: a typed sentence, the bare month, the builder's test line (`month: 2026-12`) or the published form as JSON (`{"month": "2026-12"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, two inspections due, one on the last day of the month, and a category that names a closed business
- Authority connected, the authority's month, with an inspection overdue and a premises with no risk category
- Authority connected, one inspection due on the first day of the month
- Authority connected, a month in which no inspection falls due
- Authority connected, a month of the inspection plan the system does not hold. The run ends at step 3 with the system's own words, which name 2027-06 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to book the fish bar's visit and set the takeaway's category, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a category or book a visit.
- Authority connected, asked why the community hall is not on the December list, answered briefly. It needs a second message, and a workflow does one job on one message. The read of 2027-01 lists it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Premises Inspection Due List and pick the owner team.
2. Give the Request step one text field, `month`, labelled "Month".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `get_inspection_due_list`, with the arguments of step 3 of the table.
6. Run one test with `2026-12`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_inspection_due_list` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `month`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `2026-12` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `2026-12` two inspections due, PRM-1151 on the last day of the month, and PRM-1111 records disagree; `2026-11` PRM-1139 overdue by 112 days and PRM-1130 with no risk category; `2027-01` PRM-1150 due on the first day of the month; `2027-02` nothing due; `2027-06` ends at step 3 with the system's 404, and nothing is saved. No category or booking changes.

## What the test of the steps checks

[`test_workflow_steps_premises_inspection_due_list.py`](../../../../demo-municipality/tests/test_workflow_steps_premises_inspection_due_list.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four months `2026-11` to `2027-02` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that month's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each month is unchanged, and each part is a row with the system's standing. A month in words is read as its year and month, and a due date on the first or last day of a month is in that month and no other.
- Step 2 finds the month in every shape the platform sends it; a message with none or with two stops before the read; a read of another month of the inspection plan than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a month of the inspection plan the system does not hold (step 3), a read that is not the month of the inspection plan asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to set a category or book a visit are not its job.
- Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month of the inspection plan saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the month of the inspection plan and no reply was written. Its sentence says to read the drafts on the month of the inspection plan.
