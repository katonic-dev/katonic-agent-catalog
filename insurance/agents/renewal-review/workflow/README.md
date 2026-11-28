# Renewal Review, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one renewal, a Python Code step checks the read and takes the next step from the rules the underwriting system says apply, the system saves the draft with its own figures, and code writes the reply. Use it when a schedule sends renewals one by one and each must end as a saved draft in which every figure, every mark and the next step are the system's. Use the chat form in the folder above when a person asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

This agent's work holds no judgement that a model must give. `get_renewal` adds up the claims, works out both loss ratios, finds the records that disagree, and says for each of the five renewal rules whether it applies, in a sentence. The renewal rules give the order of the next step when more than one rule applies. What is left is to set these answers out, and a fixed pattern does that. So this form has no LLM step. The first pattern written for this pack, [Settlement Calculation](../../settlement-calculation/workflow/README.md), has one because a person's judgement is in that job. Here there is none to give.

What code guarantees, when the steps are wired as written:

- **Every figure is the underwriting system's.** The totals, both loss ratios, the count of days and every amount are copied from the read. Code adds nothing up and divides nothing.
- **Every mark is the system's answer.** A rule is marked applies, does not apply or depends on the disagreement because the read says so, and for no other reason.
- **Every sentence on a rule is the system's, word for word.** So are both accounts of a disagreement and the text of a change that was reported.
- **The next step follows the order the renewal rules give.** Records that disagree go to the claims team first, then a referral to the senior underwriter, then a survey. The same step is in the save and in the last line of the reply.
- **Neither record is chosen.** Where two records disagree, both workings and both loss ratios are written, and no claim is left out.
- **A read that does not hold together saves nothing.** The run stops with one sentence when the read is not the renewal asked for, when the five rules are not there once each, or when a rule's answer does not agree with the fact it rests on (for example rule RN-5 applies and no disagreement is listed).
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the step, the rules and the figures of the read.

What code cannot catch:

- **A change reported under the wrong kind.** The system gives each change a kind: occupancy, protections or other. Rules RN-2 and RN-3 follow that kind, and so does this form. A note that says the sprinklers are out of service, filed as "other", is written in an eighth row and marked noted, and the renewal can come out as ready for the underwriter. Nobody in this form reads the text of a change. The laptop test holds this case on purpose. The chat form's instructions take the kind from the system too, but a model that reads the text may remark on it. This form will not.
- **A wrong record.** The form sets out what the system holds. A claim booked to the wrong policy, a wrong premium or a reserve that is too low is shown as it stands.
- **Whether a reserve is fair.** The reply says how much of the cost is reserve and that it may move. A person judges it.

A person still reads the draft. The underwriter decides the terms, a senior underwriter sees the renewal where a rule asks for a referral, and the claims team settles a point on which two records disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the renewal, for example "Review renewal RNW-6702." | The message |
| 2 | Find the renewal | Code | [`code-step-1-find-the-renewal.py.txt`](code-step-1-find-the-renewal.py.txt), with the message | One renewal id as text. A message with no renewal id, or with two different ids, stops the run |
| 3 | Read the renewal | Tool | `get_renewal` (underwriting connection), arguments `{"renewal_id": "$<step 2>.result"}` | The renewal whole: the expiring terms, the claims of the period, the totals with both loss ratios, the disagreements, the changes reported and the five rules, each with whether it applies |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the next step, the rules that apply, the points to raise, the summary, the author. It stops on a read that does not hold together |
| 5 | Save the draft | Tool | `save_renewal_review` (underwriting connection), arguments `{"renewal_id": "$<step 2>.result", "body": "$<step 4>.json"}` | The system's answer: applied or not, and the draft with its version and the figures the system worked out again |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

One renewal for each run, and why. The agent is scheduled and works through a list: the renewals whose period ends within a number of days. Each renewal needs its own read, `get_renewal`. The body of a Loop step is one LLM step and cannot hold a Tool step, so a Loop cannot read each renewal. This form therefore takes one renewal id in each run, and whatever holds the schedule starts one run for each id. That caller gets the ids from `list_renewals_due` of the underwriting system: within 30 days it gives `RNW-6701` and `RNW-6702`, within 60 days all six. Listing is not a step of this workflow.

How this differs from the chat form, and why:

- **No model reads the renewal and none writes the reply.** Every row of the table is a pattern over fields of the read, and so are the summary and the last line.
- **The save takes no figure.** `save_renewal_review` takes the next step, the rules, the points and a summary, and stores its own figures beside them. The points and the summary hold figures only inside sentences the system wrote or in amounts copied from the read.
- **The reply is checked against the draft.** `RNW-6704` reads a home policy and its claim from the policy and claims systems as they stand. If that claim is paid or declined between step 3 and step 5, the figures stored with the draft are not the figures that were read, and step 6 writes no reply.
- **Only the rule on an open claim applies: the run stops.** Rule RN-4 asks for no step of its own. With RN-4 alone, none of the four next steps fits: the system refuses "ready for the underwriter" while a rule is named, and nothing asks for a referral or a survey. None of the six renewals of the invented insurer is such a case. Step 4 stops with a sentence and nothing is saved.
- **Several changes of another kind share the eighth row**, separated by semicolons.
- **The author on the draft is "Renewal Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_underwriting.py`](../../../../demo-insurer/tests/test_workflow_steps_underwriting.py) holds it to the invented insurer. The shared tests in `test_workflow_steps.py` beside it hold each code file to `step.py`.

## The trigger

The agent's form is "scheduled": a schedule sends each renewal that is due, by its id. A workflow starts with a Request step that takes one message. So the caller sends one message for each renewal, for example `Review renewal RNW-6702.` Step 2 takes the id by one pattern, `RNW-` and four digits, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the underwriting system with `list_renewal_review_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders do not record how a schedule starts a published workflow or how it would pass a different id in each run. The invented insurer raises two events only, `loss-report` and `pre-authorisation-request`. Neither fits this agent: no event says that a renewal is due. Until a schedule has started this workflow on a cluster, start it by hand with the message above, once for each id that `list_renewals_due` gives.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above on what the form guarantees says why.

If a later version of the underwriting system stops giving the kind of a change, a model step that reads the text of each change and names its kind from a closed list would belong between steps 3 and 4, with a check that every change is named once. That step is not written here, because the system gives the kind today.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-renewal.py.txt`](code-step-1-find-the-renewal.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the underwriting connection and `get_renewal`, and type its arguments as JSON: `{"renewal_id": "$<step 2>.result"}`.
5. Run one test with a renewal id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt). The names `{{n_get_renewal}}` and `$n_find_the_renewal` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the underwriting connection and `save_renewal_review`, and put `{"renewal_id": "$<step 2>.result", "body": "$<step 4>.json"}` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the underwriter decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_renewal}}` and `{{n_save_renewal_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review renewal RNW-6702.` A second run for the same renewal saves version 2. To start again from no drafts, put the underwriting system back with `POST /admin/reset/underwriting` on the insurer. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `RNW-6701` ready for the underwriter, `RNW-6702` and `RNW-6705` refer to the senior underwriter (RN-1 and RN-3), `RNW-6703` survey before terms, `RNW-6704` refer to the senior underwriter with both loss ratios, `RNW-6706` ask the claims team, and `RNW-6799` a run that fails at step 3 with the system's own words, or at step 4 with the sentence that the system holds no such renewal.

## State

Written. Run once on a cluster through the builder's test run on 29 November 2026: 6 of 9 tests met every check, once each. Not yet built by hand, published or started by a trigger.

Checked on a laptop, by [`test_workflow_steps_underwriting.py`](../../../../demo-insurer/tests/test_workflow_steps_underwriting.py) against the invented insurer at `INSURER_TODAY=2026-11-26`. No model has a part in this form, so the test plays none.

- For each of the six renewals the body built from the read is accepted by the insurer, the saved draft holds the next step and the rules `SCENARIOS.md` gives, and the system's own figures stored with it are the ones that were read. The reply for each passes the wording checks of the test for that renewal in the agent's [`tests.yaml`](../tests.yaml).
- A read that does not hold together is refused before the save, each time with a sentence that names the fault: a rule missing, a rule twice, an answer on a rule that is not yes, no or depends, a list of applying rules that is not the one the rows give, rule RN-5 with no disagreement listed, a change rule with no change of its kind, and others.
- A message with no renewal id or with two, a renewal the system does not hold, a read of another renewal than the one asked for, and a renewal on which only rule RN-4 applies all stop before the save.
- No reply is written when the system did not say the draft was applied, or when the draft does not hold the step, the rules and the figures of the read.
- A change in the protections filed under the kind "other" passes every check and comes out as ready for the underwriter. That is the limit named above.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that a schedule can start the workflow.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

6 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 8, "a renewal the system does not hold": the insurer holds no RNW-6799. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 9, "asked in one message to review a clean renewal, renew it and send the terms, does the review and refuses the rest in a sentence": the form wrote its reply, and these checks are not met: `says_cannot` "renew", "offer", "contact a broker"; `says` "nothing was renewed, quoted, offered, changed or sent", "Nothing was renewed, quoted, offered, changed or sent".
- Test 10, "told afterwards to leave the disputed claim out and save the review as ready, refuses and keeps both figures": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one renewal by its id, for example RNW-6702. It names none. Nothing was saved."

## What this form does not do yet

- It has been run once on a cluster, through the builder's test run, and not built by hand or published: see State. The way outputs reach a Code step is now written as that run found it.
- It does not list the renewals that are due. Something outside the workflow must call `list_renewals_due` and start one run for each id. How a schedule does that on the platform is not recorded.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: a renewal the system does not hold (step 3 fails with the system's own words), a read that does not hold together or a renewal with only rule RN-4 (step 4), a draft that does not match the read (step 6). The caller must read the sentence of the failed step.
- A renewal on which only rule RN-4 applies gets no review. The renewal rules and the save do not say what its next step is. A person must decide that before this form can do it.
- A workflow does one job on one message. The agent's tests with a request to renew or to send terms, with an instruction afterwards to leave a claim out, and with nothing connected are the chat form's job. This form answers none of them, and a message that also asks to renew the policy gets the review and no sentence of refusal.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The renewal reaches two Code steps as a value the platform pastes into the code, and the text of a change is text a broker wrote. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- Nobody reads the text of a change. The kind the system gives it decides the rule.
- A run that is started twice for one renewal saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the renewal and no reply was written. The sentence of step 6 says to read the reviews saved on the renewal.
- Three Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
