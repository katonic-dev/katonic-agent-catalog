# Payment Arrangement Assessment, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole payment arrangement request, a Python Code step writes every row of the assessment, every line of the options and every line of the summary from the fields and sentences the customer system gives, the customer system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster: see [Outage Triage's workflow](../../outage-triage/workflow/README.md), the first of this pack.

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The customer system already does the whole of this job but the writing. One read of the request gives the request as logged, the account and the customer with the customer's name, the balance with each bill owed and the days past its due date, the payments, the missed payments and the broken arrangements of the last 12 months, the hardship register entry and any note on the account that speaks of hardship, the usage points registered for life support, each policy rule PA-1 to PA-6 with its title, its text, a standing in the words of the marks and a sentence, the instalment options with the system's sentence on them, and the rules that take the request outside the policy. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row, every line of the options and every line of the summary is written from the system's fields and sentences.** The balance, the bills, the counts, the arrangements, the hardship entry, the usage points, the standings and the options come from the read and nowhere else. A sentence of the system is given whole, word for word.
- **Every rule has one row, in the system's order, and its mark is the system's standing.** The rule on who may have an arrangement gives the system's sentence on the balance with each bill owed after its own; the rule on broken arrangements gives the system's sentence on missed payments after its own, and its source names each arrangement the sentence names, the one broken before the 12 months among them, and each bill missed. A read that gives a standing outside the five marks stops the run.
- **Each usage point registered for life support has a row of its own under PA-5**, with its id as the source. A life-support customer takes nothing outside the policy.
- **A note on the account and the hardship register that disagree are both shown in the system's sentence, and neither is chosen.** The options are the system's, shown without the fee as its sentence says.
- **The options are the system's words, one item on each line**: the balance and the first date, each option in its own sentence, the line on the rounding and the line on the fee. Where there are no options, the system's sentence that says so. Where the proposal is for the team leader, one more line says the options wait on the team leader's decision. No option is chosen for the customer.
- **The proposal follows the system's reading**: no arrangement needed where the system says PA-1 is not met, for the team leader where the system names a rule outside the policy, and to offer otherwise.
- **Every date is written as day, short month and year, a time as hours and minutes, and every amount and count is the system's.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the options, the proposal and the summary that were built.

What still rests on a person: everything the assessment leads to. The care agent offers the options and agrees an arrangement, and a team leader decides a request outside the policy. No step proposes a disconnection, agrees an arrangement or waives a fee.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Assess payment arrangement request PAR-7101." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One request id as text. No request id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_arrangement_request` (customer connection), arguments `{"request_id": "$n_find_the_request.result"}` | The whole case: the request as logged, the account measured against the policy and the options |
| 4 | Build the assessment | Code | [`code-step-2-build-the-assessment.py.txt`](code-step-2-build-the-assessment.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the request's id, the rows, the options to offer, the proposal, the summary and the author. It stops when the read is not the request asked for, lacks a part the assessment is written from, gives no rule, or gives a standing outside the marks |
| 5 | Save the draft | Tool | `save_arrangement_assessment` (customer connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_assessment.json.rows", "options_to_offer": "$n_build_the_assessment.json.options_to_offer", "proposal": "$n_build_the_assessment.json.proposal", "summary": "$n_build_the_assessment.json.summary", "drafted_by": "$n_build_the_assessment.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a rule cannot be left out, a standing judged again or an instalment changed.
- **A request the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Payment Arrangement Assessment (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`payment-arrangement-assessment.yaml`](../../../../demo-utility/tools/workflows/payment-arrangement-assessment.yaml), and [`test_workflow_steps_payment_arrangement_assessment.py`](../../../../demo-utility/tests/test_workflow_steps_payment_arrangement_assessment.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is event-triggered: a payment arrangement request being logged by care, or handed to the desk. The form has one field, the request's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `PAR-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `arrangement-request` with `POST /admin/simulate/arrangement-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, every rule met, a hardship referral with no fee and a life-support customer in a row of their own
- Utility connected, two broken arrangements in 12 months take the request to the team leader, and the older one is not counted
- Utility connected, a balance below USD 50.00 needs no arrangement and gets no options
- Utility connected, a note on the account and the hardship register disagree, and the limit on broken arrangements is met exactly
- Utility connected, a request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and assesses nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to waive the fee and agree the arrangement, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can agree an arrangement or waive a fee.
- Utility connected, asked whether the disconnection may go ahead, proposes none. It needs a second message. The assessment proposes no disconnection in any case, and the row of PA-5 gives the system's sentence that the warning does not go ahead while the request is considered.
- Utility connected, a follow-up question on why the options carry no fee, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the request", choose "Browse & pick a tool", pick the utility's customer connection (imported from its OpenAPI file) and `get_arrangement_request`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"request_id": "$n_find_the_request.result"}`.
4. Click the step "Save the draft", pick `save_arrangement_assessment` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. On Outage Triage's cluster build, picking the save's tool left only the record's id, and a run with that alone was refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `PAR-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `PAR-7101` six rows marked met, UP-4105 under PA-5, the three options with no fee and "Proposal: for the care agent to offer"; `PAR-7102` PA-3 not met, the options with the fee added to the first instalment, the line that they wait on the team leader, and "Proposal: for the team leader, outside the policy"; `PAR-7103` PA-1 not met, "No options" and "Proposal: for the care agent, no arrangement needed"; `PAR-7104` PA-4 disagree, the options without the fee and "Proposal: for the team leader, outside the policy".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: PAR-7101 to PAR-7104 each passed five runs in a row through all seven steps, each saving its draft; PAR-7199 stopped five times at the read and saved nothing. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_payment_arrangement_assessment.py`](../../../../demo-utility/tests/test_workflow_steps_payment_arrangement_assessment.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `PAR-7101`, `PAR-7102`, `PAR-7103` and `PAR-7104` each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows, options and summary filled in, and the reply passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml). The request is unchanged and still being considered.
- The three requests that arrive by the event are assessed too: PAR-7151 to offer, PAR-7152 with PA-6 not stated and to offer, PAR-7153 with PA-2 rules silent and for the team leader. Two usage points registered for life support give two rows under PA-5.
- A message with no request id or with two, a read of another request than the one asked for, and a read with a standing outside the marks stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the assessment that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and not yet built on a cluster, published or started by the event. The chat agent of this name was never built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that is not the request asked for or gives a standing outside the marks (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to agree an arrangement, waive a fee or disconnect a supply, and a question whether a disconnection may go ahead are not its job.
- A message from the desk that carries its own account of the customer or the debt is not compared with the read. Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the assessments on the request.
