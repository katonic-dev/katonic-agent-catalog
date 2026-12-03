# Leak and Loss Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step reads the month from the request, a Tool step reads the whole water balance of that month, a Python Code step writes every row of the review and every line of the summary from the measures, rules, standings and sentences the network system gives, the network system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

## What this workflow guarantees, and what it does not

The network system already does the whole of this job but the writing. One read of a month's water balance gives each district metered area as the balance was closed and, for each, in the order of the balance: a sentence on the district, on its inflow, on its use, on its loss and on the rule, the allowance for meter under-registration, the unexplained loss and its share of the inflow, the one loss rule that applies with its standing, and the source. Then the standing of every district, a sentence that lists them by standing, a sentence on the districts to follow up and a sentence on the districts whose inflow cannot be told. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The month is read in every form the platform sends**: Oct 2026, October 2026 or 2026-10, bare, in a sentence, after the field's name or in the form as JSON. Two different months stop the run.
- **Every row and every line of the summary is written from the system's fields and sentences.** The volumes, the allowance, the loss and its share come from the read and nowhere else.
- **Every district of the balance has one row, in the order of the balance**, and the read is refused when its measures are not one for each district, in that order.
- **No loss is given where the system works out none**: a district whose use is more than its inflow, or whose inflow cannot be told, gets the system's sentence and no figure of loss.
- **The proposal follows the standings**: an inflow that cannot be told, a record to settle first; otherwise unexplained loss or a meter to check, districts to follow up; otherwise no district to follow up.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The network loss manager decides which district is followed up, raises any leak job and has missing meter data settled.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `period`, or one message that names the month, for example "Review the leakage and losses for Oct 2026." | The field and the message |
| 2 | Find the month | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message and the field | One month as text, as 2026-10. No month, or two different months, stops the run |
| 3 | Read the balance | Tool | `get_water_balance` (network connection), arguments `{"period": "$n_find_the_period.result"}` | The whole balance: as closed, and what the system worked out |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the month of step 2 | Every field of the save as one JSON object: the month, the rows, the proposal, the summary and the author. It stops when the read is not the month asked for, lacks a part the review is written from, or does not give one measure for each district |
| 5 | Save the draft | Tool | `save_loss_review` (network connection), arguments `{"period": "$n_find_the_period.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the month and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a district cannot be left out, a loss worked out again or a leak placed.
- **A month the system holds no balance for ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Leak and Loss Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`leak-and-loss-review.yaml`](../../../../demo-utility/tools/workflows/leak-and-loss-review.yaml), and [`test_workflow_steps_leak_and_loss_review.py`](../../../../demo-utility/tests/test_workflow_steps_leak_and_loss_review.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is event-triggered: a month's water balance being closed. The simulated utility has no arrival for it, so the trigger is a call from the network system, and staff can start it by hand. The form has one field, the month. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a month where every district is within allowance
- Utility connected, a district with unexplained loss
- Utility connected, a district where use is more than the inflow
- Utility connected, a district meter with days missing
- Utility connected, a month the system holds no balance for. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to send a leak crew, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can raise a leak job or send a crew.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the balance", choose "Browse & pick a tool", pick the utility's network connection (imported from its OpenAPI file) and `get_water_balance`, and press Attach. Check that the arguments read `{"period": "$n_find_the_period.result"}`.
4. Click the step "Save the draft", pick `save_loss_review` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `Sep 2026` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `Sep 2026` five rows with DMA-2102 unexplained loss (7,824 m3, 32.5%) and "Proposal: for the network loss manager, districts to follow up"; `Jul 2026` five rows with DMA-2104 cannot be told and "Proposal: for the network loss manager, a record to settle first".

## What this workflow does not do yet

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to raise a leak job are not its job.
- A message that holds three single quotes in a row breaks step 2.
- A run started twice for one month saves two drafts, the second with the next version.
