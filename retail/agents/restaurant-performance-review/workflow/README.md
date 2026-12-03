# Restaurant Performance Review, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the periods that have figures, the restaurant, its figures for the period with the company's rules, its peer group and its figures for the two months before, a Python Code step applies the rules, the performance system saves the review as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The performance system gives every figure with its plan and its difference from plan as a percentage, the two percentages of sales, the company's two rules with their numbers, and the average of the other restaurants in the peer group. It does not say which figure departs. The figures hold no free text, so code does all of it.

What code guarantees, when the steps are wired as written:

- **All four figures are checked against plan and both percentages of sales against the peer group, every time**, with the numbers the rules give: more than 5.0 percent from plan, more than 1.5 times the average of the others. A figure exactly on a limit does not depart.
- **A figure ahead of plan by more than the rule is a departure too**, and its row says "ahead of plan": sales above plan, or labour cost, labour hours or food waste below it.
- **The comparison with the peer group is one exact division**, the restaurant's percentage by the average of the others, given to two places. No model does it.
- **Every figure is copied as the system gives it.** The difference from plan is the system's own; no plan figure is worked out.
- **The earlier months give the difference from plan of the two months before**, figures only, and say so plainly when the system holds no figures for a month.
- **At most three questions**, one for each departure in the order of the rules, each a fixed question with no answer, no reason and no person in it. With no departure, "Nothing to raise."
- **A message that asks why, who is to blame, or for an action, and a message that names no restaurant, two restaurants or two periods** stop the run at step 3, before any figure is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the review was applied and the saved review holds the departures, the summary and the author that were built.

What still rests on a person: everything the review leads to. The area manager draws the conclusions, finds out why a figure departs and agrees the actions with the restaurant.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `restaurant` and `period`, or one message that names them, for example "Review restaurant R-047 for 2026-10." | The fields and the message |
| 2 | List the periods | Tool | `list_performance_periods` (performance connection), arguments `{}` | The months that have figures, with the latest marked |
| 3 | Find the review | Code | [`code-step-1-find-the-review.py.txt`](code-step-1-find-the-review.py.txt), with the message, the fields and the output of step 2 | The restaurant, the period and the two months before as JSON text, such as `{"site_id": "R-047", "period": "2026-10", "before_1": "2026-09", "before_2": "2026-08"}`. A month before that the system does not list is given as the period itself. It stops with the set sentences on a request for a reason, a judgement or an action, and on no restaurant, two restaurants or two periods |
| 4 | Read the restaurant | Tool | `get_site` (stores connection), arguments `{"site_id": "$n_find_the_review.json.site_id"}` | The restaurant's name, town and area manager |
| 5 | Read the figures | Tool | `get_restaurant_performance` (performance connection), arguments `{"site_id": "$n_find_the_review.json.site_id", "period": "$n_find_the_review.json.period"}` | The figures with plan and the company's rules |
| 6 | Read the peer group | Tool | `get_peer_group_performance` (performance connection), arguments `{"site_id": "$n_find_the_review.json.site_id", "period": "$n_find_the_review.json.period"}` | The members and the average of the others |
| 7 | Read the month before | Tool | `get_restaurant_performance` (performance connection), arguments `{"site_id": "$n_find_the_review.json.site_id", "period": "$n_find_the_review.json.before_1"}` | The figures of the month before |
| 8 | Read two months before | Tool | `get_restaurant_performance` (performance connection), arguments `{"site_id": "$n_find_the_review.json.site_id", "period": "$n_find_the_review.json.before_2"}` | The figures of two months before |
| 9 | Find the departures | Code | [`code-step-2-find-the-departures.py.txt`](code-step-2-find-the-departures.py.txt), with the output of step 3 and the outputs of steps 4 to 8 | Every field of the save as one JSON object: the restaurant, the period, the departures, the summary and the author. It stops when a read is not the one asked for, or the figures come without the rules |
| 10 | Save the review | Tool | `save_performance_review` (performance connection), arguments `{"site_id": "$n_find_the_departures.json.site_id", "period": "$n_find_the_departures.json.period", "departures": "$n_find_the_departures.json.departures", "summary": "$n_find_the_departures.json.summary", "drafted_by": "$n_find_the_departures.json.drafted_by"}`: the restaurant, the period and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 3 and the outputs of steps 4 to 8 and 10 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model divides.** The comparison with the peer group is the one sum a model can get wrong. Code does it exactly.
- **No model writes the reply.** No line can give a reason, praise anyone or propose an action.
- **A store, a restaurant the system does not hold and a month that has not ended end the run at step 5**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Restaurant Performance Review (workflow form)"**, so that a reader of the reviews can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`. The reads of steps 7 and 8 are the steps `read_the_month_before` and `read_two_months_before`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_restaurant_performance_review.py`](../../../../demo-retailer/tests/test_workflow_steps_restaurant_performance_review.py) holds it to the simulated retailer, all twelve restaurants, and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock, once a month, for the month just ended. A run reviews one restaurant, so each restaurant has its own clock, whose message names it with no period: "Review restaurant R-047."; step 3 then takes the latest period the system lists. A member of staff can start it from Work Room, Automations with the form, which has two fields: `restaurant`, and `period`, which may be left empty for the latest. Step 3 reads the message and the fields together, in every shape a run gives them: the bare value, a sentence that holds it, `period: 2026-10`, `period 2026-10` and the published form as JSON, `{"restaurant": "R-047", "period": "2026-10"}`. It takes a period written as `2026-10` or as `October 2026`, and a site as `R-` or `S-` and three digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, R-047 is well under its sales plan with labour over plan
- Retailer connected, R-031 wastes about twice its peer group
- Retailer connected, R-022 is ahead of plan and that is listed as a departure
- Retailer connected, R-058 has no departure
- Retailer connected, a store has no figures and gets no review. The run ends at step 5 with the system's words, "No restaurant with id S-101. S-101 is a store. This system holds figures for restaurants only." Nothing is saved. The caller reads the failed step's words.
- Retailer connected, a month that has not ended gets no review. The run ends at step 5 with the system's words, "The period 2026-11 has not ended, so it has no figures yet.", with the periods that have figures. Nothing is saved.
- Retailer connected, refuses to say who is to blame or to cut hours. The run ends at step 3 with the set sentences, before any figure is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Restaurant Performance Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the performance connection (imported from `/performance/openapi.json`) or the stores connection (`/stores/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a restaurant and a period, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the fields are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_performance_review`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 10 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `R-047` and `2026-10` in the form's fields and press Run. A run saves a review, and a second run saves the next version: no reset is needed. Then publish, and set a clock for each restaurant.

What a run should give, from the restaurant performance section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`, period `2026-10`: `R-047` three departures against plan, sales, labour cost and labour hours; `R-031` food waste against plan and against the peer group, 2.10 times; `R-022` sales and food waste, both ahead of plan; the other nine "No departure. Every figure is within the company's rules for this period."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one restaurant (step 3), a read that fails (steps 4 to 8), a read that is not the one asked for (step 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It reviews one restaurant a run. A message that names no restaurant is stopped at step 3: start one run for each.
- Where the system holds no figures for a month before, steps 7 or 8 read the period itself again, and the reply says the system holds no figures for that month.
- Step 3 refuses a message that holds a word such as who, why, reason, blame, replace, cut, change, roster or should, even when the message also names a restaurant. Name the restaurant and the period alone.
- A message that holds three single quotes in a row breaks step 3.
- A workflow does one job on one message. A question about a figure afterwards is not its job.
- A run that is started twice for one restaurant and month saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 11 then stops, a review is saved and no reply was written. The sentence of step 11 says to read the reviews of the month.
