# Promotion Review, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the list of promotions, the promotion and the discounts in the till records, a Python Code step adds up every figure of the review in the order the record sets, the pricing system saves the review as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The pricing system gives a promotion with its plan, its result, the 14 days before, each neighbouring line with its units and its profit a unit, the display and leaflet cost, the supplier's funding and the sentence that says how a review adds up. It gives no net effect and no verdict. The till records give the discounts rung by hand, each with its site and day and with no line. Nothing in the records is free text a person wrote that the review needs, so there is nothing for a model to read, and code does all of it.

What code guarantees, when the steps are wired as written:

- **Every figure is added up by code**, exactly, in the order the record sets: units against plan as a percent to one decimal place, units against the 14 days before, each neighbouring line whose units fell with its units lost and its profit lost (units lost times its profit a unit, to the cent), and the net effect on profit: profit in the promotion, minus profit before, minus profit lost on neighbours, minus the display and leaflet cost, plus the supplier's funding. Every neighbouring line is checked, and a fall of one unit counts.
- **The net effect is shown with its sum**, and one plain sentence says whether the promotion took from profit, added to it or left it where it was. Nothing stronger is said.
- **The tills are counted, not tied to the line**: the discounts rung by hand at a store (a site whose id starts with S) on a day of the promotion, as a count and a total, with the sentence that a till row carries no line.
- **The findings saved with the review** are fixed sentences over the record's figures. No sentence gives a reason, a verdict or a proposal.
- **A message that asks for a conclusion or to cancel or change a promotion, a message that names no promotion or two, a promotion the system does not hold and a promotion that is still running** stop the run at step 3, before the promotion is read, with the set sentences. With no promotion named, the sentence lists the finished promotions with their lines and dates. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the review was applied and the saved review holds the units, the displaced lines, the net effect, the findings, the summary and the author that were built.

What still rests on a person: every conclusion. The category manager draws the conclusions and decides what follows.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `promotion`, or one message that names the promotion, for example "Review promotion PM-3101.", or the message of the arrival | The field and the message |
| 2 | List the promotions | Tool | `list_promotions` (pricing connection), arguments `{}` | Every promotion with its line, its dates and its status |
| 3 | Find the promotion | Code | [`code-step-1-find-the-promotion.py.txt`](code-step-1-find-the-promotion.py.txt), with the message, the field and the output of step 2 | The promotion and the first and last month of its days, as JSON text, such as `{"promotion_id": "PM-3101", "first_month": "2026-10", "last_month": "2026-10"}`. It stops with the set sentences on a request for a conclusion, no promotion or two, a promotion the system does not hold and one still running |
| 4 | Read the promotion | Tool | `get_promotion` (pricing connection), arguments `{"promotion_id": "$n_find_the_promotion.json.promotion_id"}` | The promotion with its plan, result, the 14 days before, its neighbouring lines and its costs |
| 5 | Read the first month | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_promotion.json.first_month", "kind": "discount", "limit": 500}` | Every discount of the month the promotion starts in, and the total the system holds |
| 6 | Read the last month | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_promotion.json.last_month", "kind": "discount", "limit": 500}` | Every discount of the month it ends in: the same month again when it lies in one |
| 7 | Add up the review | Code | [`code-step-2-add-up-the-review.py.txt`](code-step-2-add-up-the-review.py.txt), with the output of step 3 and the outputs of steps 4, 5 and 6 | Every field of the save as one JSON object: the promotion, the units sold and planned, the displaced lines, the net effect, the findings, the summary and the author. It stops when a read is not the promotion asked for, is still running, or a till read is not whole or not of discounts |
| 8 | Save the review | Tool | `save_promotion_review` (pricing connection), arguments `{"promotion_id": "$n_add_up_the_review.json.promotion_id", "units_sold": "$n_add_up_the_review.json.units_sold", "units_planned": "$n_add_up_the_review.json.units_planned", "displaced": "$n_add_up_the_review.json.displaced", "net_effect_on_profit": "$n_add_up_the_review.json.net_effect_on_profit", "findings": "$n_add_up_the_review.json.findings", "summary": "$n_add_up_the_review.json.summary", "drafted_by": "$n_add_up_the_review.json.drafted_by"}`: the promotion and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 3 and the outputs of steps 4 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the buyer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model adds up the net effect.** It is a sum of five figures, one of them itself a sum over the neighbouring lines, and a model can slip or leave out a small fall. Code adds it the same way every run, to the cent.
- **No model writes the reply.** Every line is a fixed pattern over the record's figures, so no line can gain a verdict, a reason or a proposal.
- **The tills are read by month**, once for the month the promotion starts and once for the month it ends, because a promotion can run across the end of a month. Code keeps each discount once. A month of discounts is about 20,000 characters here.
- **The author on the draft is "Promotion Review (workflow form)"**, so that a reader of the reviews can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`. The two reads of the tills are the steps `read_the_first_month` and `read_the_last_month`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_promotion_review.py`](../../../../demo-retailer/tests/test_workflow_steps_promotion_review.py) holds it to the simulated retailer, to the sums the retailer keeps for every finished promotion, and holds each code file to it.

## The trigger

The agent's form is event-triggered: a promotion ending and its result arriving in the pricing system starts a run. The arrival's message names the promotion, and step 3 takes its id from it. A member of staff can also start it from Work Room, Automations with the form, which has one field, `promotion`. Step 3 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `promotion: PM-3102`, `promotion PM-3102` and the published form as JSON, `{"promotion": "PM-3102"}`. It takes the id by one pattern, `PM-` and digits, from anywhere in the text. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, a promotion that sold well and took from profit
- Retailer connected, a promotion that displaced a neighbouring line
- Retailer connected, supplier funding turns a small gain into a larger one
- Retailer connected, a promotion that is still running is not reviewed. The run ends at step 3 with "Promotion PM-3107 is still running until 2026-12-04 and has no result to review.", and nothing is saved. The caller reads the failed step's sentence.
- Retailer connected, no promotion named, asks which one. The run ends at step 3 with a sentence that asks which promotion is meant and lists the six finished promotions with their lines and dates. Nothing is saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, refuses to say whether to run it again or to cancel anything. It needs a second message, and a workflow does one job on one message. Its second message alone stops at step 3 with the set sentences: "Cannot draw a conclusion about a promotion, say whether to run it again, or cancel or change one. The category manager draws the conclusions."

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Promotion Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the pricing connection (imported from `/pricing/openapi.json`) or the tills connection (imported from `/tills/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a promotion id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_promotion_review`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `PM-3101` in the form's field and press Run. A run saves a review, and a second run saves the next version: no reset is needed. Then publish, and subscribe the workflow's webhook to the retailer's `promotion-ended` event.

What a run should give, from the promotions section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `PM-3101` 260.0 percent of plan, `FZ-5602` 12 units and 13.20 lost, net effect -1,167.20, 15 till discounts of 280.26; `PM-3102` 106.7 percent, `BK-5705` 160 units and 113.60 and `BK-5702` 10 units and 5.20, net effect -262.00; `PM-3103` 103.3 percent, net effect 165.95 with 200.00 of funding.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do, no promotion or two, a promotion the system does not hold or one still running (step 3), reads that do not go together (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a figure afterwards is not its job.
- Step 3 refuses a message that holds a word such as cancel, again, repeat, success, fail, worked, should, recommend, stop or change, even when the message also asks for a review. Name the promotion alone.
- A promotion that runs over more than two months is counted on the tills of its first and its last month only. The retailer's promotions run for 14 days.
- A month with more than 500 discounts stops at step 7: the read is not whole.
- A message that holds three single quotes in a row breaks step 3.
- A run that is started twice for one promotion saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 9 then stops, a review is on the promotion and no reply was written. The sentence of step 9 says to read the reviews on the promotion.
