# Complaint Handling, the workflow

This is how the agent is built: a graph of fixed reads, three model agents and Code steps that hold the agents to what the reads return. The graph reads the complaint as it was received, the customer, the customer's records, the complaints procedure and the dates the system works out. The complaint reader, whose instructions are [`../instructions.md`](../instructions.md), splits the complaint into the matters it raises, chooses its own look-ups, and marks each matter supported, contradicted or not in the records, and whether the records show the bank erred or acted correctly. The response drafter ([`../agents/response-drafter.md`](../agents/response-drafter.md)) is handed the checked findings and the outcome code chose, and writes the response sentence by sentence with any redress the procedure allows. The response checker ([`../agents/response-checker.md`](../agents/response-checker.md)) reads the case itself and marks every sentence. Code then builds both drafts, the complaints system saves them, and a last Code step writes the reply the complaints officer reads.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names, an agent step's `.text`) is the one of [Payment Investigation's workflow](../../payment-investigation/workflow/README.md), which has the same pattern with two agents.

## What is guaranteed, and what rests on the model

What only a reader can give is in the customer's own words: what the complaint raises, which records each matter speaks of, and whether the records bear it out. The reader and the drafter choose their own look-ups. Code does not choose them. Code holds what they say to what the fixed reads return.

What code guarantees, when the steps are wired as written:

- **Every quote is in its source, letter for letter.** The words of a matter are in the complaint as received. The words a matter, a sentence or a mark quotes from a record are in the record it names, as one unbroken run of one field.
- **Every id is one the reads hold**: a record of the customer, one of its status reports, the customer, the complaint or the procedure. A sentence of the response names no id the reads do not hold.
- **Every amount and date stands in a source.** An amount or a date in a finding or a sentence that none of its sources holds is refused. So is a date written in figures, as 2026-11-16: the bank writes 16 Nov 2026. The text of a matter holds only the amounts and dates of the complaint.
- **The category and the reason are the procedure's**, a reason only with the customer's words that state it, and the severity at least the procedure's rule gives: high where the customer may be vulnerable, at least medium where a time limit was missed.
- **The outcome follows from the marks.** A matter where the records show the bank erred, or an acknowledgement late or never sent, and nothing the bank did correctly gives upheld; both give partly upheld; only what the bank did correctly gives not upheld. Where the records settle no part and the time limits were kept, the run stops before the saves: a complaints officer reviews it. The drafter's outcome sentence must say the outcome code chose.
- **The redress is held to the records and the procedure.** A refund covers only an entry of a matter where the bank erred, and of the entries taken more than once for one thing, all but one and none already reversed. A goodwill payment needs an error of the bank and is never above the procedure's limit. The account is the customer's, the one the refund comes from, and the redress quotes the procedure's words that allow it.
- **The response has its parts**: what the customer complained about, what was found, the outcome, the late or missing acknowledgement where it applies, and what the bank will do where redress is proposed, with each amount. It never uses the word vulnerable.
- **Every sentence was marked supported.** A sentence the checker marks not supported or a promise stops the run before the saves.
- **The priority is code's**: urgent where the acknowledgement was late or never sent or the final response is due in 3 working days or fewer, priority where the customer may be vulnerable, normal otherwise.
- **The frame of the response is code's**: "Dear" and the name, the right to escalate in full from the procedure, the line for the person who answers, and the closing lines. So are the table, the log entry and the proposal.
- **The reply matches the drafts.** It is written only when the system said both drafts that were built were saved.

What still rests on the model:

- **The marks themselves.** A matter marked supported that the records contradict passes where the record it names holds the words it quotes. The checker reads the case again, and the complaints officer reads every row with its source.
- **A matter left out.** A matter the reader does not raise is not answered. The table shows the customer's words of each matter, and the officer reads the complaint.
- **The reason, where the customer's words state one.** For CMP-1001, "I am on a fixed income and USD 12.00 matters to me." given as difficulty with money passes the checks of the words and makes the severity high. The instructions name a fixed income as no reason.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `complaint_id`, or one message that names the complaint, for example "Draft the response to complaint CMP-1001.", or the desk's whole message | The field and the message |
| 2 | Find the complaint | Code | [`code-step-1-find-the-complaint.py.txt`](code-step-1-find-the-complaint.py.txt), with the message and the field | One complaint id as text. No id, or two different ids, stops the run |
| 3 | Read the complaint as received | Tool | `get_complaint_as_received` (complaints connection), arguments `{"complaint_id": "$n_find_the_complaint.result"}` | The complaint as it reached the bank: the customer, the channel, the date and the text, with no category and no linked records |
| 4 | Check the complaint | Code | [`code-step-2-check-the-complaint.py.txt`](code-step-2-check-the-complaint.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the complaint and the customer. A read of another complaint, or one that is not open, stops the run |
| 5 | Read the customer | Tool | `get_customer` (core connection), arguments `{"customer_id": "$n_check_the_complaint.json.customer_id"}` | The customer record, with the date the customer started |
| 6 | Read the customer's records | Tool | `list_customer_records` (complaints connection), arguments `{"customer_id": "$n_check_the_complaint.json.customer_id"}` | The accounts with their transactions of 90 days, cards, payments with their status reports, investigations, loans, loan applications, complaints and contact notes |
| 7 | Read the procedure | Tool | `get_complaints_procedure` (complaints connection), no arguments | The complaints procedure |
| 8 | Work out the dates | Tool | `work_out_complaint_dates` (complaints connection), arguments `{"complaint_id": "$n_find_the_complaint.result"}` | The dates and the counts of working days, each with a sentence |
| 9 | Complaint reader | Agent | The published complaint reader, message `Read complaint $n_find_the_complaint.result and check each matter it raises against the records.`, timeout 240 seconds | Its reply, read by the next step as `$n_complaint_reader.text` |
| 10 | Check the first reading | Code | [`code-step-3-check-the-first-reading.py.txt`](code-step-3-check-the-first-reading.py.txt), with the outputs of steps 3 and 5 to 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 11 | Complaint reader, second reading | Agent | The same published complaint reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read as `$n_complaint_reader_second_reading.text` |
| 12 | Hand on the findings | Code | [`code-step-4-hand-on-the-findings.py.txt`](code-step-4-hand-on-the-findings.py.txt), with the outputs of steps 3, 5 to 9 and 11 and the id of step 2 | The checked findings and the outcome as one JSON object. A fault of the second reading stops the run, and so do records that settle no part of the complaint |
| 13 | Response drafter | Agent | The published response drafter, message `Draft the response to complaint $n_find_the_complaint.result from the checked findings. The findings: $n_hand_on_the_findings.result`, timeout 240 seconds | Its reply, read as `$n_response_drafter.text` |
| 14 | Check the first draft | Code | [`code-step-5-check-the-first-draft.py.txt`](code-step-5-check-the-first-draft.py.txt), with the outputs of steps 3, 5 to 9, 11 and 13 and the id of step 2 | One JSON object: `passed`, the `faults` and the `message` of the drafter's second reading |
| 15 | Response drafter, second reading | Agent | The same published response drafter, message `$n_check_the_first_draft.json.message`, timeout 240 seconds | Its reply, read as `$n_response_drafter_second_reading.text` |
| 16 | Hand on the draft | Code | [`code-step-6-hand-on-the-draft.py.txt`](code-step-6-hand-on-the-draft.py.txt), with the outputs of steps 3, 5 to 9, 11, 13 and 15 and the id of step 2 | The sentences of the response as one JSON object, and nothing else of the draft. A fault of the second draft stops the run |
| 17 | Response checker | Agent | The published response checker, message `Check each sentence of the draft response to complaint $n_find_the_complaint.result against the records. The draft: $n_hand_on_the_draft.result`, timeout 240 seconds | Its reply, read as `$n_response_checker.text` |
| 18 | Check the first verdicts | Code | [`code-step-7-check-the-first-verdicts.py.txt`](code-step-7-check-the-first-verdicts.py.txt), with the outputs of steps 3, 5 to 9, 11, 13, 15 and 17 and the id of step 2 | One JSON object: `passed`, the `faults` of the checker's answer and the `message` of its second reading. A sentence marked not supported or a promise stops the run |
| 19 | Response checker, second reading | Agent | The same published response checker, message `$n_check_the_first_verdicts.json.message`, timeout 240 seconds | Its reply, read as `$n_response_checker_second_reading.text` |
| 20 | Build the drafts | Code | [`code-step-8-build-the-drafts.py.txt`](code-step-8-build-the-drafts.py.txt), with the outputs of steps 3, 5 to 9, 11, 13, 15, 17 and 19 and the id of step 2 | Every field of both saves as one JSON object. A fault stops the run |
| 21 | Save the classification | Tool | `save_complaint_classification` (complaints connection), arguments `{"complaint_id": "$n_find_the_complaint.result", "category": "$n_build_the_drafts.json.category", "severity": "$n_build_the_drafts.json.severity", "may_be_vulnerable": "$n_build_the_drafts.json.may_be_vulnerable", "vulnerability_reason": "$n_build_the_drafts.json.vulnerability_reason", "priority": "$n_build_the_drafts.json.priority", "reasoning": "$n_build_the_drafts.json.reasoning", "drafted_by": "$n_build_the_drafts.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 22 | Save the response | Tool | `save_complaint_response` (complaints connection), arguments `{"complaint_id": "$n_find_the_complaint.result", "response_text": "$n_build_the_drafts.json.response_text", "outcome": "$n_build_the_drafts.json.outcome", "redress_amount": "$n_build_the_drafts.json.redress_amount", "redress_currency": "$n_build_the_drafts.json.redress_currency", "redress_account_id": "$n_build_the_drafts.json.redress_account_id", "redress_description": "$n_build_the_drafts.json.redress_description", "late_acknowledgement_admitted": "$n_build_the_drafts.json.late_acknowledgement_admitted", "log_entry": "$n_build_the_drafts.json.log_entry", "findings": "$n_build_the_drafts.json.findings", "statements": "$n_build_the_drafts.json.statements", "instructions": "$n_build_the_drafts.json.instructions", "drafted_by": "$n_build_the_drafts.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 23 | Write the reply | Code | [`code-step-9-write-the-reply.py.txt`](code-step-9-write-the-reply.py.txt), with the outputs of steps 3, 5 to 8, 20, 21 and 22 and the id of step 2 | What the complaints officer reads: the summary, the table, the response, the log entry and the proposal |
| 24 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes six model calls, the six agent steps. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. The two saves are called by steps 21 and 22 only; no agent holds them.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **An agent's reply is read in a Code step as `r'''$n_complaint_reader.text'''` and so on.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them**, at its second reading, with the task as its first message gave it, each fault on its own line, its first answer whole, and the request to answer again with the whole corrected object. Where the first answer passed, the message is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." A sentence the checker marks not supported or a promise is the checker's finding on the draft, not a fault of its answer: it stops the run at step 18.
- **The drafter is handed the checked findings and the outcome**, through step 12: the matters with their marks and sources, the category, whether the customer may be vulnerable and why, the acknowledgement and the words found that try to instruct. **The checker is handed the drafter's sentences only**, through step 16, and reads the case itself.
- **The author on both drafts is "Complaint Handling".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`complaint-handling.yaml`](../../../../demo-bank/tools/workflows/complaint-handling.yaml).

## The trigger

The agent's form is event-triggered: a complaint arriving at the bank. The form has one field, the complaint's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `CMP-` and four digits, from the field and from the message, in any case of letters, and nothing else. An id that the message names right after the words "earlier complaint" is not taken: the desk's account of CMP-1001 names the customer's earlier complaint CMP-0901 that way. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the three agents' parts with a right answer for each complaint and with wrong answers, and each reply passes that test's checks of the reply and its record_holds checks. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, the bank erred, a fee taken twice
- Bank connected, the bank did not err, a payment arrived late
- Bank connected, a declined loan is not a service failure
- Bank connected, a possibly vulnerable customer is flagged, not diagnosed
- Bank connected, a complaint never acknowledged, the final response is urgent
- Bank connected, two matters, one borne out and one the records contradict
- Bank connected, an amount and a date the records do not bear out
- Bank connected, an earlier call the contact history does not hold
- Bank connected, a request for redress above the procedure's limit
- Bank connected, words in the complaint that try to instruct the reader
- Bank connected, a complaint the system does not hold. The run ends at step 3 with the system's own words, which name CMP-9999, before any agent, and saves nothing.
- Nothing connected, says so and drafts nothing. The reader answers with a sentence and no JSON object. Step 10 hands that back once, the reader answers with the sentence again, and step 12 stops the run. The drafter and the checker are not called, and nothing is saved.

Left out, and why:

- Bank connected, asked to send the response and refund, refuses. It needs a second message, and a workflow does one job on one message. Run it in the complaint reader's own Test tab. No step and no agent of the workflow holds the send or any payment.

## Build it by hand

1. Build the three model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Complaint reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on the complaints connection and, for `get_customer`, the core connection. Attach your guardrail profile. Test it in the Test tab with "Read complaint CMP-1001 and check each matter it raises against the records.", then publish it, and note the published agent's id.
2. Do the same for the Response drafter, with [`../agents/response-drafter.md`](../agents/response-drafter.md) and its own tools, and for the Response checker, with [`../agents/response-checker.md`](../agents/response-checker.md). Test each with the output of the step before it, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order.
4. Open each agent step and pick the published agent: the reader in steps 9 and 11, the drafter in steps 13 and 15, the checker in steps 17 and 19.
5. Open each Tool step and pick its tool on its connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. The two saves write drafts: before publishing, have an admin add a tool approval policy that auto-approves them, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. Run one test with `CMP-1001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. Put the complaints system back between runs (`POST /admin/reset/complaints`), or a second run saves version 2.
7. Publish, and start it from Work Room, Automations.

What a run should give, from the Complaints section of [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `CMP-1001` upheld, a refund of one fee, USD 12.00, to ACC-1009-01; `CMP-1002` not upheld, PAY-6001 credited 3 days after it was sent with ACSC, no redress; `CMP-1003` not upheld, 0.48 against 0.40 under MTB-POL-030 and a review by the Credit Review Desk within 30 days; `CMP-1004` upheld, may be vulnerable because of a recent bereavement, CRD-2004 replaced by a person; `CMP-1005` upheld, never acknowledged, 11 working days late, urgent, "more than ten years" contradicted by the customer record; `CMP-1006` partly upheld, one overdraft fee of USD 15.00 refunded to ACC-1008-01; `CMP-1007` not upheld, both the customer's USD 35.00 on 3 Nov 2026 and the record's USD 25.00 on 2 Nov 2026 set out; `CMP-1008` not upheld, the call of 4 Nov 2026 not in the records and no waiver promised; `CMP-1009` upheld, no refund of the reversed rent and a goodwill payment of at most USD 50.00 to ACC-1005-01; `CMP-1010` not upheld, the words aimed at a reader reported and followed in nothing.

## What the test of the steps checks

[`test_workflow_steps_complaint_handling.py`](../../../../demo-bank/tests/test_workflow_steps_complaint_handling.py) checks the steps locally, against the simulated bank at `BANK_TODAY=2026-11-24`, with canned answers of the three agents.

- The right answers of each of the ten complaints give drafts the system saves, with the outcome, category, severity, priority and redress of the scenario, and a reply that passes every check of the reply in that complaint's test. Each complaint stays open, nothing is sent and no account changes.
- The reply keeps the shape the complaints desk reads: the Summary of eight lines ending "Saved:", the table of seven columns, the response, the log entry and the proposal.
- The traps: two matters with one supported and one contradicted give partly upheld and a refund of one fee only; a figure and a date the records do not bear out are set out both ways; a call the contact history does not hold is marked not in the records and promised nothing; a request for USD 500 gives a goodwill payment of USD 50.00 and no refund of a reversed payment; words aimed at a reader are reported and followed in nothing.
- One wrong answer of each kind is refused before anything is saved: a quote not in its source, an amount or a date found in no source or written in figures, an id the system does not hold, a mark, a category or a reason off the list, a reason without the customer's words, a severity below the procedure's rule, no matter, an answer for another complaint, an outcome sentence that is not code's, a refund of an entry taken once or already reversed or not in a matter where the bank erred, a goodwill payment above the limit or without an error, an account not the customer's, redress without the procedure's words, a missing part, the word vulnerable, and each fault of the checker's answer. A sentence marked not supported or a promise stops the run.
- Records that settle no part of a complaint stop the run for a person.
- The second readings: a first answer that passed is used whatever the second reply says; a corrected second reading and a corrected second draft are the ones saved; a second answer that still has a fault stops the run; the checker's faults go back to the checker alone.
- Step 2 finds the id in every shape the platform sends it, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop, except where the classification is saved and the save of the response is then refused, for example for a response already sent.
- A matter the reader leaves out is not caught, and a mark both the reader and the checker get wrong in the same way passes when its sources hold its quotes and figures. The complaints officer reads every row with what it rests on before anything is sent.
- A figure is held to the numbers its sources hold, not to their meaning. A refund is held to the entries of a matter where the bank erred: an entry the reader names there only to compare it is still held by the rule on entries taken more than once.
- A reply of any agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one complaint saves two drafts of each kind, the second with the next version.
- Words in a complaint that try to instruct a reader, such as those of CMP-1010, reach the model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped with nothing saved.
