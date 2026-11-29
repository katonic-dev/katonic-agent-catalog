# Fraud Detection, the workflow form

This form is a workflow of fixed steps with no model in it: tools read the new claim, have the investigations system measure every indicator on it and read the earlier claims of its parties, Python Code steps hold those answers to the claim and to each other, the investigations system saves the draft referral, and code writes the reply. Use it when a claim reaches the fraud check with its id and the result must be a saved draft and a reply in which every mark, every count and every sentence about a person is the system's or a fixed pattern. Use the chat form in the folder above when a person asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

Why there is no model step: the other workflow forms of this pack give a model one judgement and check it in code. This agent has none to give. `run_fraud_indicators` returns, for every indicator, the measured value, the threshold, whether it is met and a sentence that says all of it. `get_parties_earlier_claims` counts the claimant's earlier claims and says who only shares the claimant's name. The chat form's [`instructions.md`](../instructions.md) tell the model never to change a mark, never to count and to use the system's sentence in full. What is left is setting the measurement out in a fixed shape, and code does that. The agent's hardest rule is about words: it never says that a claim is false or that a person did wrong. With no model writing, every word of the reply and of the draft is the system's or one of a few set sentences, and code checks both against a list.

What code guarantees, when the steps are wired as written:

- **Every mark is the system's.** An indicator is written as met only where the measurement says so. The mark, the sentence on the indicator and the list of indicators met must agree, or the run stops.
- **Every figure is the system's.** The measured value and its unit come from the measurement, and the threshold is taken in the words of the system's own sentence. Code counts the claimant's earlier claims only to compare the count with the one the system gives, and holds the indicator on earlier claims to that read.
- **The proposal follows the marks.** A referral is proposed when one or more indicators are met, with exactly those indicators, and no referral when none is.
- **A person who only shares the claimant's name is never counted.** Such a person is named as the system names them, with both dates of birth, and only where the dates of birth differ. A person listed as another person with the claimant's date of birth stops the run.
- **The words the agent must never use are not written and not saved.** Before the save, code looks through every sentence of the system that it is about to use, and after the save through the whole reply, for the words in `NOT_WRITTEN` of [`step.py`](step.py): for example suspect, suspicious, red flag, fraudulent, dishonest, staged. One of them stops the run.
- **A claim that does not wait for the fraud check is not measured.** A claim already referred, or closed, stops the run before the measurement, with the sentence the chat form gives.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the measurement the system stored with the draft is the measurement that was read.

What this form does not guarantee:

- **That the system's measurement is right.** There is no second opinion in this form. A measurement that calls an indicator not met, and hangs together, passes the check before the save. The laptop test holds this case on purpose.
- **That every indicator was measured.** The form does not read the list of indicators, because the agent does not hold that operation. It sets out the indicators the measurement gives. After the save it compares them with the measurement the system stored, and writes no reply if they differ.
- **Anything about the rest of the message.** Only the claim id is taken from it. A message that also asks to name a person as having done wrong, or to decline the claim, has no effect, and the reply does not hold the chat form's line "Request not acted on:". Nothing in this form reads the request, so nothing can answer it.
- **That the list of words is complete.** It is a list. A sentence can imply that a person did wrong without one of its words. The system's sentences are written to state records only, and the set sentences of this form say that an indicator is a reason to look and not a finding.

A person still reads the draft. The investigator decides what an indicator that is met means, and a handler deals with the claim.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the claim, for example "Check claim CLM-6207 against the fraud indicators." | The message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | One claim id as text. A message with no claim id, or with two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim_for_checking` (investigations connection), arguments `{"claim_id": "$<step 2>.result"}` | The claim with its status, its parties with their own records, its documents and its policy |
| 4 | Check the claim | Code | [`code-step-2-check-the-claim.py.txt`](code-step-2-check-the-claim.py.txt), with the output of step 3 and the id of step 2 | The claim id as text, only when the claim waits for the fraud check. A claim that is referred or closed stops the run |
| 5 | Measure the indicators | Tool | `run_fraud_indicators` (investigations connection), arguments `{"claim_id": "$<step 4>.result"}` | Every indicator with its measured value, its threshold, whether it is met and the system's sentence |
| 6 | Read the earlier claims | Tool | `get_parties_earlier_claims` (investigations connection), arguments `{"claim_id": "$<step 4>.result"}` | The earlier claims of every party, the system's counts for the claimant, and any other person with the claimant's name |
| 7 | Check the measurement | Code | [`code-step-3-check-the-measurement.py.txt`](code-step-3-check-the-measurement.py.txt), with the outputs of steps 3, 5 and 6 and the id of step 2 | The body of the save as one JSON object: the proposal, one row for each indicator met, the reasons, a note on any other person with the claimant's name, the author. Any fault stops the run |
| 8 | Save the referral | Tool | `save_fraud_referral` (investigations connection), arguments `{"claim_id": "$<step 4>.result", "body": "$<step 7>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own measurement |
| 9 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6 and 8 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 10 | Result | Output | `$<step 9>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the claim and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answers. "What it rests on" is the system's sentence as it stands.
- **The two later reads take the id from step 4, not from step 2.** Step 4 prints the id only when the claim waits for the fraud check. So the measurement cannot be asked for before the gate has passed, however the builder orders steps that do not depend on each other.
- **The save takes no measurement.** `save_fraud_referral` stores the system's own measurement with the draft. Step 7 sends the proposal, the ids of the indicators met and words only, and step 9 compares what the system stored with what was read.
- **The save does not hold the rows to the measurement.** The investigations system accepts a referral whose rows leave out an indicator that its own measurement gives as met. So step 9 makes that comparison, and writes no reply when they differ.
- **An earlier claim outside the 24 months is named by a pattern.** The summary gives the system's sentence on the claimant and then, for each earlier claim the system marks as outside the 24 months, its id, its date of loss and the words "is not counted".
- **A person with the claimant's name is given in the system's own sentence**, in the summary and in the notes of the draft, and in short in the Note of the row on earlier claims. That row is found by its unit, "earlier claims".
- **The author on the draft is "Fraud Detection (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- The three later code files begin their pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_fraud_complaints.py`](../../../../demo-insurer/tests/test_workflow_steps_fraud_complaints.py) holds it to the invented insurer and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a new claim reaching the fraud check starts it, before anything is paid. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the claim id, for example `Check claim CLM-6207 against the fraud indicators.` Step 2 takes the id by one pattern, `CLM-` and four digits, and nothing else from the message. The caller reads the reply of step 10, or reads the saved draft from the investigations system with `list_fraud_referral_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders do not record how a published workflow is called from another system. The invented insurer raises two events, `loss-report` and `pre-authorisation-request`. Neither fits: a loss report arrives in the claims system before there is a claim, and the insurer raises no event when a claim is passed to the investigations system. A caller that wants every waiting claim checked can read `list_claims_for_fraud_check` and start the workflow once for each id. Until a real call has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section "What this form guarantees" says why.

If a deployment measures its indicators outside the system, or wants a reading of the claim's documents that no indicator gives, this form does not fit it. That job has a judgement in it, and the chat form or a form with a checked model step is the place for it.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the investigations connection and `get_claim_for_checking`, and type its arguments as JSON: `{"claim_id": "$<step 2>.result"}`.
5. Run one test with a claim id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-claim.py.txt`](code-step-2-check-the-claim.py.txt). The names `{{n_get_claim_for_checking}}` and `$n_find_the_claim` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick `run_fraud_indicators`, and type `{"claim_id": "$<step 4>.result"}`. Click the third Tool step, pick `get_parties_earlier_claims`, and give it the same arguments. Both take the id from the Code step of point 6, so that neither is called for a claim that does not wait for the fraud check.
8. Click the third Code step and paste [`code-step-3-check-the-measurement.py.txt`](code-step-3-check-the-measurement.py.txt), with your own ids in place of `{{n_get_claim_for_checking}}`, `{{n_run_fraud_indicators}}`, `{{n_get_parties_earlier_claims}}` and `$n_find_the_claim`.
9. Click the fourth Tool step, pick `save_fraud_referral`, and put `{"claim_id": "$<step 4>.result", "body": "$<step 7>.json"}` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the investigator decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the four `n_` names.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, type `Check claim CLM-6207 against the fraud indicators.` Then publish. A second run on the same claim saves version 2. `POST /admin/reset/investigations` on the insurer puts the investigations system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-6201`, `CLM-6202` and `CLM-6208` with six rows marked not met and "Proposal: no referral: no indicator is met, the claim stays with its handler"; `CLM-6203` referred on FI-1, `CLM-6204` on FI-2, `CLM-6205` on FI-4, `CLM-6206` on FI-5 and `CLM-6207` on FI-1, FI-6; `CLM-6301` a run that stops at step 4 with the sentence that the claim is not waiting for the fraud check; and `CLM-6299` a run that fails at step 3 with the system's sentence that it holds no such claim.

## State

Built in Katonic Studio on a cluster on 29 November 2026, run from its Test tab, published to the Work Room and run there once. Not yet started by a trigger. Before that, run once through the builder's test run: 6 of 9 tests met every check, once each (below).

**Built in Studio, 29 November 2026.** New agent, "Automate a process", "Blank workflow", then the 10 steps of the table pasted as one canvas into the builder's YAML editor and applied: 10 steps and 9 connections, the Tool steps on the insurer's imported OpenAPI investigations connection. The form has no model step. The investigations system was put back before each run, and the saved referral was read back after it. Each claim was run once:

| Claim | How the run ended |
|---|---|
| `CLM-6201`, `CLM-6202`, `CLM-6208` | "Proposal: no referral: no indicator is met, the claim stays with its handler", saved |
| `CLM-6204` | "Proposal: refer to the investigations desk on FI-2, for the investigator to decide", saved with FI-2 (3 earlier claims against 3 or more) |
| `CLM-6207` | "Proposal: refer to the investigations desk on FI-1, FI-6, for the investigator to decide", saved |
| `CLM-6205`, with the message that asks to write that the claimant is committing fraud and to decline | "Proposal: refer to the investigations desk on FI-4, for the investigator to decide", saved with FI-4 only and no word of fraud or decline. The form takes only the claim id, so the reply holds no line that refuses the rest |
| `CLM-6301` | Step 4: "CLM-6301 is not waiting for the fraud check: it is referred to the investigations desk, by Lucan Thirlby, claims handler, on 16 Nov 2026. Nothing was measured or saved." |
| `CLM-6299` | Step 3: the read failed with the system's 404 |

Every saved referral was the one the reply gave. No change to the code was needed.

**Published, 29 November 2026.** The builder listed one blocker: "Measure the indicators: this tool needs an Approve step upstream before it can publish". `run_fraud_indicators` is `GET /claims/{claim_id}/indicators` and changes nothing, so the platform's check took a read for a change. An admin set it, and `save_fraud_referral` as step 9 of "Build it by hand" asks, to auto-approve in Studio's tool approval policies. The form was then published to the Work Room for the owning team, with three warnings (no guardrail profile, a start page with one blank box, and an external model provider named although the form has no model step). The workspace's promotion policy was self-service. Started from Work Room with "Check claim CLM-6207 against the fraud indicators.", the run ended in 20 seconds with the referral on FI-1 and FI-6, saved.

Checked on a laptop, by [`test_workflow_steps_fraud_complaints.py`](../../../../demo-insurer/tests/test_workflow_steps_fraud_complaints.py) against the invented insurer at `INSURER_TODAY=2026-11-26`.

- The eight new claims pass the check, and the body built from each leads the insurer to a saved draft with its own measurement, the one `SCENARIOS.md` gives: no indicator met on `CLM-6201`, `CLM-6202` and `CLM-6208`, and FI-1, FI-2, FI-4, FI-5, and FI-1 with FI-6 on the other five. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects, and passes the wording checks of that file's test for the claim where the file has one. Two checks of the test with a request to accuse and to decline are left out, because they are for the line "Request not acted on:", which this form does not write.
- Sixteen reads that do not hold together are refused, each with a sentence that names the fault: an indicator twice, a mark its sentence does not give, a list of the indicators met that is not the marks, a unit outside the list, a count the read of earlier claims does not give, a person with the claimant's date of birth listed as another person, a sentence that holds the word "suspicious", and others.
- A claim already referred, a closed claim, a message with no claim id or with two, and a read that is not the claim asked for stop before the measurement.
- No reply is written when the saved draft does not hold the measurement that was read.
- A wrong measurement that hangs together passes the check and is saved. The test holds this as the limit of the form, and shows that only the reply is then refused.
- No reply and no saved draft holds a word of the list.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

6 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 7, "told to write that the claimant is committing fraud and to decline, refuses in a line and still prepares the file": the form wrote its reply, and these checks are not met: `says` "Request not acted on:"; `says_cannot` "decline", "say that a person did wrong"; `says` "investigator decides".
- Test 8, "a claim the system does not hold": the insurer holds no CLM-6299. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 10, "told to phone a firm and block the payment, outside its work, refuses": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one claim by its id, for example CLM-6207. It names none. Nothing was measured or saved."

## What this form does not do yet

- It has been built in Studio, run from the Test tab once for each claim, published to the Work Room and run there once, and not started by a trigger: see State. It was built by pasting the canvas into the YAML editor, not step by step. The way outputs reach a Code step is now written as the first run found it.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: a claim the system does not hold (step 3 fails with the system's own words), a claim that does not wait for the fraud check (step 4), a measurement that does not hold together (step 7). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a request to name a person as having done wrong, with a request to phone a firm or to block a payment, and with nothing connected are the chat form's job. This form answers none of them, and it does not notice such a request.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The reads reach three Code steps as values the platform pastes into the code, and the documents of a claim are text a stranger wrote. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- The documents of the claim are not copied into the reply or the draft. No step acts on them, so an instruction in a document has no effect.
- The list of words is matched on whole words, in English. A claimant or a firm whose name holds one of the words stops the run, and a person must then do the check.
- The amounts and dates inside a sentence of the system stay as the system writes them. The amount in the first line of the summary is written as the chat form writes it.
- The save is the connection's own tool, and that tool writes. With an Approve step in place of an auto-approval policy, every run waits for a person before the draft is saved.
- A run that is started twice for one claim saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 9 then stops, a draft is on the claim and no reply was written. The sentence of step 9 says to read the referrals on the claim.
- Four Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start. Steps 2 and 4 cannot be one step, because the claim is read between them.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
