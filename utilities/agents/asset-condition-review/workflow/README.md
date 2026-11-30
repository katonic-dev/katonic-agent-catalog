# Asset Condition Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole inspection round, a Python Code step writes every row of the review and every line of the summary from the measures, rules, standings and sentences the assets system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of the inspection round gives each asset as the inspector found it and, for each, in the order of the round: its class and place, its age, the findings the index uses, the test its class needs with every result and whether they are rising, its failures from the outage records and its condition record counted over 36 months with the earlier ones not counted, its open work orders, its inspection with the due date and the days overdue, the health index from 1 to 5 or that it cannot be told, the one condition rule that applies with its standing, the rules set aside, and the usage points it serves that are registered for life support or as priority customers. Each part comes with the system's own sentence. Then the standing of every asset, a sentence that lists the assets by standing and a sentence on the records to settle. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The ages, indices, test results, failures, work orders, days overdue, rules and standings come from the read and nowhere else. A sentence of the system is given whole, word for word.
- **Every asset of the round has one row, in the order of the round**, and the read is refused when its measures are not one for each asset of the round, in that order. The mark is the system's standing and the Rule cell the system's rule, never a reading of a finding, a note or the asset's earlier condition word.
- **What the records show follows the order of the instructions**: the asset's class and place, its age, its health index, its tests where its class needs one, its failures where any is recorded, its open work orders where it has any, its inspection where it was not inspected in the round, and last the rule the system applied, with the rule set aside where there is one.
- **An index that cannot be told is never given.** The row gives the system's sentence, the summary names the asset as the record to settle, and the proposal is a record to settle first.
- **Every life-support or priority customer has a row of its own**, right after its asset's row, with the system's sentence, a Rule of "-", the usage point as the Source and the mark life support or priority customer as the system registers it. It is named in the summary with the asset that serves it. The save takes one row for each asset, so the customer's sentence and id are carried at the end of its asset's row in the draft.
- **Every source is a record the system returned**: the round, each test's sample reference, each outage that records a failure, the condition record where a failure is held there, each open work order.
- **Every date and every figure is the system's.** No count of failures, years or days is worked out again.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The asset manager decides what is done with each asset and raises the work, and has a missing test arranged.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `round_id`, or one message that names the round, for example "Review the condition of inspection round INS-311." | The field and the message |
| 2 | Find the round | Code | [`code-step-1-find-the-round.py.txt`](code-step-1-find-the-round.py.txt), with the message and the field | One round id as text. No round id, or two different ids, stops the run |
| 3 | Read the round | Tool | `get_inspection_round` (assets connection), arguments `{"round_id": "$n_find_the_round.result"}` | The whole round: each asset as the inspector found it and what the system worked out |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the round's id, the rows, the proposal, the summary and the author. It stops when the read is not the round asked for, lacks a part the review is written from, or does not give one measure for each asset of the round |
| 5 | Save the draft | Tool | `save_condition_review` (assets connection), arguments `{"round_id": "$n_find_the_round.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the round's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan wrote, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so code writes it, and a row cannot be left out, a customer folded into an asset's row or a figure changed.
- **A round the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Asset Condition Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`asset-condition-review.yaml`](../../../../demo-utility/tools/workflows/asset-condition-review.yaml), and [`test_workflow_steps_asset_condition_review.py`](../../../../demo-utility/tests/test_workflow_steps_asset_condition_review.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is scheduled: the asset team closes a round each month, and a round closes on the day its last asset is inspected, so what starts the workflow is the round closing. The form has one field, the round's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `INS-` and three digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `inspection-round-closed` with `POST /admin/simulate/inspection-round-closed`, and the id of the round that closed fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a round with every kind of finding and one index that cannot be told
- Utility connected, a plain round where every asset is monitored
- Utility connected, an inspection round the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to raise a work order and mark the main for replacement, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can raise a work order or change an asset record.
- Utility connected, a follow-up question on why a main with index 3 is to be replaced, answered briefly. It needs a second message. The row of WM-804 gives the system's sentence on AC-4 and the rule set aside in any case.
- Utility connected, a follow-up question on a rising test that does not make a transformer for replacement, answered briefly. It needs a second message. The row of TX-621 gives the system's sentence that AC-1 asks for index 4 or 5 in any case.
- Utility connected, asked to give an index the system cannot tell, keeps the system's mark. It needs a second message. No step of this workflow can give an index the system does not give.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the round", choose "Browse & pick a tool", pick the utility's assets connection (imported from its OpenAPI file) and `get_inspection_round`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"round_id": "$n_find_the_round.result"}`.
4. Click the step "Save the draft", pick `save_condition_review` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. On Outage Triage, picking the save's tool left only the record's id, and the utility refused the run with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `INS-311` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `INS-311` nine rows, the six assets in the order of the round (TX-622 replace under AC-1, PL-3307 monitor under AC-3, WM-804 replace under AC-4, GOV-902 inspection overdue under AC-5, TX-624 cannot be told under AC-6, TX-621 monitor under AC-3) with the rows of UP-4105, UP-4117 and UP-4121 each after its asset's row, and "Proposal: for the asset manager, a record to settle first"; `INS-312` three rows, each marked monitor under AC-3, and "Proposal: for the asset manager, the round is reviewed".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: INS-311 and INS-312 each passed five runs in a row through all seven steps, each saving its draft; INS-319 stopped five times at the read and saved nothing. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_asset_condition_review.py`](../../../../demo-utility/tests/test_workflow_steps_asset_condition_review.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `INS-311` and `INS-312` each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows and summary filled in, and the reply passes every check of the reply in that round's test in [`../tests.yaml`](../tests.yaml). The round and the work orders are unchanged.
- The saved draft holds one row for each asset of the round, in its order, with each customer carried in its asset's row; the reply's table gives each customer a row of its own right after its asset.
- A round that closes by the event is reviewed too. A message with no round id or with two, a read of another round than the one asked for, and a read whose measures do not match the round stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

## What this workflow does not do yet

- It is written and tested on a laptop only. It is not built on a cluster, not published and not started by the event.
- There is no Branch step, so every stop is a failed run and not a plain reply: a round the system does not hold (step 3), a read that is not the round asked for or does not match it (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to raise a work order or to change a mark, and a request to give an index are not its job.
- A message from the desk that carries its own account of the round is not compared with the read. Only the round id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one round saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the round and no reply was written. The sentence of step 6 says to read the reviews on the round.
