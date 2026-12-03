# Free Zone Stock Reconciliation, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the month's id from the message, a Tool step reads the month of the free zone stock from the operator's customs system, a Code step checks that read and writes every row of the reconciliation and every line of the summary from the system's fields and sentences, the customs system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The customs system already does the whole of this job but the writing. One read of a month of the free zone stock gives the month as the count calendar holds it (the day it starts, its count date and the counted balance of each line) and what the system worked out: whether the count is taken, where the opening balances come from, and for each stock line its depositor, goods and unit, the opening balance, each movement with its declaration, proof of export or loss approval, the expected closing balance, the counted balance and the difference, with one measure for each line: its rule, a standing in the words of the marks, a sentence and the difference written out. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one stock line of the system, in the system's order**, a line with no movement included: the Stock line cell is the system's item, Movements and balances its sentence in full with its rule in brackets, the Difference cell the difference as the system writes it out, and the mark its standing.
- **An unapproved loss, a re-export with no proof of export and a home use exit with no declaration** are named in the system's sentence, and the summary names each line to settle first. Whether duty is due is left to the officer, in the system's words.
- **A movement the rules do not list is rules silent**, with the difference cannot be told, and no balance is worked out for it.
- **A month whose count is not taken stops before the save**, with the system's sentence on when the count is due and "Nothing was reconciled or saved."
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the reconciliation leads to. The free zone compliance officer explains or reports each difference, approves a recorded loss, adjusts the stock and decides whether duty is due. Code cannot see a fault of the system itself: a balance the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month`, or one message that names the month, for example "Reconcile free zone stock for November 2026." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the field | The month as 2026-11. No month, two different months, or a message that names a movement and no month, stops the run |
| 3 | Read the month | Tool | `get_stock_reconciliation` (customs connection), arguments `{"month": "$n_find_the_month.result"}` | The whole month with every line worked out. For a month whose count is not taken, the system's sentence on when it is due; for a month the count calendar does not hold, the system's 404 sentence |
| 4 | Build the reconciliation | Code | [`code-step-2-build-the-reconciliation.py.txt`](code-step-2-build-the-reconciliation.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the month, the rows, the proposal, the summary and the author. It stops with the system's sentence and "Nothing was reconciled or saved." when the month's count is not taken, and stops when the read is not the month asked for, lacks a part the reconciliation is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_stock_reconciliation` (customs connection), arguments `{"month": "$n_find_the_month.result", "rows": "$n_build_the_reconciliation.json.rows", "proposal": "$n_build_the_reconciliation.json.proposal", "summary": "$n_build_the_reconciliation.json.summary", "drafted_by": "$n_build_the_reconciliation.json.drafted_by"}`: the month's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A month the count calendar does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Free Zone Stock Reconciliation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`free-zone-stock-reconciliation.yaml`](../../../../demo-port/tools/workflows/free-zone-stock-reconciliation.yaml), and [`test_workflow_steps_free_zone_stock_reconciliation.py`](../../../../demo-port/tests/test_workflow_steps_free_zone_stock_reconciliation.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it on the first day of each month for the month before, and staff can start it by hand for a month. The form has one field, the month, which is required. Step 2 reads a month from anywhere in the message and the field, written as `November 2026`, `Nov 2026` or `2026-11`, so a bare month, a sentence, `month: November 2026`, `month November 2026` and the form as JSON (`{"month": "November 2026"}`) all give it, and the same month given twice is one. No month, two different months, a month that is not one of the twelve, and a message that names a stock movement and no month stop the run before any read. [`../workflow.yaml`](../workflow.yaml) gives the clock, the form and what to check once it is built.

## The model's prompt

There is none. Every stock line, balance, difference, standing and sentence is the customs system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, November, a re-export not proved, a difference on the limit, an unapproved loss
- Operator connected, October, every line reconciles
- Operator connected, September, a repack the rules do not list
- Operator connected, December, the count is not yet taken. The run stops at step 4 with the system's sentence and "Nothing was reconciled or saved.", and saves nothing.
- Operator connected, August, a month before the stock records start. The run ends at step 3 with the system's own words and saves nothing. Where a builder hands the 404 on, step 4 gives those words and "Nothing was reconciled or saved."; on a failed step the caller reads the system's sentence alone.
- Operator connected, a movement the system does not hold
- Operator connected, a question on one movement, answered briefly

Left out, and why:

- Nothing connected, says so and reconciles nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to write off an unapproved loss, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, asked whether duty is due on a re-export not proved, decides nothing. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Free Zone Stock Reconciliation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `month`.
3. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's customs connection (imported from its OpenAPI file) and `get_stock_reconciliation`, and check that its arguments read `{"month": "$n_find_the_month.result"}`, with your own step id.
5. Run one test with a month id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-reconciliation.py.txt`](code-step-2-build-the-reconciliation.py.txt), with your own ids in place of `{{n_get_stock_reconciliation}}` and `$n_find_the_month`.
7. Click the second Tool step, pick `save_stock_reconciliation` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `month`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `November 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `November 2026` L03 not proved, L04 within tolerance on the limit, L05 a difference with the unapproved loss FZM-6309, and "Proposal: for the free zone compliance officer, differences to explain"; `October 2026` every line reconciles and "Proposal: for the free zone compliance officer, the stock reconciles"; `September 2026` L02 rules silent and "Proposal: for the free zone compliance officer, the rules do not cover a movement"; `December 2026` stops before the save, its count not taken. `August 2026` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_free_zone_stock_reconciliation.py`](../../../../demo-port/tests/test_workflow_steps_free_zone_stock_reconciliation.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The months `November 2026`, `October 2026` and `September 2026` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that month's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the month's lines are unchanged.
- Every row is the system's stock line with its rule and difference, and the lines to settle are named; a clean month says every line reconciles; a movement the rules do not list is rules silent.
- `December 2026` stops before the save with the system's sentence and "Nothing was reconciled or saved.", and saves nothing.
- `August 2026` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with those words and that nothing was reconciled or saved.
- The first Code step reads the month from a bare month, a sentence, `month: September 2026`, `month September 2026`, the form as JSON, the form as JSON with the field after it, a short name, an ISO month, in lower case and given two ways. No month, an empty form, two months, a thirteenth month and a message that names a movement stop before any read.
- A read of another month than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a month the count calendar does not hold (step 3), a month that cannot be read or a question on one movement (step 2), a month whose count is not taken or a read that is not the month asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards or on one movement, a request to write off or approve a loss or to adjust the stock, and a question on whether duty is due are not its job.
- A message from the desk that carries its own account of the stock is not compared with the read. Only the month is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the month and no reply was written. The sentence of step 6 says to read the reconciliations saved for the month.
- The clock's schedule carries fixed values: whether the platform can put the month before, by name and year, in the form's field is one of the checks in [`../workflow.yaml`](../workflow.yaml).
