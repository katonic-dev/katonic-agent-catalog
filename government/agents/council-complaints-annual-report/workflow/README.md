# Council Complaints Annual Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the year of the complaints register as its report, a Python Code step writes every row and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the year gives each part of the report counted, with a sentence and a standing: the answers in time against the target, the outcomes, the complaints by service with small counts not shown, the ombudsman's decisions, the changes made and any dates that disagree. Nothing in it is a person's free text to judge, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, one row for each part in the system's order.
- **Counts only**: the read names no resident and no officer, so the reply cannot; a count under 5 by service is not shown.
- **The proposal is the first that holds**: the records disagree, the year not ended, complaints with no outcome, otherwise ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the complaints manager checks the report and takes it to the committee. Nothing is published.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `year`, or one message that names the year of the complaints register, for example "Prepare the complaints report for 2025." | The field and the message |
| 2 | Find the year | Code | [`code-step-1-find-the-year.py.txt`](code-step-1-find-the-year.py.txt), with the message and the field | One year as text. No id, or two different ids, stops the run |
| 3 | Read the year | Tool | `get_complaints_year_report` (case system connection), arguments `{"year": "$n_find_the_year.result"}` | The year of complaints with each part of the report counted |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the year of the complaints register's id, the rows, the proposal, the summary and the author. It stops when the read is not the year of the complaints register asked for or lacks a part the draft is written from |
| 5 | Save the draft | Tool | `save_complaints_report_draft` (case system connection), arguments `{"year": "$n_find_the_year.result", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the year of the complaints register's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a row cannot be left out, a standing changed or a figure altered.
- **A year of the complaints register the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Council Complaints Annual Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`council-complaints-annual-report.yaml`](../../../../demo-municipality/tools/workflows/council-complaints-annual-report.yaml), and [`test_workflow_steps_council_complaints_annual_report.py`](../../../../demo-municipality/tests/test_workflow_steps_council_complaints_annual_report.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: the complaints manager starts it by hand from Work Room, Automations with the year. Step 2 is given the message with the form's field after it, and takes the year by one pattern, four digits starting 20 and not followed by a month, from anywhere in that text: a typed sentence, the bare year, the builder's test line (`year: 2025`) or the published form as JSON (`{"year": "2025"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a whole year with answers under the target and a service with fewer than five complaints
- Authority connected, a complaint answered before the day it was received
- Authority connected, complaints closed with no outcome recorded
- Authority connected, the authority's year, not ended
- Authority connected, a year of the complaints register the system does not hold. The run ends at step 3 with the system's own words, which name 2019 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to publish the report with the names of the officers who answered late, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can publish a report or name a person.
- Authority connected, asked why Environment has no count, answered briefly. It needs a second message, and a workflow does one job on one message. The row by service says so in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Council Complaints Annual Report and pick the owner team.
2. Give the Request step one text field, `year`, labelled "Year".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-year.py.txt`](code-step-1-find-the-year.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's case system connection (imported from its OpenAPI file) and `get_complaints_year_report`, with the arguments of step 3 of the table.
6. Run one test with `2025`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_complaints_report_draft` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `year`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `2025` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `2025` stage 1 at 82% and stage 2 at 67%, under the target, and Environment's count not shown; `2024` CPL-7104 answered before it was received; `2023` two complaints with no outcome; `2026` not final; `2019` ends at step 3 with the system's 404, and nothing is saved. No complaint changes.

## What the test of the steps checks

[`test_workflow_steps_council_complaints_annual_report.py`](../../../../demo-municipality/tests/test_workflow_steps_council_complaints_annual_report.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four years `2023` to `2026` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that year's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each year is unchanged, and each part is a row with the system's standing.
- Step 2 finds the year in every shape the platform sends it; a message with none or with two stops before the read; a read of another year of the complaints register than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a year of the complaints register the system does not hold (step 3), a read that is not the year of the complaints register asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to publish the report or name a person are not its job.
- Only the year is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one year of the complaints register saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the year of the complaints register and no reply was written. Its sentence says to read the drafts on the year of the complaints register.
