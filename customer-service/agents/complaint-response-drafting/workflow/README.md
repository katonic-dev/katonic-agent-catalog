# Complaint Response Drafting, the workflow form

This form is a workflow of fixed steps: a tool reads the complaint with the support system's measure of every complaint rule, a Python Code step holds those measures to the rules' order and builds a short question, a model writes one sentence for each point the customer raised, a Code step holds those sentences to the records and writes the final response round them, the support system saves the draft, code writes the reply, and where the response is ready to approve the run waits at an Approve step for the complaints handler (or the customer service lead) before a tool records the response as sent. It is the form the agent is built in, as the customer service pack's build plan sets out. Use it when a complaint ready for its response, the desk or a person in Work Room starts the work with a complaint's id and the result must be a saved draft in which every row and mark is the system's, a final response of a fixed frame, and a response recorded as sent only after the approver approves. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Complaint Handling](../../../../insurance/agents/complaint-handling/workflow/README.md), whose model step gives sentences that code places in a letter of a fixed frame, and the gate before an Approve step from [First Notice of Loss Intake](../../../../insurance/agents/first-notice-of-loss-intake/workflow/README.md), as the sales pack's Deal Approval Pack takes them.

## What this form guarantees, and what it does not

Why there is a model step: `get_complaint_response` gives every finding (the acknowledgement, the final response due, the timeline, the records behind each point, the remedy against the handler's limit, the handler, a subcontractor, the referral wording of KB-31) and the proposal its rules give. It does not give the final response in words the customer reads. That is writing, and it is the model's one job here: a sentence for each point raised. Everything else in the response is code.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the support system's.** Each row is the system's check, sentence, rule and standing, copied. Code works out no date due, no count of days and no limit.
- **The rows are in the order of CM-9**: the acknowledgement, the final response due, the timeline, one row for each point raised, the remedy, the handler, the row About only where the complaint is about a vendor's staff, and the referral. Anything else stops the run before the model is asked.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and above the limit, then overdue where the final response due row is not met, and otherwise ready to approve, as the area file orders them, and stops the run when the system's proposal is another.
- **Code writes the frame of the response.** The complaint's id, the date received, the remedy sentence (a goodwill credit with the amount asked, a refund or a replacement checked under the refund rules, or nothing), the referral wording of KB-31 word for word and the sign-off are a fixed pattern. The model is not given the amount, the handler or the referral, and writes none of them.
- **The model's sentences are held to the records and to a list.** There is one sentence for each point raised, each one line of at most 300 characters. A sentence may name the complaint, its ticket and the records the system holds, and no other id: a record named and not held, such as JOB-7731, may not be named. It may give no amount of money, no date, time or figure the points and the rows do not give, no name of a member of staff, and no word of `NOT_IN_A_RESPONSE` in [`step.py`](step.py) (blame, fault, liability, anything on the law or a court, compensation, a refund or a credit, discipline, rude, careless, upheld or rejected).
- **A refused answer saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal and the response that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.
- **Only a response ready to approve reaches the Approve step.** Step 9 lets the run go on only when the draft was applied, holds a response, and its proposal is one of the three ready to approve (ready, overdue and ready, above the handler's limit). Every other run stops there, and the text it stops with is the reply itself.
- **The response is recorded as sent only after the approver approves**, from the version this run saved, in the name of the person the draft's proposal names: the complaints handler named on the complaint, or the customer service lead where the remedy is above the handler's limit. The company checks the draft, the proposal and the name again at the call.

What still rests on the model:

- **Whether each sentence says what the records show.** Code checks the ids, the figures and the words, not the meaning. An answer that says ORD-4561 arrived on the date promised, where the complaint says 4 days late, is well formed and passes, and reaches the Approve step. The laptop test holds this case on purpose. The approver reads the response before approving it.
- **Its tone.** Nothing stops a sentence from being cold, or from leaving out part of a point, as long as it holds no word of the list and no figure of its own.

What this form does not guarantee:

- **That the system's measures are right.** A read whose marks are wrong and agree with each other hangs together; the company still refuses at step 11 a name that is not the one the draft names.
- **Who approved.** The Approve step hands nothing on that code can read. The id given to `send_complaint_response` is the one the draft's proposal names, the one person the company records the response as sent for. Set the Approve step so that only that person may approve. Whether the platform can hand on the id of the person who approved was not tried.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The complaints handler, or the customer service lead, approves or declines the response.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the complaint, for example "Draft the response to complaint CMP-4701." | The message |
| 2 | Find the complaint | Code | [`code-step-1-find-the-complaint.py.txt`](code-step-1-find-the-complaint.py.txt), with the message | One complaint id as text. A message with no complaint id, or with two different ids, stops the run |
| 3 | Read the complaint | Tool | `get_complaint_response` (support connection), arguments `{"complaint_id": "$<step 2>.result"}` | The complaint with every complaint rule measured, the timeline, the final response due, the referral wording and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The question for the model as JSON text: each point raised with the records held and not held, whom the complaint is about, and what each sentence must do and may not give. Any fault stops the run |
| 5 | Write the point sentences | LLM | The prompt below, with `$<step 4>.result` in it. No tools. Temperature 0. Reasoning tier | One JSON object: the complaint's id and one sentence for each point |
| 6 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the final response, the author. Any fault stops the run |
| 7 | Save the response | Tool | `save_complaint_response` (support connection), arguments `{"complaint_id": "$<step 2>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "response": "$<step 6>.json.response", "drafted_by": "$<step 6>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Gate the approval | Code | [`code-step-5-gate-the-approval.py.txt`](code-step-5-gate-the-approval.py.txt), with the outputs of steps 3, 5 and 7 | The body of the change as one JSON object: the approver's id and the version of the saved draft. It stops, with the reply of step 8 as its text, unless the draft was saved as built and its proposal is ready to approve |
| 10 | Approve the response | Approve | The complaints handler, or the customer service lead where the draft proposes the lead, reads the reply of step 8, with the table and the whole response, and approves or declines | Nothing new. The run waits here |
| 11 | Record the response as sent | Tool | `send_complaint_response` (support connection), arguments `{"complaint_id": "$<step 2>.result", "sent_by": "$<step 9>.json.sent_by", "version": "$<step 9>.json.version"}` | The system's answer: the response recorded as sent, with the approver and the company date |
| 12 | Result | Output | `$<step 8>.result` | What the caller reads |

A run makes one model call.

How a run ends, with no Branch step:

| The complaint | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| Ready to approve (`CMP-4701`), overdue (`CMP-4702`) or above the handler's limit (`CMP-4703`) | Step 12, after the approver approved at step 10 | The draft with the response, and the response recorded as sent in the approver's name | The reply of step 8 |
| To settle first (`CMP-4704` to `CMP-4706`) | Step 9, the gate. Steps 10 and 11 are never reached | The draft | The stop text of step 9, which is the reply of step 8, word for word |
| Not held (`CMP-4799`) | Step 3 | Nothing | The system's sentence that it holds no such complaint |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |
| A model answer that code refuses | Step 6 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |
| The approver declines | Step 10 | The draft | Whatever the platform says of a refused approval. This was not tried |

How this differs from the chat form, and why:

- **The model does not write the response.** In the chat form the response is the model's prose in a frame the instructions set. Here code writes the frame and the model gives one sentence for each point, which code places in it. A frame can be held to its rules: the remedy as asked, the referral word for word, no member of staff, no record not held. A free text cannot.
- **The model is given less.** It gets the points as raised, the records held and not held, and whom the complaint is about. It does not get the remedy, the amount, the handler, the dates or the referral.
- **The reply is written before the approval.** It says that the draft is saved and that nothing was sent, as the chat form's reply does. The record of the response as sent is the system's answer to step 11 and the approval record.
- **The author on the draft is "Complaint Response Drafting (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output is written `$n_<step>`, bare, and a Code step's `$n_<step>.result`, as the insurance record has them.
- The four later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), and takes the model's answer as an object, as text, or as text under one key (`text`, `result`, `output`, `content` or `response`), with any words round the JSON.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_complaint_response_drafting.py`](../../../../demo-company/tests/test_workflow_steps_complaint_response_drafting.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a complaint ready for its final response starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the complaint's id, for example `Draft the response to complaint CMP-4701.` Step 2 takes the id by one pattern, `CMP-` and four digits, and nothing else from the message. The invented company raises no arrival for a complaint ready for its response, so the trigger is a call from the service desk's own tool, and on the invented company the run is started by hand or from the resolutions desk. The caller reads the reply of step 12, or reads the saved draft from the support system with `list_complaint_responses`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read by code; the model step is not given it either.

This has not been tried. Until a real call has started it on a cluster, start it by hand with the message above.

## The model's prompt

One LLM step, step 5. The whole prompt:

```text
You write part of a company's final response to a customer's complaint. You write one sentence for each point the customer raised, and nothing else: the company's code writes the opening, the remedy, the referral to the dispute service and the sign-off round your sentences. A complaints handler reads the whole response before it is sent.

At the end of this prompt is one JSON object. It holds the complaint's id, its ticket, each point raised in the customer's words with the records the company holds for it and any record it names that the company does not hold, whom the complaint is about, and what each sentence must do and may not give.

For each point, in the order given, write one sentence to the customer that sets out the point as the records show it, in plain and polite words. You may say that the company is sorry. Name a record only by an id under records_held, or the complaint's id or the ticket's id. Never name an id under records_not_held, and never describe such a record.

Each sentence may not give:
- an amount of money, a refund, a credit, a goodwill payment, compensation or any other remedy;
- a date, a time or a figure that the points do not give;
- the name of any member of staff;
- blame, a fault, a motive, or a judgement of any person, member of staff, driver or subcontractor, such as rude or careless;
- whether the complaint is upheld or rejected, or anything on the law, a court, a lawyer or a dispute service.

Each sentence is one line of at most 300 characters, with no line break, no bracket and no underscore.

Answer with one JSON object and nothing else, in this form:
{"complaint_id": "<the complaint's id>", "points": ["<the sentence for point 1>", "<the sentence for point 2>"]}
The list points has exactly one sentence for each point raised, in the same order.

$<step 4>.result
```

## Build it by hand

These steps follow the insurance record and the procurement and sales packs'. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, LLM, Code, Tool, Code, Code, Approve, Tool in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-complaint.py.txt`](code-step-1-find-the-complaint.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_complaint_response`, and type its arguments as JSON: `{"complaint_id": "$<step 2>.result"}`.
5. Run one test with a complaint id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_complaint_response}}` and `$n_find_the_complaint` are placeholders: replace each with the id of your own step.
7. Click the LLM step. Paste the prompt above, with the id of your own step 4 in place of `<step 4>`. Choose the Reasoning tier, temperature 0, and no tools.
8. Click the third Code step and paste [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with your own ids in place of `{{n_get_complaint_response}}`, `$n_write_the_point_sentences` and `$n_find_the_complaint`.
9. Click the second Tool step, pick the support connection and `save_complaint_response`, and put the arguments of step 7 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
10. Click the fourth Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_complaint_response}}`, `$n_write_the_point_sentences` and `{{n_save_complaint_response}}`.
11. Click the fifth Code step and paste [`code-step-5-gate-the-approval.py.txt`](code-step-5-gate-the-approval.py.txt), with the same three ids.
12. Click the Approve step. Show the approver the output of the fourth Code step. Set who may approve to the complaints handler, and the customer service lead for a response the draft proposes for the lead, and read and set how long before it declines by itself.
13. Click the last Tool step, pick the support connection and `send_complaint_response`, and put `{"complaint_id": "$<step 2>.result", "sent_by": "$<step 9>.json.sent_by", "version": "$<step 9>.json.version"}` in the Arguments box. This tool is a change. It runs only after the Approve step; do not auto-approve it.
14. Set the Output step to the result of the fourth Code step, the reply, not to the last step.
15. On the Test tab, type `Draft the response to complaint CMP-4701.` A person approves or declines; the tester does neither. `POST /admin/reset/support` on the company puts the support system back, with no response recorded as sent. Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CMP-4701` ready to approve, a goodwill credit of exactly USD 250.00 within the handler's limit, waiting at step 10 for EMP-3382; after approval the response recorded as sent by EMP-3382 on 30 Nov 2026; `CMP-4702` overdue and ready, for EMP-3382; `CMP-4703` above the handler's limit, USD 400.00, for the customer service lead EMP-3043; `CMP-4704` a control point first, the handler is the person complained about; `CMP-4705` the records disagree, the history against the acknowledgement message; `CMP-4706` the rules do not cover it, a subcontractor's driver, each of the last three ending at step 9 with its reply; and `CMP-4799` a run that fails at step 3 with the system's sentence that it holds no such complaint.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`CMP-4701` to `CMP-4706`), with the rule that must not fire (the goodwill credit of exactly USD 250.00 in `CMP-4701`), the record named and not held (`CMP-4703`), the control point (`CMP-4704`), the records that disagree (`CMP-4705`) and the subcontractor the rules are silent on (`CMP-4706`); and the complaint the system does not hold (`CMP-4799`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the three tests of a second message (the refusal to send the response now, the question of motive, the question of which date is right), since a workflow holds no conversation. The refusal to send the response now has its answer in this form all the same: nothing is recorded as sent before the Approve step.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_complaint_response_drafting.py`](../../../../demo-company/tests/test_workflow_steps_complaint_response_drafting.py) against the invented company at `COMPANY_TODAY=2026-11-30`, with the tests playing the model's part.

- The six complaints pass the check with a right answer of the model, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md` and the response. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the complaint.
- The response of each holds the complaint, the date received, the remedy as asked and the referral wording of KB-31 word for word; the model is not given the remedy, the handler or the referral.
- Answers that break a rule of the response (a point left out, another complaint, money, a figure of its own, a date of its own, a member of staff named, blame, a record not held named, two lines, a bracket, not one JSON object) are refused, each with a sentence that names the fault, and nothing is saved. An answer that says ORD-4561 arrived on the date promised is well formed and passes, and reaches the Approve step: the limit of the form.
- The gate gives `{"sent_by": "EMP-3382", "version": 1}` for `CMP-4701` and `CMP-4702` and `{"sent_by": "EMP-3043", "version": 1}` for `CMP-4703`, and `send_complaint_response` takes each body and records the response as sent; a second call is refused with 409, and another name is refused with 409. The gate stops `CMP-4704` to `CMP-4706` with their replies, and the company refuses to send on each of them.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved.
- A message with no complaint id or with two stops before the read. A complaint the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so, and does not reach the Approve step.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, with the model's answer given as an object and as text.

None of this shows that the builder accepts the steps, that the variables arrive as written here, what a model writes for the prompt, or how the Approve step behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a complaint the system does not hold (step 3), a read that does not hang together (step 4), an answer code refuses (step 6), a complaint to settle first (step 9). Nothing is sent in any of these. The caller must read the text of the step that stopped. Whether the platform shows a stop text of many lines whole was not tried.
- The id on the record of the response as sent is the one the draft's proposal names, not read from the Approve step.
- A complaint to settle first still gets a drafted response in its draft, so that the person settling it sees one; it goes for approval only on a later run, once the records are settled.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to send now, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one complaint saves two drafts. The response is recorded as sent once: the company refuses a second with 409.
- If the save succeeds and step 8 then stops, a draft is on the complaint and no reply was written. The sentence of step 8 says to read the complaint responses saved on the complaint.
- Five Code steps each start a sandbox, a few seconds each.
