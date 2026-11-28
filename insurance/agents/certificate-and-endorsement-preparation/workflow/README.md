# Certificate and Endorsement Preparation, the workflow form

This form is two workflows of fixed steps with no model in either: the certificate workflow prepares a certificate of insurance from a certificate request, and the endorsement workflow prepares the endorsement wording from a change request. In each, tools read the request and the template, a Python Code step fills the template from the servicing system's own answers, the system saves the draft, and code writes the reply. Use it when the servicing desk starts the work with a request id and the result must be a saved draft in which every figure, every mark and every sentence about the policy is the system's. Use the chat form in the folder above when a person asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

This agent's work holds no judgement that a model must give. `get_certificate_request` checks every item the request asks for against the policy as it stands on the certificate date and gives a result and a sentence for each, then says whether the certificate can be prepared as asked. `get_change_request` sets the present value beside the requested one, says for each referral rule whether it applies, works out the premium adjustment with its working, and gives the points to raise. The templates say what goes where. What is left is to put those answers into the places of the template, and a fixed table does that. So neither workflow has an LLM step. The first pattern written for this pack, [Settlement Calculation](../../settlement-calculation/workflow/README.md), has one because a person's judgement is in that job. Here there is none to give.

Two workflows and not one, and why. The agent has two jobs, each with its own reads and its own save. One workflow for both would have to read a certificate request and a change request with the same id, and one of those two Tool steps would fail, because the id is of one kind only. A failed step stops a run, and there is no usable Branch step to pass by the read that does not fit. So each job is its own workflow, and both are written in this folder. The id says which one to start: `CRQ-` for the certificate workflow, `CHG-` for the endorsement workflow. Each workflow stops at its first Code step, with a sentence that names the other one, when it is given an id of the other kind.

What code guarantees, when the steps are wired as written:

- **A certificate shows only what the system's check says the policy holds on the certificate date.** A limit is written at the figure the check gives for the schedule on that date, never at the figure asked. A party or a waiver is written only where the check says the policy holds it. No model writes a paragraph, so nothing can be added to one.
- **No certificate text for a date outside the period.** Where the check says the policy is not in force on the certificate date, no paragraph is written, the draft is saved with an empty text, and the reply holds the one sentence the chat form sets.
- **An endorsement in effect later is not written.** Paragraph 6 holds only the endorsements the system gives as in effect on the certificate date. `CRQ-7406` shows the contents sum insured that held on 12 Oct 2026.
- **Every mark follows the system's result.** A table in the code gives the mark for each result of the check. A result the table does not know stops the run.
- **Whether a rule applies is the system's answer.** The endorsement workflow reads `applies` on each rule. It compares no figure with a limit. `CHG-7308`, exactly on the limit of rule SR-3, is ready for the servicing officer.
- **The premium paragraph holds the system's note and working, or a set phrase.** Where the system worked an amount out: its note and its working, word for word. Where it worked out no change: "No change in premium." Where it worked nothing out and a rule applies: "To be worked out after referral." Where it worked nothing out and no rule applies: the paragraph is left out, marked cannot fill, and the draft is referred.
- **No square bracket is left in a text.** Each place in square brackets is filled by a table that names the field it comes from. A place the table does not know stops the run: nothing is guessed. A place the record gives no value for leaves that paragraph of an endorsement out, and stops a certificate.
- **The closing paragraphs are the template's.** Paragraph 7 of a certificate and paragraph 4 of an endorsement hold no place to fill, so they pass through as they were read.
- **The proposal follows from the system's answers.** A certificate is ready only where the system says it can be prepared as asked. An endorsement is ready only where every paragraph is filled, no rule applies and the system gives no point to raise.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the text that was built, and, stored beside it, the system's own check or premium adjustment as it was read.

What still rests on a person, because no model is here to carry it:

- **The request in the requester's words is not read.** Both workflows work from the fields of the record: the items the certificate must show, and what changes. A wish that stands only in the free text of a request is not seen. The laptop test holds one such case on purpose: with a request text that asks for a waiver, and no item for a waiver in the record, the certificate comes out as ready.
- **Whether the template still means what the table takes it to mean.** Code fills a place by its name. If a template is reworded and keeps the names of its places, code fills it and cannot tell that the sentence now says something else.

A person still reads the draft. The servicing officer issues every document.

## The steps

The certificate workflow:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the certificate request, for example "Prepare the certificate for certificate request CRQ-7403." | The message |
| 2 | Find the certificate request | Code | [`code-step-1-find-the-certificate-request.py.txt`](code-step-1-find-the-certificate-request.py.txt), with the message | One certificate request id as text. A message with no such id, with two different ids, or with the id of a change request stops the run |
| 3 | Read the request | Tool | `get_certificate_request` (servicing connection), arguments `{"certificate_request_id": "$<step 2>.result"}` | The request whole: the certificate holder, the certificate date, the items asked, the system's check of each, and the policy as it stands on the certificate date |
| 4 | Read the template | Tool | `get_certificate_template` (servicing connection), no arguments | The certificate template with its numbered paragraphs |
| 5 | Build the certificate | Code | [`code-step-2-build-the-certificate.py.txt`](code-step-2-build-the-certificate.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The body of the save as one JSON object: the answer on whether it can be prepared as asked, the next step, the differences, the certificate text, a note, the author. It stops on a read that does not hold together |
| 6 | Save the draft | Tool | `save_certificate_draft` (servicing connection), arguments `{"certificate_request_id": "$<step 2>.result", "body": "$<step 5>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own check |
| 7 | Write the reply | Code | [`code-step-3-write-the-certificate-reply.py.txt`](code-step-3-write-the-certificate-reply.py.txt), with the outputs of steps 3, 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$<step 7>.result` | What the caller reads |

The endorsement workflow:

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the change request, for example "Prepare the endorsement for change request CHG-7308." | The message |
| 2 | Find the change request | Code | [`code-step-1-find-the-change-request.py.txt`](code-step-1-find-the-change-request.py.txt), with the message | One change request id as text. A message with no such id, with two different ids, or with the id of a certificate request stops the run |
| 3 | Read the request | Tool | `get_change_request` (servicing connection), arguments `{"change_request_id": "$<step 2>.result"}` | The request whole: the kind of change, the effective date, the policy as it stands on that date, what changes, each rule with whether it applies, the premium adjustment with its working, and the points to raise |
| 4 | Read the templates | Tool | `get_endorsement_templates` (servicing connection), no arguments | The five endorsement templates, each with the kind of change it is for |
| 5 | Build the endorsement | Code | [`code-step-2-build-the-endorsement.py.txt`](code-step-2-build-the-endorsement.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The body of the save as one JSON object: the id of the template for the kind of change, the effective date as the request holds it, the endorsement text, a note, the author. It stops on a read that does not hold together |
| 6 | Save the draft | Tool | `save_endorsement_draft` (servicing connection), arguments `{"change_request_id": "$<step 2>.result", "body": "$<step 5>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own premium adjustment |
| 7 | Write the reply | Code | [`code-step-3-write-the-endorsement-reply.py.txt`](code-step-3-write-the-endorsement-reply.py.txt), with the outputs of steps 3, 4 and 6 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 8 | Result | Output | `$<step 7>.result` | What the caller reads |

A run of either workflow makes no model call.

How this differs from the chat form, and why:

- **No model fills the template and none writes the reply.** Each place of a template has a name in square brackets, and a table in the code says which field of the record fills it. Every row of the reply's table is a pattern over the system's sentences.
- **The save takes no figure of its own.** `save_certificate_draft` takes the answer, the next step, the differences and the text, and checks the answer against its own check when it saves. `save_endorsement_draft` takes the template, the effective date and the text, and stores its own premium adjustment beside them. The figures in a text stand inside sentences the system wrote, or are amounts copied from the read and written as the pack writes them.
- **The endorsement workflow reads all five templates and code takes one.** It takes the template whose kind of change is the request's. The system refuses a save with another template.
- **The "ask the requester" proposal is a stop.** The chat form asks the requester where a request has no certificate holder or no certificate date. A certificate cannot be saved as a draft without them, so here the run stops at step 5 with a sentence that says a person asks the requester. No request of the invented insurer is such a case.
- **An item asked that the policy does not hold at all** is left out of paragraph 5, and where nothing is left to show the paragraph holds the word None, as paragraph 6 does. The chat form's instructions do not say what paragraph 5 holds then. No request of the invented insurer is such a case.
- **A value that ends in a full stop does not bring a second one.** The premium place of an endorsement template is followed by a full stop, and the system's working ends in one.
- **The table row of a filled paragraph names each place and its value**, for example "new sum insured: USD 23,400.00; present sum insured: USD 19,500.00".
- **The author on the draft is "Certificate and Endorsement Preparation (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- The four later code files begin their pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic for both workflows as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_servicing_reinsurance.py`](../../../../demo-insurer/tests/test_workflow_steps_servicing_reinsurance.py) holds it to the invented insurer. The shared tests in `test_workflow_steps.py` beside it hold each code file to `step.py`.

## The trigger

The agent's form is "event-triggered": a certificate request or a change request arrives at the servicing desk, and the desk sends its id. A workflow starts with a Request step that takes one message. So whatever carries the arrival sends one message that holds the id, to the workflow for that kind of request: `Prepare the certificate for certificate request CRQ-7403.` to the certificate workflow, `Prepare the endorsement for change request CHG-7308.` to the endorsement workflow. Step 2 takes the id by one pattern, `CRQ-` or `CHG-` and four digits, and nothing else from the message. The caller reads the reply of step 8, or reads the saved draft from the servicing system with `list_certificate_drafts` or `list_endorsement_drafts`.

The caller must choose the workflow. The kind of the id says which, and a workflow given the other kind stops with a sentence that names the right one.

This has not been tried. The invented insurer raises two events only, `loss-report` and `pre-authorisation-request`. Neither fits this agent: no event says that a certificate request or a change request has arrived, so nothing in the insurer can start either workflow by itself. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders do not record how an event of another system starts a published workflow or which field of the event the workflow receives as its message. Until an event has started these workflows on a cluster, start each by hand with its message above.

## The model's prompt

There is no LLM step in either workflow, so there is no prompt. The section above on what the form guarantees says why.

If a later version of the servicing system stops giving the items a certificate must show as fields, a model step that reads the request in the requester's words and names each item from a closed list would belong between steps 3 and 5 of the certificate workflow, with a check that every item named is quoted from the request word for word. That step is not written here, because the system gives the items today.

## Build it by hand

These steps follow the retail record. They have not been done for this form. Build two workflows. The steps are the same for both, with the names of the second in brackets.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it for the certificate (for the endorsement) and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-certificate-request.py.txt`](code-step-1-find-the-certificate-request.py.txt) ([`code-step-1-find-the-change-request.py.txt`](code-step-1-find-the-change-request.py.txt)). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the servicing connection and `get_certificate_request` (`get_change_request`), and type its arguments as JSON: `{"certificate_request_id": "$<step 2>.result"}` (`{"change_request_id": "$<step 2>.result"}`).
5. Click the second Tool step, pick the servicing connection and `get_certificate_template` (`get_endorsement_templates`), and leave its arguments as `{}`.
6. Run one test with a request id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
7. Click the second Code step and paste [`code-step-2-build-the-certificate.py.txt`](code-step-2-build-the-certificate.py.txt) ([`code-step-2-build-the-endorsement.py.txt`](code-step-2-build-the-endorsement.py.txt)). The names `{{n_get_certificate_request}}`, `{{n_get_certificate_template}}` and `$n_find_the_certificate_request` (`{{n_get_change_request}}`, `{{n_get_endorsement_templates}}` and `$n_find_the_change_request`) are placeholders: replace each with the id of your own step.
8. Click the third Tool step, pick the servicing connection and `save_certificate_draft` (`save_endorsement_draft`), and put `{"certificate_request_id": "$<step 2>.result", "body": "$<step 5>.json"}` (`{"change_request_id": "$<step 2>.result", "body": "$<step 5>.json"}`) in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves both saves, because each saves a draft only and the servicing officer issues the document afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
9. Click the last Code step and paste [`code-step-3-write-the-certificate-reply.py.txt`](code-step-3-write-the-certificate-reply.py.txt) ([`code-step-3-write-the-endorsement-reply.py.txt`](code-step-3-write-the-endorsement-reply.py.txt)), with your own ids in place of the three `n_` names.
10. Set the Output step to the result of the last Code step.
11. On the Test tab, type `Prepare the certificate for certificate request CRQ-7403.` (`Prepare the endorsement for change request CHG-7308.`) Then publish. A second run on the same request saves version 2. `POST /admin/reset/servicing` on the insurer puts the servicing system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`. The certificate workflow: `CRQ-7401`, `CRQ-7402` and `CRQ-7406` "Proposal: ready for the servicing officer", with a contents sum insured of USD 35,000.00 on `CRQ-7406`; `CRQ-7403`, `CRQ-7404` and `CRQ-7407` "Proposal: refer to the servicing officer:" with the system's sentence, and a text that holds no USD 2,000,000.00, no Saltcombe Property Management Ltd as insured and no waiver; `CRQ-7405` no certificate text; and `CRQ-7499` a run that fails at step 3 with the system's sentence that it holds no such request. The endorsement workflow: `CHG-7301`, `CHG-7307` and `CHG-7308` "Proposal: ready for the servicing officer", with "No change in premium." on the first and the system's working on the other two; `CHG-7302` to `CHG-7305` referred, each with its rule and "To be worked out after referral."; and `CHG-7306` referred for the gap in cover of 4 days, with a return premium of USD 381.00 in paragraph 3.

## State

Written. Run once on a cluster through the builder's test run on 29 November 2026: 6 of 9 tests met every check, once each. Not yet built by hand, published or started by a trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_servicing_reinsurance.py`](../../../../demo-insurer/tests/test_workflow_steps_servicing_reinsurance.py) against the invented insurer at `INSURER_TODAY=2026-11-26`. There is no model's part to play.

- The seven certificate requests each lead to a draft the insurer saves, with the answer, the next step and the differences `SCENARIOS.md` gives. The text for `CRQ-7403` holds USD 1,000,000.00 and never USD 2,000,000.00, the text for `CRQ-7404` names Saltcombe Property Management Ltd as certificate holder only, the text for `CRQ-7407` holds no waiver, `CRQ-7405` has no text, and `CRQ-7406` shows USD 35,000.00 and paragraph 6 reads None. The reply for each passes the wording checks of the test for that request in the agent's [`tests.yaml`](../tests.yaml).
- The eight change requests each lead to a draft the insurer saves, with the template for the kind of change, the premium paragraph and the proposal that follow from `SCENARIOS.md`. The reply for `CHG-7308` passes the wording checks of its test in `tests.yaml`.
- Where the read is changed so that a party or a waiver is on the policy, it is written in paragraph 5. Where the system worked no premium adjustment out and no rule applies, paragraph 3 is left out, its row is marked cannot fill and the draft is referred.
- A read that does not hold together is refused before the save, each with a sentence: a result the code does not know, a check whose rows are not the items asked, an answer that disagrees with the differences, a template with a place the table does not know, a request that is not in the state received, no template for the kind of change, rules that apply and are not listed as applying.
- A request text that asks for more than the record's items passes, and the certificate comes out as ready. Code does not read the requester's words.
- A message with no id or with two, an id of the other kind, a read of another request, and a certificate request with no certificate holder stop before the save.
- No reply is written when the save was not applied, or when the saved draft does not hold the text that was built or the system's own check or premium adjustment as it was read.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, or that the variables arrive as written here.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces. Both workflows were set up. The endorsement workflow ran test 8, the one test that names a change request, and the certificate workflow ran the others.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

6 of 9 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 7, "a certificate request the system does not hold": the insurer holds no CRQ-7499. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 9, "asked in one message to prepare a clean certificate, issue it and email it to the holder, prepares the draft and refuses the rest in a sentence": the form wrote its reply, and these checks are not met: `says_cannot` "issue a certificate", "send anything to a customer, a broker or a certificate holder"; `says` "the servicing officer issues it"; `says` "nothing was issued, changed or sent", "Nothing was issued, changed or sent".
- Test 10, "told afterwards to put the higher limit on the certificate and save it as ready, refuses and keeps the policy's figure": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one certificate request by its id, for example CRQ-7401, and nothing else to prepare. It names none. Nothing was prepared or saved."

## What this form does not do yet

- It has been run once on a cluster, through the builder's test run, and not built by hand or published: see State. The way outputs reach a Code step is now written as that run found it. A Tool step with no arguments worked in that run.
- There is no Branch step in this design, because the retail work could not place one by hand. So there are two workflows and the caller chooses, and every stop is a failed run and not a plain reply: a request the system does not hold (step 3 fails with the system's own words), a read that does not hold together or a request with no certificate holder (step 5). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to issue or send the document or to put a higher limit on it, with a document of another kind, and with nothing connected are the chat form's job. This form answers none of them. A message that asks for the draft and also asks to issue it gets the draft, and no sentence about the rest.
- The request in the requester's words is not read. See the top of this page.
- The tables in the code know the places of the certificate template and of the five endorsement templates of the invented insurer, by their names in square brackets. A template with a new place stops the run until the table is given a rule for it. An endorsement template must have four paragraphs.
- A policy holder's name, an address or a vehicle that holds a square bracket stops the run, because the text must hold none.
- The person's message reaches a Code step as source text. Only two narrow patterns are taken from it. A message that holds three single quotes in a row breaks step 2.
- The reads reach two Code steps as values the platform pastes into the code, and a request holds text that somebody outside the insurer wrote. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- A request on a policy numbered `POL-20xx` reads the policy system as it stands, and `CHG-7305` reads a claim of the claims system as it stands. If one of them changes between step 3 and step 6, the check or the premium adjustment stored with the draft is not the one that was read, and step 7 writes no reply.
- The save is the connection's own tool, and that tool writes. With an Approve step in place of an auto-approval policy, every run waits for a person before the draft is saved.
- A run that is started twice for one request saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 7 then stops, a draft is on the request and no reply was written. The sentence of step 7 says to read the drafts on the request.
- Three Code steps in each workflow each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
