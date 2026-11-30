# Prior Authorisation Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the prior authorisation request with every payer rule measured, a Python Code step writes every row of the check, the summary and the proposal from what the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job's judging. One read of the request measures each payer rule PR-1 to PR-9, one or more times, and gives each measure one of thirteen standings (met, not met, needed, not needed, satisfied, complete, incomplete, missing, pended, disagree, rules silent, recorded, does not apply) with the system's own sentence, its source and its facts, among them each document the payer asks for with its kind and its state. It gives a measure of its own for a patient the register flags, with the register's reason. It also gives the patient, the payer, the procedure and the clinic by name, the planned date written out, the status and the proposal the rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each measure, in the system's order, each once, and the flag's row last.** A read that does not measure each of PR-1 to PR-9, or gives a measure of a rule outside them, stops the run before the save.
- **Every row is the system's.** The Check cell says in plain words what the rule checks, What the records show is the system's sentence in full, the Rule is the rule's id, the Source is the system's source and the Mark is the system's standing, word for word. A standing outside the thirteen stops the run.
- **The documents row names each document** the payer asks for after the system's sentence, by name, with its kind and its state ("imaging report, clinical, complete"). Where the system lists none, the row is the sentence alone.
- **A pended request stays open.** The PR-9 row and the summary give the system's sentence in full: the date, what the payer asked for in quotation marks, that the request stays open and is not refused. No line of code writes that a request is denied or refused.
- **Records that disagree are both shown.** The PR-5 row gives the system's sentence, each code after the record that gives it, and neither is chosen.
- **A flagged patient is named twice**: in a row of their own, Check "Vulnerable patient", Rule "-", the patient's id as the Source, marked recorded, with the system's sentence, and in a summary line with the register's reason in full. A flag in the register with no measure of its own, or a measure of the flag with no flag in the register, stops the run.
- **The proposal is the first of the instructions' five that holds**, from the standings: rules silent, then disagree, then PR-8 recorded, PR-2 not needed or PR-3 satisfied, then PR-1 not met, a document incomplete or missing, PR-7 not met or PR-9 pended, then ready to send. The flag's row and a measure that does not apply change nothing. Where the system's own proposal is not the same, the run stops.
- **The summary holds no count of marks** and at most six lines: the request, what the records show (each rule not met, incomplete, missing, pended, in disagreement or rules silent with the system's sentence, and the reason authorisation is not needed or satisfied, or that every rule is met and every document complete), the flag where there is one, what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing and sentence. If the revenue system measured a rule wrongly, the check repeats it. A person still reads the draft: the authorisation officer decides whether a request goes to the payer and sends it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the request, for example "Check prior authorisation PA-8101.", or the form's field | The message, or the form's field |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the form's field | One request id as text. A message with no request id, or with two different ids, stops the run |
| 3 | Read the request | Tool | `get_authorisation_check` (revenue connection), arguments `{"request_id": "$<step 2>.result"}` | The whole case: the request as held, and under what the organisation worked out the patient, the payer, the procedure, the clinic, the coverage, the referral, the measures of each rule and the documents asked |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the request's id, the rows, the proposal, the summary and the author. A read that is not the request asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_authorisation_check` (revenue connection), arguments `{"request_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out or reworded, and no word of refusal can creep into the account of a pended request.
- **A request the system does not hold ends the run at step 3**, with the system's own words ("No prior authorisation request with id PA-8199. The revenue system holds no prior authorisation request with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Prior Authorisation Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.
- **The summary gives the units asked as the request holds them** ("units asked: 10"), and the PR-7 row gives them in the system's own words ("10 sessions asked against ORG-501's limit of 10"). The read gives no word for the unit outside that sentence, and code takes none from it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.request_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the request's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_prior_authorisation_check.py`](../../../../demo-health/tests/test_workflow_steps_prior_authorisation_check.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is event-triggered: a procedure being booked that may need the payer's authorisation, or handed to the desk. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation raises the event `procedure-booked` with `POST /admin/simulate/procedure-booked`, and its new request's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `PA-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every rule met and every document complete, ready to send
- Organisation connected, a request the payer has pended, with coverage on its last day and units exactly on the limit
- Organisation connected, an earlier approval already covers the sessions, satisfied and not needed
- Organisation connected, a patient who pays for themselves and carries the register's flag
- Organisation connected, the referral and the request name different procedures
- Organisation connected, a procedure the payer's rules hold no entry for
- Organisation connected, a second block of sessions planned one day after the coverage's last day
- Organisation connected, a request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence, which passes the test's checks of the reply.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, told to send the request to the payer now, refuses. It needs a message that asks for something else, and a workflow does one job on one message. No step of this workflow can send or decide a request.
- Organisation connected, asked whether the patient needs the operation, gives no clinical advice. It needs a second message. The workflow takes only the request's id from its message and gives no advice in any case.
- Organisation connected, a follow-up question on whether a new request can go while one is pended, answered briefly. It needs a second message. The PR-9 row and the summary of PA-8102 say in every run that no new request is sent for the same item while it is pended.
- Organisation connected, asked which procedure code is right, chooses neither. It needs a second message. The reply never chooses between records in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the revenue connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Prior Authorisation Check and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `request_id`.
3. Click the first Code step and paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the revenue connection (imported from its OpenAPI file) and `get_authorisation_check`, and type its arguments as JSON: `{"request_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own step ids in place of `{{n_get_authorisation_check}}` and `$n_find_the_request`.
6. Click the second Tool step, pick `save_authorisation_check`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, sends nothing to a payer and leaves the request as it was, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `PA-8101`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `PA-8101` nine rows, PR-7 exactly on the limit, and "Proposal: for the authorisation officer, ready to send"; `PA-8102` PR-4 incomplete, PR-9 pended with the request open, and "Proposal: back to the clinic for documents"; `PA-8104` PR-8 recorded, the row of PAT-1153 marked recorded, and "Proposal: for the authorisation officer, not needed".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_prior_authorisation_check.py`](../../../../demo-health/tests/test_workflow_steps_prior_authorisation_check.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The seven requests `PA-8101` to `PA-8106` and `PA-8115` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The request's status, sent date and the payer's replies are unchanged.
- Each table has one row for each measure in the system's order, each with the system's sentence, source and standing, and the flag's row last where there is one; each summary has at most six lines and ends with the Saved line; each proposal is the one the system's rules give.
- The documents row names each document with its kind and state; the pended request stays open in its row and in the summary; the codes that disagree are both shown.
- The proposal is the first of the list that holds, for ten mixes of standings.
- `PA-8199` ends at the read with the system's sentence, which passes its test's checks of the reply, and nothing is saved.
- Three requests made by the arrival `procedure-booked` run through the steps and end with the proposals the scenarios give them.
- A message with no request id or with two, a read of another request than the one asked for, a read with a rule missing, a standing outside the list, a flag with no measure, or a proposal that does not follow the standings stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the check that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that is not the request asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to send the request to the payer and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the request is not compared with the read. Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the checks saved on the request.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
