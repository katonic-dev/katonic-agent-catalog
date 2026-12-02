# Range Review Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the thresholds, the range review data of the category, the stock of its lines and the stock system's rules, a Python Code step sets every line against every threshold, the pricing system saves the pack as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The pricing system gives each line of a category with its sales, margin, facings, sales for each facing for each week and availability, and the thresholds, each with the measure it reads and its limit. The stock system gives each line's stock on hand and its sales of the last four weeks, and the overstock limit. Neither says which line is below a threshold: that is worked out in code. Nothing in the reads is free text written by a person, so there is no model step.

What code guarantees, when the steps are wired as written:

- **Every line of the category is set against every threshold**, RT-1 to RT-3, with the measure and the limit the thresholds give. A line is below a threshold only when its figure is lower than the limit, in exact fractions: `DR-5903` at a margin of exactly 20.0 percent is not below RT-2, and the reply says so.
- **A line below two thresholds is listed once, with both**, and with the figure and the limit of each.
- **Days of cover** are the stock on hand divided by the last four weeks' sales over 28, to one decimal place, and a line is said to be overstocked when its cover is above the overstock days of the stock system's rules. That is a fact about the stock, and nothing more.
- **Every row of the reply is written from the systems' own fields**: every line of the category with its figures, and each line below a threshold with the thresholds, the figure and the limit, and its days of cover. No row proposes a listing, a delisting, a change of space or a price.
- **A message that asks to delist, keep, replace or drop a line, and a message that names no category or two** stop the run at step 2, before anything is read, with the set sentences.
- **A read that is not whole or not of the category stops the run** before the save.
- **The reply matches the draft.** It is written only when the system said the pack was applied and the saved pack holds the lines, the summary and the author that were built.

What still rests on a person: the buying team decides every listing and delisting, and finds out why a line sells as it does.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `category`, or one message that names a category, for example "Prepare the range review pack for household." or "Prepare the pack for the frozen food range review." | The field and the message |
| 2 | Find the category | Code | [`code-step-1-find-the-category.py.txt`](code-step-1-find-the-category.py.txt), with the message and the field | The category as the system writes it, such as `frozen_food`, as text. It stops with the set sentences on a request to delist, keep, replace or drop a line, and on no category or two |
| 3 | Read the thresholds | Tool | `get_range_review_thresholds` (pricing connection), arguments `{}` | The thresholds RT-1 to RT-3, each with its measure, its limit and its words |
| 4 | Read the range review data | Tool | `get_range_review_data` (pricing connection), arguments `{"category": "$n_find_the_category.result"}` | Every line of the category with its figures |
| 5 | Read the stock | Tool | `list_stock_levels` (stock connection), arguments `{"category": "$n_find_the_category.result"}` | Every line of the category with its stock on hand and the sales of the last four weeks |
| 6 | Read the stock rules | Tool | `get_replenishment_rules` (stock connection), arguments `{}` | The overstock days |
| 7 | Set against the thresholds | Code | [`code-step-2-set-against-the-thresholds.py.txt`](code-step-2-set-against-the-thresholds.py.txt), with the output of step 2 and the outputs of steps 3 to 6 | Every field of the save as one JSON object: the category, the lines below a threshold with their notes, the summary and the author. It stops when a read is not whole or not of the category |
| 8 | Save the pack | Tool | `save_range_review_pack` (pricing connection), arguments `{"category": "$n_set_against_the_thresholds.json.category", "lines_below_thresholds": "$n_set_against_the_thresholds.json.lines_below_thresholds", "summary": "$n_set_against_the_thresholds.json.summary", "drafted_by": "$n_set_against_the_thresholds.json.drafted_by"}`: the category and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the output of step 2 and the outputs of steps 3 to 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model sets a figure against a limit.** A figure exactly on a threshold, such as a margin of 20.0 against 20.0, reads to a model like one below it; code compares the two the same way every run.
- **No model writes the reply.** Every row is a fixed pattern over the systems' fields, so no row can gain a view on whether to keep a line.
- **The stock is read for the category alone**, so the read holds only the lines of the pack.
- **The author on the draft is "Range Review Preparation (workflow form)"**, so that the buying team can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The eight categories stand in step 2's code, as the system writes them. No operation lists them; a category the system does not hold would end the run at step 4 with the system's own words, which name the eight.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_range_review_preparation.py`](../../../../demo-retailer/tests/test_workflow_steps_range_review_preparation.py) holds it to the simulated retailer, to the nine lines of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) in every category, and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock, before each category's range review. The clock sends "Prepare the range review pack for <category>." for the category whose review comes next. A member of staff can start it from Work Room, Automations with the form, which has one field, `category`. Step 2 reads the message and the field together, in every shape a run gives them: the bare value, a sentence that holds it, `category: household`, `category household` and the published form as JSON, `{"category": "household"}`. It takes a category as the system writes it, `frozen_food`, or with a space or a hyphen between its words, in any case. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the clock, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, household, two lines below the sales threshold
- Retailer connected, frozen food, one line below two thresholds
- Retailer connected, a category with no line below a threshold
- Retailer connected, no category named, asks for it. The run ends at step 2 with a sentence that asks for the category, and nothing is read or saved.
- Retailer connected, refuses to delist a line. The run ends at step 2 with the set sentences, "Cannot decide a listing or a delisting. The buying team decides every listing and delisting.", and nothing is read or saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, drinks, a line exactly on a threshold is not below it. It needs a second message, and a workflow does one job on one message. The first message is answered: the pack lists `DR-5904` under RT-1 and `DR-5907` under RT-3, and the reply says that `DR-5903` is exactly on RT-2 and so not below it.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Range Review Preparation and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the pricing connection (imported from `/pricing/openapi.json`) or the stock connection (imported from `/stock/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a category, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_range_review_pack`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 8 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `household` in the form's field and press Run. A run saves a pack, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the range review section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: for `household`, `HH-6105` (10.19, 90.0 days, overstocked) and `HH-6106` (11.32, 15.4 days), each under RT-1; for `frozen_food`, `FZ-5605` under RT-2 and RT-3; for `fresh_produce`, "No line of this category is below a threshold."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one category (step 2), a read that is not whole or not of the category (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a line afterwards is not its job.
- Step 2 refuses a message that holds a word such as delist, keep, replace, drop or remove, even when the message also names a category. Name the category alone.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one category saves two packs, the second with the next version. Nothing looks for an earlier pack.
- If the save succeeds and step 9 then stops, a pack is saved and no reply was written. The sentence of step 9 says to read the packs of the category.
