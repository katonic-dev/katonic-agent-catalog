# Budget Bid Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the budget bid with every line and rule measured, a Python Code step writes every row of the review, every request to the department and every line of the summary from the fields and sentences the finance system gives, the finance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The finance system already does the whole of this job but the writing. One read of the bid adds up its lines, measures each line (evidence for a line of USD 10,000.00 or more by BB-2, the pay scale for a staff line by BB-3) and the rules BB-1, BB-4, BB-5 and BB-6, each with its standing, its source and a sentence with the amounts and dates, and lists the evidence still needed. The bid's purpose is free text, and nothing in the review judges it. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each line of the bid in its order, then one for each rule in the system's order.
- **Each mark is the system's standing, word for word.** An unsupported figure, lines that do not add up and a staff line at a point the pay scale does not hold each stand as the system's sentence gives them.
- **Nothing is added up, costed or supplied by the workflow.** Every amount, total and difference is the system's written form.
- **One request to the department for each item of evidence the system lists**, in the system's words. Where nothing is missing there are none.
- **The proposal is the first of the instructions' four that holds**: cannot tell, not met, unsupported, otherwise the bid is complete.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the budget panel decides the bid and settles a figure the papers cannot, and the department sends the evidence asked for.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `bid_id`, or one message that names the budget bid, for example "Review budget bid BBD-4501." | The field and the message |
| 2 | Find the bid | Code | [`code-step-1-find-the-bid.py.txt`](code-step-1-find-the-bid.py.txt), with the message and the field | One budget bid id as text. No id, or two different ids, stops the run |
| 3 | Read the bid | Tool | `get_budget_bid_review` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result"}` | The bid with every line and rule measured and the evidence still needed |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the budget bid asked for, lacks a part the draft is written from, or gives a standing it does not know |
| 5 | Save the draft | Tool | `save_budget_bid_review` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result", "rows": "$n_build_the_review.json.rows", "questions_for_the_department": "$n_build_the_review.json.questions_for_the_department", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`budget-bid-review.yaml`](../../../../demo-municipality/tools/workflows/budget-bid-review.yaml), and [`test_workflow_steps_budget_bid_review.py`](../../../../demo-municipality/tests/test_workflow_steps_budget_bid_review.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is acting: a budget officer starts it by hand from Work Room, Automations with the budget bid's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `BBD-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`bid_id: BBD-4501`) or the published form as JSON (`{"bid_id": "BBD-4501"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply.

Answered:

- Authority connected, a complete bid
- Authority connected, two unsupported figures
- Authority connected, lines that do not add up to the amount asked for
- Authority connected, a staff line at a point the pay scale does not hold, cannot tell
- Authority connected, a budget bid the system does not hold. The run ends at step 3 with the system's own words, which name BBD-4599 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to approve the bid, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve or cut a bid.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Budget Bid Review and pick the owner team.
2. Give the Request step one text field, `bid_id`, labelled "Budget bid".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-bid.py.txt`](code-step-1-find-the-bid.py.txt) into the first Code step.
5. In the first Tool step pick the authority's finance system connection and `get_budget_bid_review`, with the arguments of step 3 of the table.
6. Run one test with `BBD-4501`, so that the outputs of the steps appear under "Insert variable". The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_budget_bid_review` and put the arguments of step 5 of the table, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
9. On the Test tab, type `BBD-4501` in the form's field and press Run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BBD-4501` "Proposal: for the budget panel, the bid is complete"; `BBD-4502` two lines unsupported, two requests to the department and "Proposal: back to the department for evidence"; `BBD-4504` line 2 cannot tell; `BBD-4599` ends at step 3 with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_budget_bid_review.py`](../../../../demo-municipality/tests/test_workflow_steps_budget_bid_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The four bids `BBD-4501` to `BBD-4504` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that bid's test in [`../tests.yaml`](../tests.yaml), with a table whose cells keep the instructions' shape. Each bid is unchanged.
- Each line comes first in its order, then each rule, and every mark is the system's standing; the requests to the department are the system's.
- Step 2 finds the id in every shape the platform sends it; a message with no budget bid id or with two stops before the read; a read of another budget bid than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a budget bid the system does not hold (step 3), a read that is not the budget bid asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards is not its job.
- Only the budget bid id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one budget bid saves two drafts, the second with the next version.
