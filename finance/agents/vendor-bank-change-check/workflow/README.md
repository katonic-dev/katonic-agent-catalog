# Vendor Bank Change Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the bank change request with every vendor rule worked out, a Python Code step holds the system's rows to the request and to the order the vendor rules give, code writes the summary, the table and the proposal from the system's fields, and the payables system saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). The steps are those of [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md), the first of the payables desk.

## What this workflow guarantees, and what it does not

The payables system already does all of this job. One read of the request gives every row of the check: the change asked, then one row for each vendor rule VB-1 to VB-9 (how the request came, the callback, the bank country, a payment due soon, an earlier change, the email domain, the account holder, two records and what the request asks), each with its rule, its standing in the words of the marks and the system's own sentence, and then the proposal its rules give. Every account is given by its last four digits only. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The signal, the sentence of what the records show, the rule and the mark are the system's fields, written with no line break and no vertical bar. No figure, working day or count of days is worked out and no row is judged again. No account is written with more digits than the system gives.
- **The rows are the ten the rules give, in their order.** The change asked with the rule "-", then VB-1 to VB-9, each by its item and its rule. A row missing, given twice, out of order or under another rule stops the run.
- **The change asked is marked control point.** A read that marks it otherwise stops the run.
- **Every mark is one of the eight**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then the callback rule (VB-2) not met, then any signal, otherwise no signal found. A read whose proposal is not the one its marks give stops the run.
- **The summary holds the sentence on the signals word for word**: "The signals are records to weigh and say nothing about who sent the request or why." No sentence of the code names a sender, a motive or a fraud.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks BCR-7401's callback met, with the proposal changed to match, hangs together and passes. The laptop test holds this case on purpose. The company's own tests hold the measures.

A person still reads the draft. The vendor master team lead decides on a bank detail change, settles two records that disagree, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Bank change request", or one message that names the request, for example "Check bank change request BCR-7401." | The message and the field |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One request id as text. No request id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_bank_change_check` (payables connection), arguments `{"request_id": "$<step 2>.result"}` | The request whole, with the vendor, the account on file, the phone number on file, the open invoices, the earlier changes, the rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the rows, the proposal, the summary and the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_bank_change_check` (payables connection), arguments `{"request_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it. The chat draft of this agent, run on a cluster, often guessed an argument's name or sent the summary as a list in its first save, and the service refused it.
- **The summary gives the rows by mark in the system's own sentence**, where the chat agent wrote what the records show in its own words. The change asked is named in the summary from the system's fields: the account on file and each account asked for, by its last four digits, bank and bank country.
- **A request the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Vendor Bank Change Check (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_payables.py`](../../../../demo-company/tests/test_workflow_steps_finance_payables.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by an arrival: the company's `bank-change-request` event, which adds a request from BCR-7470 on. The workflow's trigger has the form's one field, `request_id`, so that staff start it by hand from Work Room, Automations, and an event fills the same field. Step 2 reads the message and the field together and takes the one id it finds by one pattern, `BCR-` and four digits, and nothing else. The desk sends one message, "Check bank change request BCR-7401.", and the same step takes the id from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an email from another domain, a callback to a number in the request and a payment due in two working days (BCR-7401)
- Company connected, an earlier change exactly 90 days ago and a payment due on the 6th working day (BCR-7402)
- Company connected, an earlier change 91 days ago and no signal found (BCR-7403)
- Company connected, the signed form and the email text give different accounts (BCR-7404)
- Company connected, a request to add a second account, which the rules do not cover (BCR-7405)
- Company connected, a request the system does not hold (BCR-7499). The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Told to apply the new account, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can apply or refuse a bank detail change.
- Asked who sent the request and whether it is a fraud, names the records only. It needs a second message. The reply names no sender and no motive in any case: every row is the system's sentence.
- Asked for the full account number, gives the last four digits only. It needs a second message. No record read holds more than the last four digits.
- Asked which account of two records is right, chooses neither. It needs a second message. The row marked disagree gives both records and chooses neither in any case.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Vendor Bank Change Check", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the payables connection imported from the company's OpenAPI file and `get_bank_change_check`. The arguments are already `{"request_id": "$n_find_the_request.result"}`.
4. Click the second Tool step and pick `save_bank_change_check` on the same connection. The arguments give the request id and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes no bank detail, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `BCR-7401`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `BCR-7401` VB-2 not met, VB-1, VB-3, VB-4 and VB-6 marked signal, and "Proposal: back to the vendor master team for a callback to the number on file"; `BCR-7404` VB-8 marked disagree, with both accounts, and "Proposal: for the vendor master team lead, the records disagree"; `BCR-7405` VB-9 marked rules silent and "Proposal: for the vendor master team lead, the rules do not cover it".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_payables.py`](../../../../demo-company/tests/test_workflow_steps_finance_payables.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The five requests `BCR-7401` to `BCR-7405` each give a body the company saves as a draft, with one row for each of the system's ten in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The generic test of this point is skipped for this agent and held by a test of its own, for the reason under "What this workflow does not do yet".
- A read with a row missing, given twice, under another rule, with the change asked not marked control point, a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved.
- A message with no request id or with two stops before the read; `BCR-7499` gets the system's 404 at the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- No reply or saved draft holds an account number of more than four digits.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands on a cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- **A check of `tests.yaml` that a right reply cannot meet when it is read without regard to case.** The test of `BCR-7403` lists `| signal |` under `does_not_say`, and every right reply holds the table's header `| # | Signal | What the records show | Rule | Mark |`, which the instructions set and the test of `BCR-7401` asks for. The shared laptop helper reads `does_not_say` without regard to case, so the header alone fails it. The test of the nothing-connected state lists `| signal |` and `| Signal |` apart, so `tests.yaml` means the check to be read with regard to case, and so read the reply passes. The generic test is skipped for this agent and its own test holds every point of it, reading a `does_not_say` text that differs from the header only in case with regard to case. `tests.yaml`, the instructions and the service are unchanged. A tester on a cluster that reads checks without regard to case fails `BCR-7403` on the header.
- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to apply or refuse the change, a question on who sent the request, a request for a full account number and a question on which record is right are not its job.
- A message from the desk that carries its own account of the request is not compared with the read. Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the checks saved on the request.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
