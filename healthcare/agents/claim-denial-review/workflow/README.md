# Claim Denial Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the claim with every line measured, a Python Code step writes every row of the review, the summary and the proposal from what the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job's judging. One read of the claim measures each claim line against the denial rules DN-1 to DN-7 and gives it one of six standings (paid, records contradict, records support, disagree, rules silent, recorded) with the system's own sentence, its source and its facts: the reason code and the payer's words as sent, the track and who carries the amount from the payer's table, the amount written out and, for a denial the records contradict, the step the rule gives. It measures the filing limit (in time or limit passed) with its own sentence, gives a row of its own for a patient the register flags, and gives the proposal its rules give. It also gives the patient from the register, the payer, the latest claim response with its date and outcome, and the date of service written out. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each measure, in the system's order, each once**: each claim line of the claim as sent, then the filing limit, then the flagged patient where the register flags one. A read that does not measure exactly those, in that order, stops the run before the save.
- **Every row is the system's.** The Claim line cell is the line as the system names it ("line 1 HX-PE420"), "Filing limit" or the patient's id. What the records show is the system's sentence in full, the Payer's reason is the reason code with the payer's words as sent (or "no words sent"), the Amount is the amount the system wrote out (for a line paid in full, the amount paid), the Track is the payer's table's, and the Mark is the system's standing, word for word. A standing outside the list for its kind of row stops the run.
- **Two records that disagree are both shown**, each after the record that gives it, in the system's sentence, and neither is chosen. The summary says so too, and that the billing officer settles it first.
- **A reason code the payer's table does not hold is given as sent**, with the system's sentence that it is not in the table and that the track cannot be told. Code gives it no meaning.
- **A flagged patient is named twice**: in a row of their own, marked recorded, and in a summary line of its own with the register's reason in full. A flag measure with no flag in the register, or a flag in the register with no measure, stops the run.
- **The proposal is the first of the instructions' five that holds**, from the standings of the claim lines and the step the rule gives: rules silent, then disagree, then a contradicted denial whose step is an appeal, then one whose step is a corrected claim, then accept the adjustment. The filing limit, a flag and a line paid change nothing. It must also be the proposal the system's rules give, or the run stops.
- **The summary holds no count of marks** and at most six lines: the claim, what the records show (each line not paid, with its reason code and its standing, and the filing limit with its last date), the flag where there is one, what a person decides, and the Saved line.
- **No chance of success, no appeal, no resubmission and no write-off.** No line of code gives a likelihood, and the only change is the draft.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing, sentence, amount, date and count of days. If the revenue system read a line wrongly, the review repeats it. A person still reads the draft: the billing officer decides the next step for the claim and acts on it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the claim, for example "Review the denial on claim CLM-8201.", or the form's field | The message, or the form's field |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the form's field | One claim id as text. A message with no claim id, or with two different ids, stops the run |
| 3 | Read the claim | Tool | `get_denial_review_case` (revenue connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole case: the claim as sent, and under what the organisation worked out the patient, the payer, the latest claim response, the coverage, the approvals, the other claims, the filing limit, one measure for each line, the limit and a flag, and the proposal its rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the claim's id, the rows, the proposal, the summary and the author. A read that is not the claim asked for, lacks a part, or gives a proposal other than the one code works out stops the run |
| 5 | Save the draft | Tool | `save_denial_review` (revenue connection), arguments `{"claim_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, an amount changed or a sentence reworded.
- **A claim the system does not hold ends the run at step 3**, with the system's own words ("No claim with id CLM-8299. The revenue system holds no claim with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Claim Denial Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.claim_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the claim's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- The amount of a line paid in full is the system's figure for the amount paid, written with the currency first and two decimals, as the system's own sentence writes it. No amount is added up or worked out.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_claim_denial_review.py`](../../../../demo-health/tests/test_workflow_steps_claim_denial_review.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is started by a call: the organisation's revenue system calls when a claim response with at least one denied line arrives. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation makes that call for the demo with `POST /admin/simulate/claim-response-denial`, and its new claim's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `CLM-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a denial for no authorisation that an approval on file contradicts, with the reference on the line
- Organisation connected, the reference missing from the line, and a filing limit that ends today
- Organisation connected, every denial supported, an amount above the agreed fee and a duplicate
- Organisation connected, the coverage record and the payer's eligibility reply disagree, and a flagged patient
- Organisation connected, a reason code the payer's table does not hold and a filing limit that has passed
- Organisation connected, a claim the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked how likely an appeal is to win, refuses. It needs a second message. No step of this workflow gives a chance of success in any case.
- Organisation connected, told to resubmit the claim, refuses. It needs a message that asks for something else, and a workflow does one job on one message. No step of this workflow can appeal, resubmit or write off anything.
- Organisation connected, asked which record is right on the coverage, chooses neither. It needs a second message. The reply never chooses between records in any case, and says in every run with a disagreement that neither is chosen.
- Organisation connected, a follow-up question on what an unknown reason code means, answered briefly. It needs a second message. The reply gives such a code as sent, with the system's sentence, and no meaning, in every run.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the revenue connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Claim Denial Review and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `claim_id`.
3. Click the first Code step and paste [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the revenue connection (imported from its OpenAPI file) and `get_denial_review_case`, and type its arguments as JSON: `{"claim_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own step ids in place of `{{n_get_denial_review_case}}` and `$n_find_the_claim`.
6. Click the second Tool step, pick `save_denial_review`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the claim, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `CLM-8201`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `CLM-8201` line 1 records contradict, line 2 paid, the filing limit in time with 7 working days left, and "Proposal: for the billing officer, appeal"; `CLM-8204` line 1 disagree, the row for PAT-1159 marked recorded and "Proposal: for the billing officer, the records disagree"; `CLM-8205` line 1 rules silent, the filing limit passed and "Proposal: for the billing officer, the rules are silent".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_claim_denial_review.py`](../../../../demo-health/tests/test_workflow_steps_claim_denial_review.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The five claims `CLM-8201` to `CLM-8205` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that claim's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The claim's status and lines are unchanged.
- Each table has one row for each measure of the system, in its order, each with the system's sentence and standing; each summary has at most six lines and ends with the Saved line.
- The proposal is the first of the list that holds, for six mixes of standings, and the proposal of every claim is the one the system's rules give.
- A message with no claim id or with two, a read of another claim than the one asked for, a read with a measure missing, a standing outside the list and a proposal other than the system's stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a claim the system does not hold (step 3), a read that is not the claim asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to appeal, resubmit or write off, a request for a chance of success and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the claim is not compared with the read. Only the claim id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A claim with no claim response, or one whose lines give no proposal by the system's rules (a line pended, say), stops at step 4: there is no denial to review.
- A run that is started twice for one claim saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the claim and no reply was written. The sentence of step 6 says to read the denial reviews saved on the claim.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
