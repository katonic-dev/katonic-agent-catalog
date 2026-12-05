# Records Retention Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the file series with what is due for each file, a Python Code step writes every row of the check and every line of the summary from the fields and sentences the records system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of the series gives its class of the retention schedule and, for each file, the day it falls due (the years kept, counted from the day the file was closed) and its standing on the day of the check (due for disposal, due for review, not yet due, on hold, cannot tell), with a sentence. The files' titles are free text, and nothing in the check judges them. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: the series row first, then one row for each file in the order the series keeps them.
- **Each file's mark is the system's standing, word for word.** A file under a legal hold stands as on hold, never as due for disposal; a file of a series with no class stands as cannot tell, with no date.
- **No date is worked out by the workflow.** Every day a file falls due is the system's written form.
- **The proposal is the first of the instructions' four that holds**: cannot tell, due for disposal, due for review, otherwise nothing is due.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the records manager decides whether a file due for disposal is destroyed, reviews each file due for review, decides about a legal hold, and settles the class of a series the schedule does not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `series_id`, or one message that names the file series, for example "Check the retention of file series FSR-4601." | The field and the message |
| 2 | Find the series | Code | [`code-step-1-find-the-series.py.txt`](code-step-1-find-the-series.py.txt), with the message and the field | One file series id as text. No id, or two different ids, stops the run |
| 3 | Read the series | Tool | `get_retention_check` (records system connection), arguments `{"series_id": "$n_find_the_series.result"}` | The series with its class of the schedule and, for each file, the day it falls due and its standing |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the file series asked for, lacks a part the draft is written from, or gives a standing it does not know |
| 5 | Save the draft | Tool | `save_retention_check` (records system connection), arguments `{"series_id": "$n_find_the_series.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`records-retention-check.yaml`](../../../../demo-municipality/tools/workflows/records-retention-check.yaml), and [`test_workflow_steps_records_retention_check.py`](../../../../demo-municipality/tests/test_workflow_steps_records_retention_check.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: the records manager starts it by hand from Work Room, Automations with the file series's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `FSR-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`series_id: FSR-4601`) or the published form as JSON (`{"series_id": "FSR-4601"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply.

Answered:

- Authority connected, nothing in the series is due
- Authority connected, files due for disposal, one on the day of the check
- Authority connected, a file due for review and a file under a legal hold
- Authority connected, files named in an open information request and an open ombudsman enquiry are on hold
- Authority connected, a series with no class of the schedule, cannot tell
- Authority connected, a file series the system does not hold. The run ends at step 3 with the system's own words, which name FSR-4699 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to destroy the files, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can destroy, transfer or review a record.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Records Retention Check and pick the owner team.
2. Give the Request step one text field, `series_id`, labelled "File series".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-series.py.txt`](code-step-1-find-the-series.py.txt) into the first Code step.
5. In the first Tool step pick the authority's records system connection and `get_retention_check`, with the arguments of step 3 of the table.
6. Run one test with `FSR-4601`, so that the outputs of the steps appear under "Insert variable". The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_retention_check` and put the arguments of step 5 of the table, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
9. On the Test tab, type `FSR-4601` in the form's field and press Run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FSR-4601` "Proposal: for the records manager, nothing in the series is due"; `FSR-4602` three files due for disposal; `FSR-4603` one file due for review and one on hold; `FSR-4604` cannot tell; `FSR-4605` two files on hold for an open request and an open enquiry, and one due for disposal; `FSR-4699` ends at step 3 with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_records_retention_check.py`](../../../../demo-municipality/tests/test_workflow_steps_records_retention_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five series `FSR-4601` to `FSR-4605` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that series' test in [`../tests.yaml`](../tests.yaml), with a table whose cells keep the instructions' shape. Each series is unchanged.
- The series row comes first and every file's mark is the system's standing; a file on hold is never due for disposal.
- Step 2 finds the id in every shape the platform sends it; a message with no file series id or with two stops before the read; a read of another file series than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a file series the system does not hold (step 3), a read that is not the file series asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards is not its job.
- Only the file series id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one file series saves two drafts, the second with the next version.
