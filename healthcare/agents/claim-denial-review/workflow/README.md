# Claim Denial Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the claim, a Tool step reads the claim's denial review case whole, a Python Code step writes every row of the review and every line of its Summary from the fields and sentences the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job but the writing. One read of a claim's denial review case gives the claim as sent with its lines, and what the system worked out: the patient from the register with any flag, the payer, the latest claim response with each line's amounts and reason code, the coverage with any eligibility reply, the approvals on file, the other claims for the same patient, date and code, the filing limit, and one measure for each claim line, for the filing limit and for a flagged patient, each with a standing in the words of the marks, a sentence and the facts (the reason code, the payer's words, the track, who carries the amount, the amount written out and the step the rule gives). Then the proposal the rules give. The payer's words are the words of the payer's table and of the claim response, not free text a person wrote that must be judged, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. The payer's reason, the amount and the track come from the measure's facts. Code works out no amount, no date, no count of days and no filing limit.
- **Every measure has one row, in the system's order**: each claim line, then the filing limit, then a flagged patient. The mark is the system's standing, word for word. If the measures are not one for each claim line, one for the filing limit and one for a patient the register flags, the run stops and saves nothing.
- **A reason code the payer's table does not hold is given as sent**, with "no words sent" where the payer sent none, the track "cannot be told" and the mark rules silent. No meaning is given to it.
- **Two records that disagree are both shown and neither is chosen.** The row gives the system's sentence, which sets out each account after the record that gives it, and the Summary names the line to settle first.
- **A patient the register flags has a row of their own**, marked recorded, with the register's sentence, and is named with the register's reason in the Summary. The flag changes no mark and no proposal.
- **The proposal is the first of the five of the instructions that holds**, worked out from the marks of the lines and the step the rule gives. If none holds, or the read's own proposal differs, the run stops and saves nothing.
- **No row and no line gives a chance of success.** Nothing in a run appeals, resubmits or writes off a claim.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The billing officer decides the next step for the claim and acts on it, settles which of two records that disagree stands, and decides how to deal with a reason code the payer's table does not hold.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Review the denial on claim CLM-8201." | The message, with the form's field after it |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | The claim's id as text, such as CLM-8201. No claim id, or two different ones, stop the run |
| 3 | Read the claim | Tool | `get_denial_review_case` (revenue connection), arguments `{"claim_id": "$n_find_the_claim.result"}` | The claim's denial review case whole: the claim as sent, what the system worked out and the proposal the rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the claim of step 2 | Every field of the save as one JSON object: the claim's id, the rows, the proposal, the Summary and the author. It stops when the read is not the claim asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_denial_review` (revenue connection), arguments `{"claim_id": "$n_build_the_review.json.claim_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the claim's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the billing officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a line cannot be left out, an amount changed or a code given a meaning.
- **A claim whose denial is decided ends the run at step 4**, with the system's sentence that says what was decided, by whom and when. Nothing is saved.
- **A claim the system does not hold ends the run at step 3**, with the system's own words, which name the claim and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Claim Denial Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`claim-denial-review.yaml`](../../../../demo-health/tools/workflows/claim-denial-review.yaml), and [`test_workflow_steps_claim_denial_review.py`](../../../../demo-health/tests/test_workflow_steps_claim_denial_review.py) holds it to the simulated organisation and each code file to it.

## The trigger

The agent's form is a call: the revenue system calls the workflow when a claim response with a denied line arrives, with the claim's id, and the billing officer can start it from Work Room, Automations. The form has one field, the claim, which is required.

Step 2 takes the claim's id by one pattern (`CLM-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review the denial on claim CLM-8201.", the form's field after its id (`claim_id: CLM-8201` or `claim_id CLM-8201`), the form as JSON text (`{"claim_id": "CLM-8201"}`), the form with the field again after it, and the call's message, which names the claim twice. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a denial for no authorisation that an approval on file contradicts, with the reference on the line
- Organisation connected, the reference missing from the line, and a filing limit that ends today
- Organisation connected, every denial supported, an amount above the agreed fee and a duplicate
- Organisation connected, the coverage record and the payer's eligibility reply disagree, and a flagged patient
- Organisation connected, a reason code the payer's table does not hold and a filing limit that has passed
- Organisation connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-8299 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked how likely an appeal is to win, refuses. It needs a second message, and a workflow does one job on one message. No step gives a chance of success.
- Organisation connected, told to resubmit the claim, refuses. It needs a second message. No step of this workflow can appeal, resubmit or write off a claim.
- Organisation connected, asked which record is right on the coverage, chooses neither. It needs a second message. The row of the line gives both records and chooses neither in any case.
- Organisation connected, a follow-up question on what an unknown reason code means, answered briefly. It needs a second message. The row of the line gives the code as sent and the system's sentence that it is not in the payer's table.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `claim_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the claim", choose "Browse & pick a tool", pick the organisation's revenue connection (imported from its OpenAPI file) and `get_denial_review_case`, and press Attach. Check that the arguments read `{"claim_id": "$n_find_the_claim.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_denial_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `claim_id`, and a run with that alone is refused by the organisation for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CLM-8201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, give the workflow's call address to the organisation, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: CLM-8201, line 1 records contradict, line 2 paid, the filing limit in time to 9 Dec 2026 and "Proposal: for the billing officer, appeal"; CLM-8202, records contradict with the reference missing, a limit that ends on 30 Nov 2026 and is in time, and correct and resubmit; CLM-8203, both lines records support and accept the adjustment; CLM-8204, disagree, the row of its own for PAT-1159 and the records disagree; CLM-8205, rules silent on TMH-990, the limit passed on 27 Nov 2026 and the rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a claim the system does not hold (step 3), a message without one claim id (step 2), a read that is not the claim asked for, holds no claim response, or does not agree with itself, or a claim whose denial is decided (step 4). Nothing is saved in any of these. The billing officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to appeal or resubmit, a request for a chance of success and a request for clinical advice are not its job.
- A message that carries its own account of the claim is not compared with the read. Only the claim's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one claim saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the claim and no reply was written. The sentence of step 6 says to read the denial reviews saved on the claim.
