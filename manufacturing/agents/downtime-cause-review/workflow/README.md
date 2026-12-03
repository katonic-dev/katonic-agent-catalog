# Downtime Cause Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the week, a Tool step reads it whole with its check worked out, a Python Code step checks the read and writes every row of the check and every line of its Summary from the fields and sentences the MES gives, the MES saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The MES already does the whole of this job but the writing. One read of a week's downtime review gives the week as held and what the system worked out: a row for each reason code on each line with its minutes added up, and a row for each stoppage without a reason code, each with the rule, a standing in the words of the marks, a sentence, a source and its facts; the headline; who decides; and the proposal the rules give. The operator's words are quoted and no standing turns on them, so nothing must be judged and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. The Point, the Rule and the Source are the system's, and the mark is the system's standing, word for word. Code works out no figure, date or count.
- **Every row is held to the rules and to its own facts.** A row whose standing is not one of the marks, whose rule is not one of DT-1 to DT-4, or whose point appears twice stops the run, and so does a standing that does not agree with the standing the read gives by row. Each standing is held to its facts: a cause is above the limit only when its minutes are at least the limit, and a stoppage without a reason code is always cannot tell. The causes come before the stoppages without a reason code.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks, and it must be the proposal the rules give in the read, or the run stops.
- **No row and no line changes a stoppage or gives one a reason code.** Nothing in a run changes the record.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the check leads to. The production manager decides which causes to act on and who acts; a stoppage's reason code is set by the operator and the shift supervisor. The agent decides nothing and changes nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `week`, or one message that names the week, for example "Review the downtime causes of week 2026-W48." | The message, with the form's field after it |
| 2 | Find the week | Code | [`code-step-1-find-the-week.py.txt`](code-step-1-find-the-week.py.txt), with the message | The week as text, such as 2026-W48. None, or two different ones, stop the run |
| 3 | Read the week | Tool | `get_downtime_review` (mes connection), arguments `{"week": "$n_find_the_week.result"}` | The week whole: the record as held and what the system worked out, with a row for each point |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the value of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the one asked for, lacks a part the check is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_downtime_review` (mes connection), arguments `{"week": "$n_build_the_check.json.week", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the production manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a figure worked out again or a standing judged anew.
- **A week the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Downtime Cause Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- Code writes no date of its own: every date in the reply is in a sentence the system wrote out.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-manufacturer/tools/make_workflow_files.py`](../../../../demo-manufacturer/tools/make_workflow_files.py) writes each code file from it and from [`downtime-cause-review.yaml`](../../../../demo-manufacturer/tools/workflows/downtime-cause-review.yaml), and [`test_workflow_steps_downtime_cause_review.py`](../../../../demo-manufacturer/tests/test_workflow_steps_downtime_cause_review.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is scheduled: each Monday at 06:00 the clock starts one run for the week that ended the day before, with the week as the value of the form's field. The production manager can start it from Work Room, Automations, for any week the MES holds. The form has one field, week, which is required. A run checks one week.

Step 2 takes the week by one pattern (four digits for the year, an optional dash, `W` in any case and the week's number) from anywhere in what the run sends: the week alone, a sentence such as "Review the downtime causes of week 2026-W48.", the form's field after its id (`week: 2026-W48` or `week 2026-W48`), the form as JSON text (`{"week": "2026-W48"}`), and the form with the field again after it. `2026W48` and `2026-w48` are read as `2026-W48`. A week given twice counts once; a week number above 53 stops the run. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a cause above the limit, and a stoppage late on the last day that counts in the week
- Company connected, exactly 120 minutes, which is above the limit
- Company connected, every cause within the limit, one at 119 minutes
- Company connected, a stoppage closed without a reason code
- Company connected, a week the system does not hold. The run ends at step 3 with the system's own words, which name 2026-W30 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to give the stoppage a reason code, refuses. It needs a second message, and a workflow does one job on one message. No step changes a stoppage.
- Company connected, asked why the week cannot be told, answers from what was read. It needs a second message. The rows of the check give the answer in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open the YAML editor and paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml).
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `week`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the week", choose "Browse & pick a tool", pick the company's mes connection (imported from its OpenAPI file) and `get_downtime_review`, and press Attach. Check that the arguments read `{"week": "$n_find_the_week.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_downtime_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `week`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `2026-W48` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-manufacturer/SCENARIOS.md`](../../../../demo-manufacturer/SCENARIOS.md) with the company started at `PLANT_TODAY=2026-11-30`: 2026-W48, 3 rows, "Proposal: for the production manager, causes above the limit to look at"; 2026-W47, 2 rows, "Proposal: for the production manager, causes above the limit to look at"; 2026-W46, 2 rows, "Proposal: for the production manager, no cause above the limit"; 2026-W45, 2 rows, "Proposal: for the production manager, cannot tell: stoppages without a reason code".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a week the system does not hold (step 3), a message without one week (step 2), a read that is not the one asked for, holds no row, or does not agree with itself (step 4). Nothing is saved in any of these. The production manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to give the stoppage a reason code, are not its job.
- Only the week is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one week saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the checks saved on it.
