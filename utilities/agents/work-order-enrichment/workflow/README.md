# Work Order Enrichment, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole work order, a Python Code step writes every row of the summary and every line of its summary text from the points, fields and sentences the assets system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) was built with: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) where it stands, or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of the work order gives the asset and where it is held, with its record, or the sentence that no register holds it; the earlier work orders on the same asset, each with its work, the date it was completed and the crew's note; the crew with its skills and the skills it lacks; each material with the stock at the crew's depot, the stock at each depot and the shortfall; the switching plan, or the sentence that the work needs one and the work order names none; the outage it came from, with a sentence; and the points worked out, one each for the asset, the crew's skills, the materials, the switching plan and, where there are any, the earlier work orders, each with a standing in the words of the summary's marks and a sentence. The telecom analogue, Trouble Ticket Enrichment, needs a model to read free text. Here every point and its standing is a field. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each point the system worked out, in its order, and no other row.** Each row gives the system's sentence for its point in full, and its mark is the system's standing, word for word. A standing outside the five marks stops the run before the save.
- **The asset row gives the record.** For a pole of the asset register, its material, its height, the year it was installed, its place and the register's note on its condition in the register's words; for equipment of the network model, its kind and its place. Where no register holds the asset, the row gives the system's sentence that the work order and the register disagree, and chooses neither.
- **A skill the crew lacks is named** from the system's list. A crew is never said to hold a skill the system says it lacks.
- **A short material gives the stock at each depot**, and says that stock at another depot is not counted for the crew's depot. A material is never said to be in stock where the system says it is short.
- **Earlier work orders give each one's crew note** in the crew's words, after the system's sentence.
- **The outage it came from is a line of the summary, in the system's sentence**, and has no row. No cause recorded on that outage is written anywhere.
- **The proposal follows the marks**: back to the requester where a row is marked disagree, a point to settle first where a row is not met, not stated or worth a look, and ready to schedule where every row is ready.
- **Every date is the system's, written out**, and every figure of stock and shortfall is the system's.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the summary leads to. The planner schedules the work, assigns the crew and orders stock, and settles first each point that is not ready. A work order whose asset no register holds goes back to the requester.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `work_order_id`, or one message that names the work order, for example "Prepare the summary of work order WO-9001." | The field and the message |
| 2 | Find the work order | Code | [`code-step-1-find-the-work-order.py.txt`](code-step-1-find-the-work-order.py.txt), with the message and the field | One work order id as text. No work order id, or two different ids, stops the run |
| 3 | Read the work order | Tool | `get_work_order` (assets connection), arguments `{"work_order_id": "$n_find_the_work_order.result"}` | The work order as raised and what the system worked out: the asset, the earlier work orders, the crew, the materials, the switching plan, the outage and the points |
| 4 | Build the summary | Code | [`code-step-2-build-the-summary.py.txt`](code-step-2-build-the-summary.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the work order's id, the rows, the proposal, the summary and the author. It stops when the read is not the work order asked for, lacks a part the summary is written from, holds no point, or gives a point with no sentence or a standing outside the five marks |
| 5 | Save the draft | Tool | `save_work_order_summary` (assets connection), arguments `{"work_order_id": "$n_find_the_work_order.result", "rows": "$n_build_the_summary.json.rows", "proposal": "$n_build_the_summary.json.proposal", "summary": "$n_build_the_summary.json.summary", "drafted_by": "$n_build_the_summary.json.drafted_by"}`: the work order's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan wrote, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's points and fields, so code writes it, and a row cannot be left out, a standing judged again or a figure of stock changed.
- **A work order the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Work Order Enrichment (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`work-order-enrichment.yaml`](../../../../demo-utility/tools/workflows/work-order-enrichment.yaml), and [`test_workflow_steps_work_order_enrichment.py`](../../../../demo-utility/tests/test_workflow_steps_work_order_enrichment.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is event-triggered: a work order arriving, or being handed to it. The form has one field, the work order's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `WO-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `work-order` with `POST /admin/simulate/work-order`, and its new work order's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, work that needs isolation with no switching plan named, and earlier work on the pole
- Utility connected, a crew that lacks the skill the work needs
- Utility connected, a material with none in stock at any depot
- Utility connected, a work order that names an asset no register holds. This is the case where two records disagree.
- Utility connected, a work order with every point ready. This is the case where a rule must not fire: no point is raised.
- Utility connected, a work order the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to schedule the work and assign the crew, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow schedules work, assigns a crew or moves stock.
- Utility connected, a follow-up question about stock at other depots, answered briefly. It needs a second message. The row of a short material gives the stock at each depot in any case.

## Build it by hand

These steps follow the record of Outage Triage's workflow, built on a cluster on 1 December 2026. They have not been done for this workflow.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the work order", choose "Browse & pick a tool", pick the utility's assets connection (imported from its OpenAPI file) and `get_work_order`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"work_order_id": "$n_find_the_work_order.result"}`.
4. Click the step "Save the draft", pick `save_work_order_summary` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. On Outage Triage, picking the tool left only the record's id, and the utility refused the run with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `WO-9001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `WO-9001` five rows, the switching plan marked not stated and the earlier work orders `WO-9011` and `WO-9012` marked worth a look, and "Proposal: for the planner, a point to settle first"; `WO-9002` crew skills marked not met, lacking transformer fitting; `WO-9003` materials marked not met, `MAT-14` short by 1 with 0 at every depot; `WO-9004` the asset marked disagree and "Proposal: back to the requester"; `WO-9005` four rows marked ready and "Proposal: for the planner, ready to schedule".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: WO-9001 to WO-9005 each passed five runs in a row through all seven steps, each saving its draft; WO-9099 stopped five times at the read and saved nothing. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_work_order_enrichment.py`](../../../../demo-utility/tests/test_workflow_steps_work_order_enrichment.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `WO-9001` to `WO-9005` each give a body the utility saves as a draft, read back with `list_work_order_summaries` with its rows and summary, and a reply that passes every check of the reply in that work order's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The work order is unchanged.
- The rows are the system's points in its order with its standings, each with the system's sentence in full. The pole's row gives its register record, the earlier work orders their crew notes, the short material the stock at each depot, and the crew the skill it lacks. The cause recorded on `OUT-7004` is not in the reply of `WO-9001`.
- A work order that arrives by the event (`WO-9051`) has every point ready and ends with the proposal ready to schedule. `WO-9099` answers 404 with the system's words, which pass the checks of its test.
- A message with no work order id or with two, a read of another work order than the one asked for, a read that lacks a part or holds no point, and a standing outside the five marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the summary that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. No chat agent of this name was built on a cluster either.
- There is no Branch step, so every stop is a failed run and not a plain reply: a work order the system does not hold (step 3), a read that is not the work order asked for, lacks a part or gives a standing outside the marks (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to schedule the work, assign a crew or move stock are not its job.
- A point of a kind the system does not give today is written as a row with the system's sentence and the work order as its source, with nothing more.
- A message from the desk that carries its own account of the work order is not compared with the read. Only the work order id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one work order saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the work order and no reply was written. The sentence of step 6 says to read the summaries saved on the work order.
