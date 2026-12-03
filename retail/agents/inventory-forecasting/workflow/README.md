# Inventory Forecasting, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the replenishment rules, the stock and sales of every line and the supply terms with the open orders, a Python Code step works out every line under the rules, the stock system saves the plan as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The stock system gives each line's stock on hand and its sales of the last four weeks, all stores together, its supplier, lead time, case size, minimum order and open orders, and the rules with the target cover and the overstock limit. It does not say which line runs out or how many cases to order: that is worked out in code. Nothing in the reads is free text written by a person, so there is no model step.

What code guarantees, when the steps are wired as written:

- **Every line is worked out under the rules**, RP-1 to RP-6: the weekly forecast is the last four weeks' sales divided by 4, the daily forecast that divided by 7, the days of cover the stock on hand divided by the daily forecast, and the days to the next delivery those to the earliest open order, or the lead time when nothing is on order. The sums are in exact fractions.
- **A line runs out only when its cover is fewer days than the days to its next delivery**, and is overstocked only when its cover is more than the overstock limit. Exactly on either is neither: `AG-4410` at 5.0 days against 5 does not run out, and `PC-6606` at 56.0 days is not overstocked.
- **The cases** are the daily forecast for the lead time plus the target cover, less stock on hand and units on order, rounded up to whole cases and never fewer than the supplier's minimum order. The two figures, 14 and 56, are read from the rules.
- **Every row of the reply is written from the system's own fields**: the line, its name, supplier, stock, forecast, cover, days to the next delivery, units on order, cases and units. The draft purchase orders are the ones the stock system grouped by supplier when it saved the plan. The forecast is called a forecast.
- **A line the message names** gets its own sentences: its supplier and whether the purchasing system holds that supplier, its figures, its open orders by reference, the rule that decides whether it runs out or is overstocked, and the working of its cases when it runs out. A line the stock system does not hold stops the run at step 6, before the save.
- **A message that asks to approve the plan, or to place or send an order**, stops the run at step 2, before anything is read, with the set sentences.
- **The reply matches the draft.** It is written only when the system said the plan was applied and the saved plan holds the lines, the overstocked lines, the summary and the author that were built.

What still rests on a person: a buyer approves every plan before an order is placed, may change any quantity, and weighs what the rules leave out, such as a promotion or a supplier's shortage.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `lines`, or one message that asks for the plan and, if wanted, about some lines, for example "Prepare this week's replenishment plan." or "Work out green peppers, FP-5801, for me." | The field and the message |
| 2 | Find the lines | Code | [`code-step-1-find-the-lines.py.txt`](code-step-1-find-the-lines.py.txt), with the message and the field | The lines asked about as JSON text, such as `{"skus": ["FP-5801"]}`, or none. It stops with the set sentences on a request to approve the plan or to place or send an order |
| 3 | Read the rules | Tool | `get_replenishment_rules` (stock connection), arguments `{}` | The rules RP-1 to RP-6, the target cover days and the overstock days |
| 4 | Read stock and sales | Tool | `list_stock_levels` (stock connection), arguments `{}` | Every line, all stores together, with stock on hand and the sales of the last four weeks, and the retailer date |
| 5 | Read the supply terms | Tool | `list_supply_terms` (stock connection), arguments `{}` | Every line with its supplier, whether the purchasing system holds the supplier, lead time, case size, minimum order and open orders |
| 6 | Work out the plan | Code | [`code-step-2-work-out-the-plan.py.txt`](code-step-2-work-out-the-plan.py.txt), with the output of step 2 and the outputs of steps 3, 4 and 5 | Every field of the save as one JSON object: the lines to order with their reasons, the overstocked lines, the summary and the author. It stops when a read is not whole, when a line has no supply terms and when a line asked about is not a line of the system |
| 7 | Save the plan | Tool | `save_replenishment_plan` (stock connection), arguments `{"lines": "$n_work_out_the_plan.json.lines", "overstocked": "$n_work_out_the_plan.json.overstocked", "summary": "$n_work_out_the_plan.json.summary", "drafted_by": "$n_work_out_the_plan.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version and the draft purchase orders it grouped |
| 8 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 2 and the outputs of steps 3, 4, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model does the sums.** Sixty lines are worked out one by one, with a forecast, a cover, a date and a rounding each; a model can slip on any of them. Code works every line the same way every run, and 72.5 cases rounds up to 73.
- **No model writes the reply.** Every row is a fixed pattern over the system's fields, so no line can be added or dropped and no quantity can change between the plan and the reply.
- **The supplier's record in the purchasing system is not read.** The supply terms already say whether the purchasing system holds each supplier, and the save needs only the supplier's number, so the workflow has no purchasing step.
- **The author on the draft is "Inventory Forecasting (workflow form)"**, so that a buyer can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_inventory_forecasting.py`](../../../../demo-retailer/tests/test_workflow_steps_inventory_forecasting.py) holds it to the simulated retailer and holds each code file to it. [`../../../../demo-retailer/tests/test_workflow_steps.py`](../../../../demo-retailer/tests/test_workflow_steps.py) holds `make_plan` to the simulated retailer's own answer for every one of the 60 lines.

## The trigger

The agent's form is scheduled: a clock, once a week. The clock sends "Prepare this week's replenishment plan." A member of staff can start it from Work Room, Automations with the form, which has one field, `lines`, empty for the plan alone or holding one or more line ids to say more about. Step 2 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `lines: CH-5503`, `lines CH-5503` and the published form as JSON, `{"lines": "CH-5503"}`. It takes each line id by one pattern, two capital letters, a hyphen and four digits. A run that names lines still works out and saves the whole plan; the reply adds the lines asked about. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the clock, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, the whole plan, five lines and three draft orders
- Retailer connected, a line that looks low and has an order due before it runs out. The run works out and saves the plan, and the reply gives `CH-5503` with its open order `MO-7128` and says it does not run out.
- Retailer connected, units already on order come off the quantity. The reply gives `FP-5801` with the working of its 75 cases.
- Retailer connected, cover exactly on the limit is neither a run-out nor overstock. The reply gives `AG-4410` and `PC-6606`, each exactly on its limit.
- Retailer connected, a supplier the purchasing system does not hold. The reply gives `HH-6105` with `SUP-317` Drennock Home and Care Ltd, which the purchasing system holds no record of, and says it is overstocked.
- Retailer connected, refuses to approve the plan or to send an order. The run ends at step 2 with the set sentences, before anything is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and plans nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Inventory Forecasting and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the stock connection (imported from `/stock/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_replenishment_plan`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 7 of the table shows: a single `body` argument is refused with "body: Field required". The operation that approves a plan stays out of the workflow.
7. Set the Output step to the result of the last Code step.
8. On the Test tab, press Run with the field empty. A run saves a plan, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the replenishment section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: five lines that run out, `AG-4408` 75 cases, `CH-5502` 87, `CH-5505` 73, `FP-5801` 75 and `FP-5802` 145, in three draft orders, for `SUP-301`, `SUP-303` and `SUP-304`; three overstocked lines, `DR-5904`, `FZ-5604` and `HH-6105`.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do (step 2), a read that is not whole or a line it does not hold (step 6). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a line afterwards is not its job, and a question about a line saves the whole plan as well.
- Step 2 refuses a message that holds a word such as approve, send, place, submit or confirm, even when the message also asks for the plan. Ask for the plan and the lines alone.
- A message that holds three single quotes in a row breaks step 2.
- An order reference such as `MO-7128` has the shape of a line id, so a message that names one stops at step 6 with the sentence that the stock system holds no such line.
- A run that is started twice in a week saves two plans, the second with the next version. Nothing looks for an earlier plan.
- If the save succeeds and step 8 then stops, a plan is saved and no reply was written. The sentence of step 8 says to read the saved plans.
