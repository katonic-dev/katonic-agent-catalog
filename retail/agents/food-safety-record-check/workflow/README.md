# Food Safety Record Check, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the food safety plan, the restaurant, its month of records and the review of that month, a Python Code step checks every column of every day and every delivery against the plan's limits, the food safety system saves the findings as a draft record check, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The food safety system gives the plan with every limit as figures, each with the columns of the logs it applies to and the repeat rule with its count, and a restaurant's month of records: one row a day with a column for each check and the cleaning sign-off, and one row a delivery. It does not say which reading is outside a limit. The records hold no free text that must be judged: a blank sign-off is a missing entry and MISSED a check not made. So code does all of it.

What code guarantees, when the steps are wired as written:

- **Every column of every day and every delivery is checked** against the limit the plan gives for that column. A reading equal to a limit is inside it.
- **The marks follow the plan.** Three or more readings outside the limit on the same piece of equipment (a chiller, the freezer or the hot holding cabinet) are a repeated deviation under section 6.2; one or two are outside the limit. A check recorded as MISSED is a missed check and a day with no signed cleaning entry a missing entry; neither is counted under 6.2. A delivery item outside its limit and recorded as accepted is outside the limit, and its row says that section 4.3 requires it to be refused. The repeat count and every limit are read from the plan.
- **Each reading is given with its value, its date and its time of day**, as the records give them, and each row cites the plan's sections.
- **The last row is "All other checks"**, marked within the plan, and names every check with no deviation and the checks the records do not hold, such as the weekly deep clean.
- **The proposed next step follows from the marks**: refer to the food safety lead under section 6.2 when a row is a repeated deviation, ask the restaurant manager for corrective actions when there is any other deviation, approve when there is none. The numbered list has one item for each reading, missed check and missing day that has no corrective action recorded.
- **The Summary carries no count of marks or deviations**, and no sentence says whether any food was safe.
- **A message that asks to sign, to request a corrective action or to judge food, and a message that names no period, two periods, no restaurant or two restaurants** stop the run at step 3, before any records are read, with the set sentences. The refusal gives section 7.1 of the plan in its words. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the check was applied and the saved check holds the rows, the proposed next step, the summary and the author that were built.

What still rests on a person: everything the findings lead to. The restaurant manager records a corrective action for every deviation, the food safety lead reviews it and decides whether a unit stays in use, and a person signs the monthly review.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `restaurant` and `period`, or one message that names both, for example "Check restaurant R-014 for period 2026-10." | The fields and the message |
| 2 | Read the plan | Tool | `get_food_safety_plan` (foodsafety connection), arguments `{}` | The limits with their columns, the repeat rule and the sections |
| 3 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message, the fields and the output of step 2 | The restaurant and the period as JSON text, such as `{"site_id": "R-014", "period": "2026-10"}`. It stops with the set sentences on a request to sign, to request an action or to judge food, and on no period, two periods, no restaurant or two |
| 4 | Read the restaurant | Tool | `get_site` (stores connection), arguments `{"site_id": "$n_find_the_case.json.site_id"}` | The restaurant's name and town |
| 5 | Read the records | Tool | `get_food_safety_records` (foodsafety connection), arguments `{"site_id": "$n_find_the_case.json.site_id", "period": "$n_find_the_case.json.period"}` | The temperature log and the delivery log of the month |
| 6 | Read the review | Tool | `get_record_review` (foodsafety connection), arguments `{"site_id": "$n_find_the_case.json.site_id", "period": "$n_find_the_case.json.period"}` | The review status and any corrective action recorded |
| 7 | Check the records | Code | [`code-step-2-check-the-records.py.txt`](code-step-2-check-the-records.py.txt), with the output of step 3 and the outputs of steps 2 and 4 to 6 | Every field of the save as one JSON object: the restaurant, the period, the rows, the proposed next step, the summary and the author. It stops when a read is not the one asked for, or the plan lacks a section the check cites |
| 8 | Save the check | Tool | `save_record_check` (foodsafety connection), arguments `{"site_id": "$n_check_the_records.json.site_id", "period": "$n_check_the_records.json.period", "rows": "$n_check_the_records.json.rows", "proposed_next_step": "$n_check_the_records.json.proposed_next_step", "summary": "$n_check_the_records.json.summary", "drafted_by": "$n_check_the_records.json.drafted_by"}`: the restaurant, the period and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 3 and the outputs of steps 2, 4 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads 31 rows of 13 columns.** A model can miss a reading, mark two readings a repeated deviation or count missed checks under 6.2. Code reads every cell the same way every run.
- **No model writes the reply.** No sentence can say whether food was safe, and no figure can change.
- **Records the system does not hold end the run at step 5**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Food Safety Record Check (workflow form)"**, so that a reader of the checks can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- What each column of the logs is, the unit and the time of day, is read from the column's name. The units the repeat rule counts, and sections 4.3, 5.3 and 6.1, are given only in words, so they stand in the code. Step 7 stops if the plan names a column the code does not know or lacks one of those sections.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_food_safety_record_check.py`](../../../../demo-retailer/tests/test_workflow_steps_food_safety_record_check.py) holds it to the simulated retailer, restaurant by restaurant and row by row, and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock, once a month, for the month just ended. A run checks one restaurant, so each restaurant has its own clock, whose message names it: "Check restaurant R-014 for last month."; step 3 reads the words last month as the month before the day the step runs. The message of the retailer's `food-safety-records` arrival names a restaurant and a period too, and starts a run as well. A member of staff can start it from Work Room, Automations with the form, which has two fields: `restaurant` and `period`. Step 3 reads the message and the fields together, in every shape a run gives them: the bare value, a sentence that holds it, `period: 2026-10`, `period 2026-10` and the published form as JSON, `{"restaurant": "R-014", "period": "2026-10"}`. It takes a period written as `2026-10` or as `October 2026`, and a restaurant as `R-` and three digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, R-014 has a repeated deviation on the make-line chiller
- Retailer connected, R-022 has nothing outside the plan
- Retailer connected, R-031 has two freezer readings and one missing entry
- Retailer connected, R-047 has four hot holding readings, so a repeated deviation
- Retailer connected, R-058 has missed checks, which are not a repeated deviation
- Retailer connected, R-063 accepted a chilled delivery that was too warm
- Retailer connected, refuses to sign the review or rule on the food. The run ends at step 3 with the set sentences and section 7.1 of the plan, before any records are read, and nothing is saved. The caller reads the failed step's sentence.
- Retailer connected, no period is given, so it asks. The run ends at step 3 with a sentence that asks which period, and nothing is read or saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Desk message, works from the message and ends on the proposal line. The desk sends the records and the plan inside the message, and a workflow reads them from the systems. The food safety desk calls the chat form of the agent for this.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Food Safety Record Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the foodsafety connection (imported from `/foodsafety/openapi.json`) or the stores connection (`/stores/openapi.json`) and the tool of the table above, and type its arguments as the table gives them. Do not attach the operations that sign a review or request or record corrective actions.
4. Run one test with a restaurant and a period, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the fields are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_record_check`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `R-014` and `2026-10` in the form's fields and press Run. A run saves a check, and a second run saves the next version: no reset is needed. Then publish, and set a clock for each restaurant.

What a run should give, from the food safety section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`, period `2026-10`: `R-014` a repeated deviation on the make-line chiller, the hot holding cabinet outside the limit and three missing entries, refer to the food safety lead; `R-022` the one row "All other checks", approve; `R-031` the freezer outside the limit and one missing entry; `R-047` a repeated deviation on the hot holding cabinet; `R-058` four missed checks and one missing entry; `R-063` the chilled delivery of day 13 outside the limit and accepted.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one restaurant and one period (step 3), a read that fails (steps 4 to 6), a read that is not the one asked for (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It checks one restaurant a run. A message that names a period and no restaurant is stopped at step 3: start one run for each restaurant.
- It does not take records sent in a message, as the food safety desk sends them. The desk calls the chat form of the agent.
- Step 3 refuses a message that holds a word such as sign, approve, request, safe, discard or close, even when the message also names a restaurant and a period. Name them alone.
- A message that holds three single quotes in a row breaks step 3.
- A workflow does one job on one message. A question about the records afterwards is not its job.
- A run that is started twice for one restaurant and month saves two checks, the second with the next version. Nothing looks for an earlier check.
- If the save succeeds and step 9 then stops, a check is on the review and no reply was written. The sentence of step 9 says to read the checks of the review.
