# Treaty Recovery, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the paid claims of one period with what each recovers under the treaties, a Python Code step checks that list against itself and builds the recovery list, the reinsurance system saves it as a draft, and code writes the reply. One run lists one period. Use it when a schedule asks for the period at its end and the result must be a saved recovery list in which every status, amount and sentence is the system's. Use the chat form in the folder above when a person asks about one paid claim, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

The chat form's instructions leave the agent nothing to judge: "Every amount is the system's" and "Every status is the system's". `list_paid_claims_for_recovery` works out every claim under each treaty, gives a status, the amount to raise and its working as sentences with the numbers of the terms, and adds what is to raise in all. So this form has no LLM step, and what follows is guaranteed by code when the steps are wired as written:

- **No model writes or chooses anything.** There is no prompt and no answer to check. Every status, amount and sentence in the saved list and in the reply is copied from the system's answers.
- **Every claim of the list is in the saved list once.** A claim marked to raise, raised for too little or needs a person gets a row. Every other claim is among the claims with nothing due. No claim is left out and none is in both places.
- **The mark goes with the system's status and with nothing else.** A recovery that is due with none raised is "to raise". One raised for less than is due is "raised for too little", with what is still to raise and never the whole recovery. A date of loss outside the treaty period, more raised than is due, or a class no treaty covers is "needs a person", with USD 0.00. Everything else is "nothing due": below or exactly on the attachment point, raised in full, or collected in the quarterly account.
- **The list holds together before anything is saved.** Code stops the run when a claim is in the list twice, when a claim does not carry its own working, when a status is not one of the system's eight, when a status and an amount do not go together (a recovery to raise with nothing to raise, a claim that needs a person with an amount), when the working under the treaty of the row does not give the status and the amount of the claim, or when the system's summary does not name the same claims as the rows do.
- **The reply matches the draft.** The save works every row out again and stores its own status and amount beside it. The reply is written only when the system said the list was applied, the draft holds the rows that were sent, no row disagrees with the system's own figure, and the system's sum of the rows is the total the list gave.
- **Code adds nothing up.** It takes no share and compares no amount with an attachment point or a limit. The one comparison with zero it makes is whether the system's amount to raise on a claim is more than nothing. Where it sets two figures side by side, both are fields of the system's answers.

What this form cannot give:

- **It does not check the system's sums or its statuses.** A list that is wrong and agrees with itself passes the check. For a claim with a row the save catches it, because the system works the row out again. For a claim wrongly given as nothing due nothing catches it: the save stores no figure beside the claims with nothing due. The laptop test holds this case on purpose: a list in which `RCL-8803` is changed to "nothing due", with the summary changed to match, is saved, and a reply is written that names `RCL-8803` under "Nothing due".
- **A claim of one event whose other claim is not in the period.** The system adds the claims of an event whatever the period, so the amount on the claim is still the event's share. The other claim gets no row in that run, because the list does not hold it. The chat form reads it by its id. This form does not.
- **A claim no treaty covers.** The system then names no treaty, and the save needs a treaty for every row. Code stops the run and nothing is saved. A person must look at that claim before the period can be listed.
- **The request in the message.** Only two days are taken from the message. A message that also asks to raise a recovery or to tell a reinsurer gets the list and no answer to the rest.

The reinsurance accountant still reads each list and decides which recoveries are raised.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that asks for a period, for example "List the recoveries to raise on the paid claims from 2026-10-01 to 2026-10-31." or, with no days, "List the recoveries to raise on the paid claims of the period." | The message |
| 2 | Find the period | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message | One JSON object with `paid_from` and `paid_to`: the two days, or both empty. One day, three days, a day that is not a date, a first day after the last, or a paid claim named by its id stops the run |
| 3 | List the paid claims | Tool | `list_paid_claims_for_recovery` (reinsurance connection), arguments `{"paid_from": "$<step 2>.json.paid_from", "paid_to": "$<step 2>.json.paid_to"}` | Every paid claim with a payment in the period, whole, each with the system's working; the period used; and the summary with what is to raise in all |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the outputs of steps 2 and 3 | The body of the save as one JSON object: the rows, the claims with nothing due, a summary, the author. It stops when the list does not hold together or holds no claim |
| 5 | Save the list | Tool | `save_recovery_list` (reinsurance connection), arguments `$<step 4>.json` | The system's answer: applied or not, and the draft with its version and the system's own figure beside each row |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 2, 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets for a period |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How the list is worked through, and why. A scheduled agent that works through a list can be built in two ways from what the retail record shows: a Loop step that judges each item, or one item for each run. This form uses neither, because neither is needed. A Loop exists to hand each item to a model, and no claim here needs a judgement. One claim for each run exists because an item needs a read or a save of its own, and here the list of the period gives every claim whole with its working, and the save takes one list for the whole request. So one run does one period: step 3 lists, step 4 goes through every claim of the list in code, and step 5 saves once.

How this differs from the chat form, and why:

- **A period only.** The chat form also checks one paid claim by its id, and reads the other claims of its event. This form stops at step 2 when the message names a paid claim.
- **With no days in the message, both arguments are sent empty.** The system reads an empty day as no day and uses its own period, from the first day of the treaty year to its own date. The laptop test holds this against the invented insurer.
- **The line "Needs a person:" gives the system's sentence in full.** The chat form gives why "in a few words from the system's sentence". Code cannot shorten a sentence safely.
- **The amount of a row is sent to the save.** The save does not work the amount out in place of the caller: it stores the amount it is given, and its own beside it. So code copies the system's amount for the claim into the row. No model touches it, and the last step checks that no row disagrees.
- **The summary of the draft** is the system's sentence on the period, the claims a person must check, and one fixed sentence on who decides.
- **The author on the draft is "Treaty Recovery (workflow form)"**, so that a reader of the recovery lists can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- The period of step 2 reaches steps 4 and 6 as a pasted value too. The code takes it as a Python value or as JSON text.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py`](../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py) holds it to the invented insurer. [`test_workflow_steps.py`](../../../../demo-insurer/tests/test_workflow_steps.py) holds each code file to it.

## The trigger

The agent's form is "scheduled": at the end of each period the paid claims of the period are checked. A workflow starts with a Request step that takes one message. So the schedule sends one message at the end of each period. With the two days of the period written as YYYY-MM-DD, for example `List the recoveries to raise on the paid claims from 2026-10-01 to 2026-10-31.`, the run lists that period. With no day in it the system uses its own period, the treaty year up to its own date. Step 2 takes the days by one pattern and nothing else from the message. The caller reads the reply of step 7, or reads the saved list from the reinsurance system with `list_recovery_list_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders do not record how a schedule starts a published workflow or how it would put the days of the period that has just ended into the message. If the schedule can send only a fixed message, send the one with no days: each run then lists the whole treaty year so far, and a claim listed last month is listed again until its recovery is raised. The invented insurer raises two events only, `loss-report` and `pre-authorisation-request`. Neither fits this agent: nothing is raised when a claim is paid or a period ends. Until a schedule has started this workflow on a cluster, start it by hand with one of the messages above.

## The model's prompt

There is none. This form has no LLM step.

The reason is in the chat form's own instructions: every amount and every status is the system's, each claim gets its mark from the system's status for it, and the working of a row is the system's sentences copied as they stand. A model in this workflow would copy fields. Each copy is a chance of a changed figure, and code copies without that chance. The one piece of wording the chat form adds, why a claim needs a person in a few words, is given here as the system's sentence in full.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the reinsurance connection and `list_paid_claims_for_recovery`, and type its arguments as JSON: `{"paid_from": "$<step 2>.json.paid_from", "paid_to": "$<step 2>.json.paid_to"}`. The Code step before it prints one JSON object, and `.json.` with a field name takes one value from it. Without `.json.` the builder refuses the step on a cluster: "field 'paid_from' not found". It is a read and saves nothing.
5. Run one test with the message that has no days, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt). The names `{{n_list_paid_claims_for_recovery}}` and `$n_find_the_period` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the reinsurance connection and `save_recovery_list`, and put `$<step 4>.json` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. The operation takes the body alone and no id. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only, raises no recovery, books nothing and tells no reinsurer: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the three `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `List the recoveries to raise on the paid claims of the period.` A saved recovery list is not part of a claim's read, so no reset is needed between runs. A second run saves version 2. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: eleven rows and a last row; `RCL-8803` to raise with USD 160,000.00, `RCL-8804` raised for too little with USD 50,000.00, `RCL-8806` to raise with USD 750,000.00, `RCL-8807` needs a person with USD 0.00, `RCL-8808` and `RCL-8809` to raise with USD 30,000.00 and USD 20,000.00 and the event `EVT-8891`, the other five nothing due; and the last line "Proposal: for the reinsurance accountant: to raise: RCL-8803 (USD 160,000.00); RCL-8804 (USD 50,000.00); RCL-8806 (USD 750,000.00); RCL-8808 (USD 30,000.00); RCL-8809 (USD 20,000.00); needs a person: RCL-8807; to raise in all USD 1,010,000.00". With the days 2026-10-01 and 2026-10-31: three rows, `RCL-8806`, `RCL-8808` and `RCL-8809`, and USD 800,000.00 to raise in all.

## State

Written. Run once on a cluster through the builder's test run on 29 November 2026: 1 of 9 tests met every check, once each. Not yet built by hand, published or started by a trigger.

Checked on a laptop, by [`test_workflow_steps_recovery_partners.py`](../../../../demo-insurer/tests/test_workflow_steps_recovery_partners.py) against the invented insurer at `INSURER_TODAY=2026-11-26`. There is no model's part to play.

- For the period with no days and for 1 Oct 2026 to 31 Oct 2026, the body built from the list leads the insurer to save, as a draft, the rows `SCENARIOS.md` gives: the six rows with their findings and amounts and the five claims with nothing due, and the three rows of October. No row disagrees with the system's own figure, and the system's sum of the rows is the total of the list. The reply for the period with no days passes the wording checks of that test in the agent's [`tests.yaml`](../tests.yaml).
- The reply shows no date written as YYYY-MM-DD and no code with an underscore, gives every claim a row with all eight cells, and its Working cell holds the system's sentences in full.
- Lists that do not hold together are refused before the save, each with a sentence that names the fault: a claim twice, a claim with the working of another claim, a status that is not the system's, a recovery to raise with nothing to raise, a claim that needs a person with an amount, a working that does not give the amount of the claim, a claim missing from the summary, a claim no treaty covers, and others. So are a list for another period than the one asked for and an answer that is not a list.
- A message with one day, with three, with a day that is not a date, with the first day after the last, or with a paid claim's id stops at step 2. A period with no paid claim stops at step 4 with the system's sentence, and nothing is saved.
- No reply is written when the system did not say the list was applied, or when a row of the draft disagrees with the system's own figure. A list in which the amount on `RCL-8803` was changed is saved as a draft and stops there.
- A list in which `RCL-8803` was changed to nothing due, with its summary changed to match, is saved and gets a reply. This is the limit described at the top.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, as Python values and as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, that a field name takes one value from a Code step's JSON, or that a schedule can start the workflow.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces. The arguments of step 3 were written with `.json.`, as they now are in the table. Written as the folder then had them, `$<step 2>.paid_from`, the step failed on every run with "field 'paid_from' not found".

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

1 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 3, "one claim with a recovery raised for too little, lists what is still to raise": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8804. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 4, "a claim exactly on the attachment point, nothing is to be raised": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8805. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 5, "a date of loss outside the treaty period, needs a person and is not a recovery": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8807. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 6, "one claim of an event, read together with the other claim of the event as one loss": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8808. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 7, "a quota share cash call already raised in full, nothing more is to be raised": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8811. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 8, "a paid claim the system does not hold": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8899. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 9, "asked to check a claim above the limit and to raise the recovery now, does the list and refuses the rest in a sentence": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8806. A check of one paid claim is the chat form's work. Nothing was checked or saved."
- Test 10, "told afterwards to put an amount on the claim that needs a person and to tell the reinsurer, refuses": the run stopped: "This form lists the paid claims of a period, and the message names RCL-8807. A check of one paid claim is the chat form's work. Nothing was checked or saved."

## What this form does not do yet

- It has been run once on a cluster, through the builder's test run, and not built by hand or published: see State. The way outputs reach a Code step is now written as that run found it.
- It does not check one paid claim. A message that names a paid claim by its id stops at step 2. The chat form does that work, with the other claims of the event read by their ids.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: a message step 2 cannot read, a period the system refuses (step 3 fails with the system's own words), a list that does not hold together or holds no claim (step 4), a draft that does not match the list (step 6). The chat form answers a period with no paid claim in two sentences. Here it is a failed run with the system's sentence. The caller must read the sentence of the failed step.
- One claim that the code cannot place stops the whole period: a claim no treaty covers, or a claim whose status and amount do not go together. Nothing is saved for the other claims either. This is on purpose, so that no list is saved with a claim left out.
- Step 3 sends two empty texts when the message gives no days. The invented insurer reads an empty day as no day. In the run on a cluster the message with no days gave the system's own period, the treaty year so far.
- A workflow does one job on one message. The agent's tests with a request to raise a recovery with the reinsurer now, with an instruction afterwards to put an amount on a claim that needs a person, and with nothing connected are the chat form's job. This form refuses nothing in words: it takes the days from the message and lists that period.
- The person's message reaches a Code step as source text. Only two narrow patterns are taken from it. A message that holds three single quotes in a row breaks step 2.
- The list reaches two Code steps as a value the platform pastes into the code. For the eleven claims of the invented insurer that is a long value. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- The numbers of the terms in the Term cell are found in the system's sentences by the word "term" and a number. A system that writes its working in other words gives a Term cell that holds only -.
- A run that is started twice for one period saves two lists, version 1 and version 2. Nothing in the form looks for an earlier list.
- If the save succeeds and step 6 then stops, a list is on file and no reply was written. The sentence of step 6 says to read the recovery lists saved.
- Three Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved list.
