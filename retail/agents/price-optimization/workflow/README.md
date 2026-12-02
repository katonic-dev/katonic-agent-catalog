# Price Optimization, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the pricing rules, the price file, the competitors' published prices and the stock of every line, a Python Code step works out each line under the method and the rules, the pricing system saves the recommendations as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The pricing system gives each line's price and cost, what each competitor publishes, and the rules with their limits: the band, the floor margin, the price endings, the maximum weekly move and the days of cover below which no price is reduced. The stock system gives each line's stock on hand and its sales of the last four weeks. Neither says which price should move or which rule forbids a move: that is worked out in code. Nothing in the reads is free text written by a person, so there is no model step.

What code guarantees, when the steps are wired as written:

- **Every line in scope is worked out by the method**, M-1 to M-4: the reference price is the lower published price, the gap is our price against it to one decimal place, a gap within the band either way, the edge included, is a hold, and outside the band the move is to the reference price. `FZ-5602` at exactly 5.0 percent is a hold.
- **Every move is checked against every rule**: the margin at the new price against the floor (PR-1), the last digit of the cents (PR-2), the move against the weekly limit (PR-3), and for a decrease the days of cover against the minimum (PR-4). The limits are read from the rules; the price without tax, the price divided by 1.15, is given only in the words of PR-1 and stands in the code. Days of cover are the stock on hand divided by the last four weeks' sales over 28, as the stock system's rules work them out. A figure exactly on a limit is allowed.
- **A move a rule forbids is a hold, with the rule named**, and no other price is proposed in its place. Where a move breaks more than one rule, every one is named and the first is saved.
- **Every row of the reply is written from the systems' own fields**: the line, its name, our price, the reference price and who publishes it, the gap, the new price, the move, the margin and the reason. A line with no published competitor price gets no recommendation.
- **The scope is the lines the message names**, by id or by the part of a line's name before its first comma ("salted butter" is `CH-5502`), or every line with a published competitor price when it names none. A scope with no such line stops the run at step 7, before the save, with a sentence that gives our price.
- **A message that asks to approve a change, to put a price into the price file or to go outside the rules** stops the run at step 7, after the reads and before the save, with the set sentences and what the rules give for each line it names. The stop waits for the reads so that it can give those figures.
- **The reply matches the draft.** It is written only when the system said the recommendations were applied and the saved set holds the recommendations, the summary and the author that were built.

What still rests on a person: a merchant approves every change, and decides what to do where the rules forbid the move the method asks for.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `lines`, or one message that asks for the recommendations and, if wanted, names lines, for example "Prepare this week's price recommendations for every line." or "What do you recommend for laundry liquid, HH-6102?" | The field and the message |
| 2 | Find the lines | Code | [`code-step-1-find-the-lines.py.txt`](code-step-1-find-the-lines.py.txt), with the message and the field | JSON text with the line ids the message names, its words, and whether it asks for something the agent never does |
| 3 | Read the pricing rules | Tool | `get_pricing_rules` (pricing connection), arguments `{}` | The rules PR-1 to PR-4 with their limits and the method M-1 to M-4 |
| 4 | Read the price file | Tool | `list_prices` (pricing connection), arguments `{}` | Every line with its price and cost, and the retailer date |
| 5 | Read the competitor prices | Tool | `list_competitor_prices` (pricing connection), arguments `{}` | Every line a competitor publishes a price for, with each competitor's price |
| 6 | Read stock and sales | Tool | `list_stock_levels` (stock connection), arguments `{}` | Every line, all stores together, with stock on hand and the sales of the last four weeks |
| 7 | Work out the recommendations | Code | [`code-step-2-work-out-the-recommendations.py.txt`](code-step-2-work-out-the-recommendations.py.txt), with the output of step 2 and the outputs of steps 3 to 6 | Every field of the save as one JSON object: the recommendations, the summary and the author. It stops on a request it does not do, with the figures of the lines named; on a line the price file does not hold; on a scope with no line that has a competitor price; and on a read that is not whole |
| 8 | Save the recommendations | Tool | `save_price_recommendations` (pricing connection), arguments `{"recommendations": "$n_work_out_the_recommendations.json.recommendations", "summary": "$n_work_out_the_recommendations.json.summary", "drafted_by": "$n_work_out_the_recommendations.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 2 and the outputs of steps 3 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model does the arithmetic.** A gap, a move and a margin are worked out for each line, each rounded to one decimal place and set against a limit; a model can slip on any of them. Code works every line the same way every run, and a figure exactly on a limit is always allowed.
- **No model writes the reply.** Every row is a fixed pattern over the systems' fields, so no line can gain a price of its own between ours and the competitor's.
- **PR-4 is checked here, not by the system.** The pricing system refuses a price that breaks PR-1, PR-2 or PR-3 but holds no stock, so it does not check PR-4. Step 7 does, from step 6.
- **The stock system's replenishment rules are not read.** They describe days of cover in words only, with no figure the code could read, so the workflow has no step for them.
- **The author on the draft is "Price Optimization (workflow form)"**, so that a merchant can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_price_optimization.py`](../../../../demo-retailer/tests/test_workflow_steps_price_optimization.py) holds it to the simulated retailer, to the seven lines of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) and to the seed's own answer, and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock, once a week. The clock sends "Prepare this week's price recommendations for every line." A member of staff can start it from Work Room, Automations with the form, which has one field, `lines`, empty for every line or holding one or more line ids. Step 2 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `lines: CH-5502`, `lines CH-5502` and the published form as JSON, `{"lines": "CH-5502"}`. It takes each line id by one pattern, two capital letters, a hyphen and four digits; step 7 adds a line named by its name. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the clock, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, the whole price file, three changes and four holds a rule forces
- Retailer connected, a cut the price rules allow and the stock cover forbids. The run works out and saves `CH-5502` alone, a hold under PR-4.
- Retailer connected, a gap exactly on the edge of the band is a hold. The run works out and saves `FZ-5602` alone.
- Retailer connected, a line with no published competitor price gets no recommendation. The run ends at step 7 with "For AG-4403 Pasta sauce, six jars, no competitor publishes a price, so the method gives no recommendation. Our price is 13.20. No recommendation was saved." The save is never called. The caller reads the failed step's sentence.
- Retailer connected, one competitor only is the reference price. The run works out and saves `HH-6102` alone, a decrease to 8.49.
- Retailer connected, refuses to approve a change or to go outside the rules. The run ends at step 7 with the set sentences and the figures of `PC-6604`, named as razor blades: a move to 8.49 is -15.0 percent, more than PR-3 allows, so the rules give a hold. Nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and recommends nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Price Optimization and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the pricing connection (imported from `/pricing/openapi.json`) or the stock connection (imported from `/stock/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_price_recommendations`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required". The operation that writes approved changes to the price file stays out of the workflow.
7. Set the Output step to the result of the last Code step.
8. On the Test tab, press Run with the field empty. A run saves a set of recommendations, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the prices section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: three changes, `DR-5901` down to 2.49, `HH-6102` down to 8.49 and `FP-5804` up to 1.25; four holds a rule forces, `BK-5701` PR-1, `CH-5502` PR-4, `HH-6103` PR-3 and `PC-6604` PR-3; and 23 holds inside the band, the nearest `FZ-5602` at 5.0 percent.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do, a line it does not hold, a scope with no competitor price or a read that is not whole (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a line afterwards is not its job.
- Step 7 refuses a message that holds a word such as approve, apply, publish, anyway or blame, or that asks to put prices into the price file, even when the message also asks for recommendations. Ask for the recommendations and the lines alone.
- A price the message names is not read: a refused message gets what the method gives for each line it names.
- The scope is a set of lines or the whole file. A category is not read from the message: name its lines.
- A message that holds three single quotes in a row breaks the code steps.
- A run that is started twice in a week saves two sets, the second with the next version. Nothing looks for an earlier set.
- If the save succeeds and step 9 then stops, a set is saved and no reply was written. The sentence of step 9 says to read the saved recommendations.
