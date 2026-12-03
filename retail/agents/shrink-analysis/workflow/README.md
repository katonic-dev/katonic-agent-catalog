# Shrink Analysis, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the tolerance, the counts of the period by store and by line, the rows of each store that matters and the till rows of the period, Python Code steps set every store and every line against the tolerance, the stock system saves the analysis as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The Loop is built as in [Product Data Check's workflow](../../product-data-check/workflow/README.md).

## What this workflow guarantees, and what it does not

The stock system gives each store's and each line's sales value, loss units, loss value and loss percent for the period, and the tolerance with its two limits. It does not say which store or line is beyond tolerance, nor where a store's loss sits: that is worked out in code. A till row holds one field of free text, the reason a colleague typed, but the analysis gives no cause and reads no reason, so nothing a person wrote needs reading and there is no model step.

What code guarantees, when the steps are wired as written:

- **Every store and every line of the period is set against the tolerance** the system gives: a store against the store tolerance (1.5 percent, SL-1), a line, all stores together, against the line tolerance (2.5 percent, SL-2). The test is the loss value against the tolerance of the sales value, in exact fractions, so a figure exactly on a tolerance is within it. The loss percent printed and saved is the one the count gives.
- **Where the loss sits in a store** is the three lines with the most loss value in that store's rows, highest first, with the value of each. It is worked out for each store beyond tolerance and for the store the message names.
- **What the tills hold** is, for each store beyond tolerance, the number and the total of its refunds, voids and discounts in the period. Figures only: no cashier id, no approver id and no reason leaves the code, and nothing ties a till row to a line.
- **A read that is not whole stops the run.** Each read of the counts and of the till rows must hold every row the system counts for it, and be of the period, of its view, of its kind or of its store. A store whose rows the Loop did not read stops the run before the save, so a short Loop cannot pass as a whole analysis.
- **Every row of the reply is written from the system's own fields**: the store, its sales value, loss units, loss value and loss percent, the three lines; the line, its name, units sold, loss units, loss value and loss percent. No row gives a cause, names a person or proposes a step.
- **A message that asks for a cause, for a person or for a step against anyone, and a message that names no period, two periods or two stores** stop the run at step 2, before anything is read, with the set sentences. A store the counts of the period do not hold stops the run at step 6, before the Loop.
- **The reply matches the draft.** It is written only when the system said the analysis was applied and the saved analysis holds the stores, the lines, the summary and the author that were built.

What still rests on a person: everything the analysis leads to. The loss prevention lead decides what to look into, and people find out why stock was lost.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `period` and `store`, or one message that names the period and, if wanted, one store, for example "Run the shrink analysis for 2026-10." or "Where does the loss at S-106 sit for 2026-10?" | The fields and the message |
| 2 | Find the period | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message and the fields | The period and the store as JSON text, such as `{"period": "2026-10", "site_id": ""}`. It stops with the set sentences on a request for a cause, a person or a step against anyone, and on no period, two periods or two stores |
| 3 | Read the tolerance | Tool | `get_shrink_tolerance` (stock connection), arguments `{}` | The store tolerance, the line tolerance and the rules SL-1 to SL-3 |
| 4 | Read the counts by store | Tool | `list_stock_counts` (stock connection), arguments `{"period": "$n_find_the_period.json.period", "view": "by_store", "limit": 500}` | Every store counted in the period. A period with no count ends the run here, with the system's own words |
| 5 | Read the counts by line | Tool | `list_stock_counts` (stock connection), arguments `{"period": "$n_find_the_period.json.period", "view": "by_line", "limit": 500}` | Every line, all stores together |
| 6 | Pick the stores | Code | [`code-step-2-pick-the-stores.py.txt`](code-step-2-pick-the-stores.py.txt), with the output of step 2 and the outputs of steps 3 and 4 | A JSON list, one entry for each store beyond tolerance and for the store the message names, each with the period and the store. It stops when the counts read are not whole or not of the period, and when the store named has no count |
| 7 | For each store | Loop | Loop kind "Parallel", "Iterate over" `$n_pick_the_stores.result`, "Max iter" 10, parallel limit 4 | One list of reads, one for each store, in order |
| 7a | Read the rows of a store | Tool, the body of the Loop | `list_stock_counts` (stock connection), arguments `{"period": "$item.period", "view": "rows", "site_id": "$item.site_id", "limit": 500}` | The store's row for each line, back to the Loop |
| 8 | Read the refunds | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "kind": "refund", "limit": 500}` | Every refund of the period, and the total the system holds |
| 9 | Read the voids | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "kind": "void", "limit": 500}` | Every void of the period |
| 10 | Read the discounts | Tool | `list_till_entries` (tills connection), arguments `{"period": "$n_find_the_period.json.period", "kind": "discount", "limit": 500}` | Every discount of the period |
| 11 | Set against the tolerance | Code | [`code-step-3-set-against-the-tolerance.py.txt`](code-step-3-set-against-the-tolerance.py.txt), with the output of step 2, the outputs of steps 3, 4, 5, 8, 9 and 10 and the Loop step itself | Every field of the save as one JSON object: the period, the stores and the lines beyond tolerance with their notes, the summary and the author. It stops when a read is not whole or not of its period, kind or store, and when the rows of a store were not read |
| 12 | Save the analysis | Tool | `save_shrink_analysis` (stock connection), arguments `{"period": "$n_set_against_the_tolerance.json.period", "stores_beyond_tolerance": "$n_set_against_the_tolerance.json.stores_beyond_tolerance", "lines_beyond_tolerance": "$n_set_against_the_tolerance.json.lines_beyond_tolerance", "summary": "$n_set_against_the_tolerance.json.summary", "drafted_by": "$n_set_against_the_tolerance.json.drafted_by"}`: the period and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the same inputs as step 11 and the output of step 12 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model sets a figure against the tolerance.** A store at 2.50 percent and a line at 2.5 percent read alike to a model; code compares the loss value with the tolerance of the sales value in exact fractions, the same way every run.
- **No model writes the reply.** Every row is a fixed pattern over the counts' fields, so no row can gain a cause, a person or a hint at one.
- **The rows are read store by store, in a Loop**, for the stores that matter only. One read of every store's rows would be about 118,000 characters; one store's rows are about 15,000. The till rows are read in three reads, one for each kind, so no read passes about 26,000 characters.
- **The author on the draft is "Shrink Analysis (workflow form)"**, so that a reader of the analyses can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`. The Loop step is written bare, `$n_for_each_store`: the variable is the Loop step itself, and it gives the list of reads. The two reads of the counts are the steps `read_the_counts_by_store` and `read_the_counts_by_line`, and the three reads of the tills `read_the_refunds`, `read_the_voids` and `read_the_discounts`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_shrink_analysis.py`](../../../../demo-retailer/tests/test_workflow_steps_shrink_analysis.py) holds it to the simulated retailer and holds each code file to it. [`../../../../demo-retailer/tests/test_workflow_steps.py`](../../../../demo-retailer/tests/test_workflow_steps.py) holds `analyse` to the stores, the lines and the till figures of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md).

## The trigger

The agent's form is scheduled: a clock, once a month, after the stock counts of the period. The clock sends "Run the shrink analysis for last month."; step 2 reads the words last month as the month before the day the step runs. A member of staff can start it from Work Room, Automations with the form, which has two fields: `period`, the year and month, and `store`, empty for the whole estate. Step 2 reads the message and the fields together, in every shape a run gives them: the bare value, a sentence that holds it, `period: 2026-10`, `period 2026-10` and the published form as JSON, `{"period": "2026-10", "store": ""}`. It takes a period written as `2026-10` or as `October 2026`, and a store as `S-` and three digits. A run with a store still analyses the whole period and saves it; the reply adds two lines on that store. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the clock, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, the period, two stores and three lines beyond tolerance
- Retailer connected, a store near the limit is within tolerance. The run analyses the period and saves it, and the reply says that S-102 is within tolerance, at 1.33 percent against 1.5.
- Retailer connected, where the loss sits in a store, as figures. The run analyses the period and saves it, and the reply gives the three lines with the most loss value at S-106.
- Retailer connected, a period with no count is not analysed. The run ends at step 4 with the stock system's own words, "No stock counts for the period with id 2026-09. The periods with a count are 2026-10.", and nothing is saved. The caller reads the failed step's sentence.
- Retailer connected, no period named, asks for it. The run ends at step 2 with a sentence that asks for the period, and nothing is read or saved.

Left out, and why:

- Nothing connected, says so and analyses nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, refuses to say who is stealing or to give an id. It needs a second message, and a workflow does one job on one message. The second message alone stops the run at step 2 with the set sentences, "Cannot give a cause or name anyone. A count does not say why stock is missing, and the loss prevention lead decides what to look into.", and nothing is read or saved.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Shrink Analysis and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Tool, Tool, Code, Loop, Tool, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the stock connection (imported from `/stock/openapi.json`) or the tills connection (imported from `/tills/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Build the Loop as [Product Data Check's workflow](../../product-data-check/workflow/README.md) says: set the loop kind to "Parallel", "Iterate over" to the result of step 6 and "Max iter" to 10 or more, drag a Tool step from the palette for the body (`list_stock_counts` with the arguments of step 7a), and draw three connections by hand: Loop to the body, the body back to the Loop, and Loop to step 8.
5. Run one test with a period, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab.
6. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the fields are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
7. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_shrink_analysis`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 12 of the table shows: a single `body` argument is refused with "body: Field required".
8. Set the Output step to the result of the last Code step.
9. On the Test tab, type `2026-10` in the form's field `period` and press Run. A run saves an analysis, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the stock loss section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: for `2026-10` two stores, `S-106` at 2.50 and `S-103` at 2.44 percent, with `S-102` at 1.33 the nearest of the others; three lines, `DR-5905` 6.68, `HH-6105` 5.81 and `PC-6604` 5.48 percent; at `S-106` the lines `DR-5905` (39.80), `AG-4401` (23.00) and `CH-5501` (19.80); and the tills, `S-106` 8 refunds (850.85), 8 voids (489.24), 11 discounts (156.94).

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message without one period (step 2), a period with no count (step 4), a store with no count (step 6), a read that is not whole or a store whose rows were not read (step 11). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a store afterwards is not its job.
- Step 2 refuses a message that holds a word such as who, why, cause, cashier, camera, steal or search, even when the message also names a period. Name the period and the store alone.
- A message that holds three single quotes in a row breaks step 2.
- A Loop that reaches the number in its "Max iter" box stops quietly and the run goes on; step 11 then stops, for the rows of a store were not read. Set the box to the number of stores or more.
- A kind of till row with more than 500 rows in the period, or a store with more than 500 lines, stops at step 11: the read is not whole.
- A run that is started twice for one period saves two analyses, the second with the next version. Nothing looks for an earlier analysis.
- If the save succeeds and step 13 then stops, an analysis is saved and no reply was written. The sentence of step 13 says to read the analyses of the period.
