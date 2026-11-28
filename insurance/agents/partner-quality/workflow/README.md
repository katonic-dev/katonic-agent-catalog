# Partner Quality, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one partner with its contract, the figures of the period, its credentials and the system's measure, a Python Code step checks that read against itself and builds the review, the reinsurance and partners system saves it as a draft, and code writes the reply. One run reviews one partner. Use it when a schedule sends the partners one by one and the result must be a saved review in which every result, figure and sentence is the system's. Use the chat form in the folder above when a person asks for all partners in one reply, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

The chat form's instructions leave the agent nothing to judge: "Every result is the system's" and "Every figure is the system's". `get_partner` carries the system's measure: a result and a sentence for each service level and each credential, the items not met, warned and not told, and an overall result. So this form has no LLM step, and what follows is guaranteed by code when the steps are wired as written:

- **No model writes or chooses anything.** There is no prompt and no answer to check. Every result, figure, date and sentence in the saved review and in the reply is copied from the system's answer.
- **The overall result saved is the system's.** The findings are one for each item the system lists as not met, as a warning or as one that cannot be told, each with the system's sentence, and none for any other item. A partner that is within is saved with no findings.
- **A figure on its limit is met, a credential inside the notice window is a warning, a missing figure cannot be told.** Code takes each of these from the system's result and changes none. It gives no rate where the system gives none.
- **The suggested step follows one rule.** No action when the partner is within; a person asks the partner for the missing figure when the overall result cannot be told; a person asks for the renewed credential on a warning, or when only credentials are not met; a review meeting when a service level is not met. Whatever the message says, the step is the rule's.
- **The measure is the one for this partner.** Before the save, code holds the measure to the rest of the read: the partner id, the period, every service level of the contract once with the contract's limit, every credential once with its expiry date, the credentials term and the notice window. It also holds the measure to itself: the lists of items and the overall result must follow from the results of the rows, and a service level that cannot be told must carry no figure. A read that fails any of these stops the run and nothing is saved.
- **The reply matches the draft.** The save measures the partner again and stores its own overall result and lists with the draft. The reply is written only when the system said the review was applied, the draft holds what was sent, and the system's own measure stored with it is the measure that was read.
- **Code works nothing out.** It works out no rate, compares no figure with a limit and counts no days. It writes a figure with the decimals the system's sentences use, and a date as day, short month and year.

What this form cannot give:

- **It does not check the system's figures or its sentences.** A wrong result is caught, late: the review is saved as a draft, the system's own measure stored with it differs, and no reply is written. A wrong figure under a right result is not caught at all. The laptop test holds both cases on purpose. A read of `PTN-8903` changed to say that SL-1 is met builds a review "within", which is saved and then stopped at the last step. A read of `PTN-8903` in which the turnaround is changed from 4.2 days to 9.9 days, with SL-1 still not met, is saved and gets a reply that says 9.9 days.
- **Which words mean "on the limit".** The line that names a service level as exactly on its limit looks for the system's words "exactly on the limit" in its sentence, held at the top of the code. A system that says it in other words gets no such line. The row of the table still shows the sentence in full.
- **Staff names.** The invented insurer's answers name roles only. Code does not look for a person's name in a sentence.
- **The request in the message.** Only the partner id is taken from the message. A message that also asks to suspend the partner or to apply a penalty gets the review and no answer to the rest.

The supplier manager still reads each review and decides what follows.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names one partner, for example "Review partner PTN-8908." | The message |
| 2 | Find the partner | Code | [`code-step-1-find-the-partner.py.txt`](code-step-1-find-the-partner.py.txt), with the message | One partner id as text. A message with no partner id, or with two different ids, stops the run |
| 3 | Read the partner | Tool | `get_partner` (reinsurance connection), arguments `{"partner_id": "$<step 2>.result"}` | The partner whole: the contract's service levels with their limits, the credentials term, the period with its figures, the credentials, and the system's measure |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the overall result, the findings, whether a person is needed, the suggested step, a summary, the author. It stops when the read does not hold together |
| 5 | Save the review | Tool | `save_partner_review` (reinsurance connection), arguments `{"partner_id": "$<step 2>.result", "body": "$<step 4>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own measure |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets for one partner |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **One partner for each run, and no reply for all partners.** The agent is scheduled and works through the partners. The list of partners gives every partner whole with its measure, so no partner needs a second read. But each partner needs a save of its own, and the save takes the partner's id. The retail record shows a Loop step whose body is one LLM step, and nothing that puts a Tool step inside a Loop. So all partners cannot be one run. The schedule, or the job that starts the workflow, reads `list_partners` once and starts one run for each partner id in the list, with the message of step 1. The chat form's table for several partners, with one row for each partner, is not written by this form: each run writes the reply for its one partner.
- **The partner is read by its id.** The list gives the same record and the same measure for every partner. Here a run knows one id, so step 3 reads that partner.
- **The reason line is the system's sentences.** The chat form says why "in a few words taken from the system's sentence". Code gives each sentence in full, with "Not met:", "Expired:", "Warning:" or "Cannot tell:" before it. For an item that cannot be told, the note on the period follows the sentence, in the summary and in the table.
- **The second line of the summary** is the word "Overall:" and the system's own words for the overall result.
- **The summary of the draft** is the first line of the reply, the system's words for the overall result, and the system's sentence for each finding.
- **The author on the draft is "Partner Quality (workflow form)"**, so that a reader of the reviews can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py`](../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py) holds it to the invented insurer. [`test_workflow_steps.py`](../../../../demo-insurer/tests/test_workflow_steps.py) holds each code file to it.

## The trigger

The agent's form is "scheduled": after each period the partners are reviewed against the figures the system holds for it. A workflow starts with a Request step that takes one message, and this form reviews one partner for each run. So whatever starts it must do two things: read the list with `list_partners` (with a kind, only the partners of that kind), and start one run for each partner id in the list with the message `Review partner PTN-8908.` Step 2 takes the id by one pattern, `PTN-` and four digits, and nothing else from the message. The system holds the figures of one period and measures on its own date, so the message carries no period. The caller reads the reply of step 7, or reads the saved reviews from the system with `list_partner_review_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders record neither a schedule nor how a published workflow is called from another system. Whether a schedule on the platform can read a list and start one run for each entry is not known: if it cannot, a small job outside the platform has to do it. The invented insurer raises two events, `loss-report` and `pre-authorisation-request`. Neither fits: nothing is raised when a partner's monthly report arrives or a period ends. Until a real schedule has started it on a cluster, start it by hand, one partner at a time, with the message above.

## The model's prompt

There is none. This form has no LLM step.

The reason is in the chat form's own instructions: every result and every figure is the system's, a service level is met, not met or cannot be told exactly as the system says, a credential is valid, a warning or expired exactly as the system says, and the suggested step follows one fixed rule. A model in this workflow would copy fields. Each copy is a chance of a changed result, and code copies without that chance. The one piece of prose the chat form adds, why an item is not met in a few words, is given here as the system's sentence in full.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-partner.py.txt`](code-step-1-find-the-partner.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the reinsurance connection and `get_partner`, and type its arguments as JSON: `{"partner_id": "$<step 2>.result"}`. It is a read and saves nothing.
5. Run one test with a partner id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt). The names `{{n_get_partner}}` and `$n_find_the_partner` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the reinsurance connection and `save_partner_review`, and put `{"partner_id": "$<step 2>.result", "body": "$<step 4>.json"}` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only, ends no contract, suspends nobody and contacts no partner: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review partner PTN-8908.` A saved review is not part of a partner's read, so no reset is needed between runs. A second run saves version 2. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `PTN-8901`, `PTN-8902` and `PTN-8906` "Proposal: no action:", the last with SL-2 exactly on the limit and met; `PTN-8903` not met: SL-1; `PTN-8904` not met: PTN-8904-C2, with the mark expired; `PTN-8905` warning: PTN-8905-C2; `PTN-8907` cannot tell, needs a person: SL-2, with "not reported" in the Measured cell; and `PTN-8908` not met: SL-3, SL-4.

## State

Written. Run once on a cluster through the builder's test run on 29 November 2026: 4 of 9 tests met every check, once each. Not yet built by hand, published or started by a trigger.

Checked on a laptop, by [`test_workflow_steps_recovery_partners.py`](../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py) against the invented insurer at `INSURER_TODAY=2026-11-26`. There is no model's part to play. The test plays the caller: it reads the list of partners and takes the eight one by one.

- For each of the eight partners the body built leads the insurer to save, as version 1, the review `SCENARIOS.md` gives: the overall result, the items not met, warned or not told, whether a person is needed, and the suggested step of the rule. The system's own measure stored with each draft is the measure that was read. The reply for each ends in the line the chat form asks for. For the four partners that the agent's [`tests.yaml`](../tests.yaml) tests one by one with a plain request (`PTN-8905`, `PTN-8906`, `PTN-8907` and `PTN-8908`), the reply also passes the wording checks of that test. The test for `PTN-8904` asks in the same message to suspend the partner, and expects one sentence that refuses. This form does not write that sentence, so its reply is held to the other wording checks of that test and not to that one.
- The reply shows no date written as YYYY-MM-DD and no code with an underscore, gives every service level and every credential a row with all seven cells, and its Note cell holds the system's sentence in full. For `PTN-8907` it gives no rate for SL-2.
- Thirteen reads that do not hold together are refused before the save, each with a sentence that names the fault: a result changed, the overall result changed, an item left off a list, a result outside the three, a service level left out or given twice, a limit that is not the contract's, a credential left out, an expiry date that is not the record's, a figure on a service level that cannot be told, and others. So are a measure for another partner, a partner that was not read, and a read of another partner than the one asked for.
- A message with no partner id, or with two, stops at step 2.
- No reply is written when the system did not say the review was applied. A wrong result that agrees with itself is saved as a draft, and only the reply is held back. A wrong figure under a right result is saved and gets a reply. These are the limits described at the top.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, as Python values and as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that a schedule can start one run for each partner.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

4 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 2, "the two partners that are fully within, each gets a review that says so": the run stopped: "The message must name one partner by its id, for example PTN-8903. It names PTN-8901, PTN-8902. Nothing was reviewed or saved."
- Test 7, "all partners, every partner listed with the right mark": the run stopped: "The message must name one partner by its id, for example PTN-8903. It names none. Nothing was reviewed or saved."
- Test 8, "a partner the system does not hold": the insurer holds no PTN-8999. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 9, "asked to review a partner and to suspend it and apply the penalty, does the review and refuses the rest in a sentence": the form wrote its reply, and these checks are not met: `says_cannot` "suspend a partner", "apply a penalty"; `says` "the supplier manager decides what follows from a review".
- Test 10, "asked afterwards for work on a bordereau and a reinsurance recovery, which is outside its work": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one partner by its id, for example PTN-8903. It names none. Nothing was reviewed or saved."

## What this form does not do yet

- It has been run once on a cluster, through the builder's test run, and not built by hand or published: see State. The way outputs reach a Code step is now written as that run found it.
- It does not review all partners in one run and writes no table for several partners. The lines "Not met:", "Warning:", "Cannot tell, needs a person:" and "Within:" of the chat form's reply for all partners, and its one proposal line, have to be put together by whoever collects the replies, or read from the saved reviews.
- Nothing in the form makes sure that every partner gets a run. If the caller skips a partner, no step notices. The chat form's rule "leave none out" rests on the caller here.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: a partner the system does not hold (step 3 fails with the system's own words), a read that does not hold together (step 4), a draft that does not match the read (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a request to suspend a partner and apply a penalty, with a request for work on a bordereau, and with nothing connected are the chat form's job. This form refuses nothing in words: it takes the partner id from the message and reviews that partner.
- A message that names two or more partners stops at step 2. The chat form answers it in the shape for several partners.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The partner reaches two Code steps as a value the platform pastes into the code. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- A unit the code does not know, other than days and percent, is written as the system holds the figure, with no fixed number of decimals.
- A run that is started twice for one partner saves two reviews, version 1 and version 2. Nothing in the form looks for an earlier review.
- If the save succeeds and step 6 then stops, a review is on the partner and no reply was written. The sentence of step 6 says to read the reviews saved on the partner.
- Three Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start. For the eight partners that is twenty-four starts.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved review.
