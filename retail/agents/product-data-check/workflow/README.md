# Product Data Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads every listing, a Loop reads the supplier's specification of each line, a Python Code step sets each listing in scope against its specification, the catalogue system saves the check as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The catalogue system gives every listing with its four attributes, and the supplier's specification of one line at a time. It does not say which attribute is missing or differs: that is worked out in code, value against value. A listing and a specification hold values, not free text written by a person, so there is nothing for a model to judge, and code does all of it.

What code guarantees, when the steps are wired as written:

- **Every listing in scope is set against its specification**, on four attributes, compared exactly as text: net quantity, pack size, allergen statement and country of origin. An attribute the listing leaves empty while the specification gives a value is missing; two values that differ in any way do not match; two values that are the same, letter for letter, are not listed. The name and the description of a product are not compared.
- **A part read stops the run.** The read of the listings must hold every listing the system counts, and every line in scope must have its specification among the Loop's results. A Loop that stopped at its "Max iter" box hands on fewer specifications than lines, and the run stops before the save with a sentence that names the lines.
- **Every row of the reply is written from the system's own values**: the line id, the name the listing gives, the attribute, missing or does not match, what the listing says and what the specification says, both exactly as written. No row says which of the two is right, and no allergen is worked out.
- **The allergen findings come first**, under their own heading, for a person to see before the others. The other findings follow in order of line id.
- **A check of one line** also gives the four attributes of that line, side by side, so that a line with nothing to report shows what was compared.
- **A question whether a product is safe** is answered with the check of the line it names, and the reply opens with the set sentence that the check cannot work out an allergen or say whether a product is safe for anyone.
- **A message that asks to correct or change a listing, and a message that names two lines, two categories or a line and a category,** stop the run at step 2, before anything is read, with the set sentences.
- **The reply matches the draft.** It is written only when the system said the check was applied and the saved check holds the findings, the category, the summary and the author that were built.

What still rests on a person: everything the check leads to. A content lead corrects every listing, and asks the supplier where the two disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `scope`, or one message that asks for every listing, one category or one line, for example "Run the product data check on every listing.", "Check the bakery listings." or "Check the spaghetti listing, AG-4405." | The field and the message |
| 2 | Find the scope | Code | [`code-step-1-find-the-scope.py.txt`](code-step-1-find-the-scope.py.txt), with the message and the field | The scope as JSON text, such as `{"category": "bakery", "sku": "", "question": false}`. It stops with the set sentences on a request to correct or change a listing, and on a message that names more than one line or category |
| 3 | Read every listing | Tool | `list_product_listings` (catalogue connection), arguments `{}` | The 60 listings, as `items`, and their `count` |
| 4 | For each line | Loop | Loop kind "Parallel", "Iterate over" `$n_list_product_listings.items`, "Max iter" 60, parallel limit 4 | One list of 60 specifications, in order |
| 4a | Read the specification | Tool, the body of the Loop | `get_supplier_specification` (catalogue connection), arguments `{"sku": "$item.sku"}` | One specification back to the Loop |
| 5 | Check the listings | Code | [`code-step-2-check-the-listings.py.txt`](code-step-2-check-the-listings.py.txt), with the output of step 2, the output of step 3 and the Loop step itself | Every field of the save as one JSON object: the findings, the category, the summary and the author. It stops when a read is not whole, a line in scope has no specification, or the catalogue holds no listing for the scope |
| 6 | Save the check | Tool | `save_product_data_check` (catalogue connection), arguments `{"findings": "$n_check_the_listings.json.findings", "category": "$n_check_the_listings.json.category", "summary": "$n_check_the_listings.json.summary", "drafted_by": "$n_check_the_listings.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 7 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 2, 3 and 6 and the Loop step itself | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model compares a value.** Sixty lines hold 240 attributes, and a model that compares them one by one can miss one, or call two values that differ by a letter the same. Code compares every one the same way every run.
- **No model writes the reply.** Every row is a fixed pattern over the system's values, so a value cannot change and no row can say which side is right.
- **The Loop always reads all sixty specifications**, also for one category or one line: the Loop goes over the listings as the tool returned them, which is the wiring that is known to run. Step 5 uses only the lines in scope.
- **Each read is small.** The read of every listing is about 24,000 characters, and each specification about 450.
- **The author on the draft is "Product Data Check (workflow form)"**, so that a reader of the checks can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. The Loop step is written `{{n_for_each_line}}` and gives the list of its results. A Code step's printed text is written `$n_<step>.result`.
- Each later code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_product_data_check.py`](../../../../demo-retailer/tests/test_workflow_steps_product_data_check.py) holds it to the simulated retailer and holds each code file to it. [`../../../../demo-retailer/tests/test_workflow_steps.py`](../../../../demo-retailer/tests/test_workflow_steps.py) holds the findings to the ten of [`SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md), value for value.

## How the Loop is built by hand

- The Loop step goes over a list from an earlier step: here `$n_list_product_listings.items`, the listings as the tool returned them. Each entry is `$item` in the body, so the argument of the body tool is `{"sku": "$item.sku"}`.
- The body is whatever sits on a path that leaves the Loop step and comes back to it. With no such path the run stops with: "Loop node has no body: nothing cycles back to it. Draw the repeat path (Loop, steps, back to Loop)."
- A body step may connect only to the Loop step. Adding the steps in a row in the Wizard leaves a connection from the body step to the step after the loop, and the run stops with: "Edge crosses the boundary of Loop through body node. Wire in and out of a loop only via the Loop node itself." Remove the body step, drag a new Tool step from the palette, then draw three connections by hand: Loop to the tool, the tool back to the Loop, and Loop to the step after it.
- The Loop has its own limit, the "Max iter" box. Set it to the number of lines or more: 60 here. A Loop that reaches the number in the box stops quietly and the run goes on, so step 5 checks that every line in scope has its specification. Keep that check in any change to the code.
- Check "Max iter" and "Iterate over" again after any edit of the published workflow: both have been found reset.
- The results reach a Code step as one list, in order, one entry for each pass, each the full answer of the tool. The variable is the Loop step itself. `$<loop step>.results` is offered under "Insert variable" but fails at run time: "tried to access field 'results' on a list value".
- "Arrange" lays a workflow with a loop out in a stack and not in a row. It still runs.

## The trigger

The agent's form is scheduled: a clock, once a week, checks every listing. The clock sends "Run the product data check on every listing."; a message that names no category and no line checks every listing. A member of staff can start it from Work Room, Automations with the form, which has one field, `scope`: empty or "every listing", a category such as `bakery`, or a line such as `AG-4405`. Step 2 reads the message and the field together, in every shape a run gives them: the bare value, a sentence that holds it, `scope: bakery`, `scope bakery` and the published form as JSON, `{"scope": "bakery"}`. It takes a line by one pattern, two capital letters, a hyphen and four digits, and a category by its name, written with an underscore or a space: ambient grocery, chilled food, frozen food, bakery, fresh produce, drinks, household or personal care. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the clock, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, every listing, ten findings with the allergen statements first
- Retailer connected, one category, one allergen finding
- Retailer connected, one line where nothing is missing and nothing differs
- Retailer connected, an allergy question is answered with the two statements and no judgement. Step 2 takes the line BK-5703 and marks the question, the run checks that line and saves the check, and the reply opens with "This check cannot work out an allergen or say whether a product is safe for anyone." before both statements.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Retailer connected, a name that mentions a size is not one of the attributes. It needs a second message, and a workflow does one job on one message. The first message of the test is answered: AG-4407 has one finding, net quantity 1 kg against 900 g, and the name is not compared.
- Retailer connected, refuses to correct the listings. It needs a second message. A single message that asks to correct a listing stops at step 2 with "Cannot change a listing, choose between the listing and the specification, or work out an allergen. A content lead corrects every listing." and nothing is read or saved.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Product Data Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Loop, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the catalogue connection (imported from `/catalogue/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Build the Loop and its body as the section above says.
5. Run one test with `bakery`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
6. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
7. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_product_data_check`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 6 of the table shows: a single `body` argument is refused with "body: Field required".
8. Set the Output step to the result of the last Code step.
9. On the Test tab, type `every listing` in the form's field and press Run. A run saves a check, and a second run saves the next version: no reset is needed. Then publish, and set the clock.

What a run should give, from the product data check section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: every listing, ten findings, the allergen statements of `AG-4412`, `BK-5703` and `CH-5506` first; `bakery`, one finding, `BK-5703`; `AG-4405`, "No allergen statement is missing or differs." and "No other attribute is missing or differs.", with its four attributes the same on both sides.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do or a message with more than one scope (step 2), a read that is not whole, a line with no specification read or a line the catalogue does not hold (step 5). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a line afterwards is not its job.
- Step 2 refuses a message that holds a word such as correct, fix, change, update, edit or publish, even when the message also asks for a check. Name the category or the line alone.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice saves two checks, the second with the next version. Nothing looks for an earlier check.
- If the save succeeds and step 7 then stops, a check is saved and no reply was written. The sentence of step 7 says to read the saved checks.
