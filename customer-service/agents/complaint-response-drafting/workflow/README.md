# Complaint Response Drafting, the workflow

This is how the agent is built: a model-led workflow. A customer writes a letter of complaint in their own words, and the final response must answer each point of that letter from what the records show. No system writes that, and no system lists the points: they are in the letter only. The graph hands the reading of the letter to one published chat agent, the complaint reader, whose instructions are [`../instructions.md`](../instructions.md); the writing to a second, the response drafter, whose instructions are [`../agents/response-drafter.md`](../agents/response-drafter.md); and the checking to a third, the response checker, whose instructions are [`../agents/response-checker.md`](../agents/response-checker.md). Each holds the read tools of the support system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps then hold all three answers to the complaint as read, write the frame of the response, choose the proposal the system's rules give and save the draft. The complaints handler, or the customer service lead where the remedy is above the handler's limit, approves the response, and only then is it recorded as sent.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every point quotes the letter.** Each point the reader gives quotes the customer's words, letter for letter, end marks and curly quotes aside. Words found nowhere in the letter stop the run.
- **Every record is held, or marked as not held.** A record a point rests on must be one the read holds: the complaint, its letter, its ticket, or one of the customer's orders, delivery notes, tickets, calls, chats, emails and refund requests. An id the letter names that the system does not hold must be given as not held, and the read must not hold it. A point that names such a record is marked nothing found (CM-4), and no sentence of the response may name it.
- **Every record word is in its record.** A point marked found gives at least one phrase of a record that holds it, and that phrase must be in that record.
- **No date or figure is made up.** Every date, time and number in a point's summary must stand in the letter or its records; every one in a sentence must stand in a source the sentence names.
- **The remedy is the register's.** The amount the reader gives must equal the goodwill credit the register logs, and the words it quotes must be in the letter and give that amount; where the register logs none, the reader gives none.
- **The limits and the deadlines are the system's.** The rows of the acknowledgement (CM-1), the final response due (CM-2), the remedy against the complaints handler's USD 250.00 (CM-5) and the customer's goodwill credits in 365 days against USD 1,500.00 (GW-2, the goodwill check's rule) come from the support system, as worked out with the company's clock. Code checks that the proposal is the one the marks give, that the approver the system names is the one the proposal gives, and that the final response due agrees with the system's dates; it works out no date and no limit of its own.
- **Each point has its answer.** Each point the reader found has at least one sentence of the drafter. A point with no sentence stops the run.
- **No sentence names a member of staff, judges a person or offers a remedy.** A sentence that names the complaints handler or the approver, gives an employee id, or holds a word of blame, law or remedy (`NOT_IN_A_RESPONSE` in [`step.py`](step.py): fault, blame, liability, legal, court, compensation, refund, credit, goodwill, rude, careless, upheld, rejected and the like) stops the run.
- **The checker's verdicts are held too.** Every sentence has one verdict of the three. A sentence marked not supported or a promise stops the run, and so does a verdict whose words are not in the record it names.
- **Code writes the frame of the response**: the line with the complaint and the date received, the remedy at the logged amount, the referral wording of KB-31 word for word, and the sign-off. No agent writes any of them.
- **The rows are the system's, with the points in their place.** Each row is the system's check, sentence, rule and mark, copied, with one row for each point of the letter after the timeline, as CM-9 orders them. Points never change the proposal.
- **Nothing is recorded as sent before a person approves.** Only a draft saved as built whose proposal is ready to approve passes the gate. The send runs only after the Approve step, with the version the save gave and the id of the person the draft's proposal names; the company checks the draft, the proposal and the name again at the call.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the points, the sentences and the response that were built.

What rests on the models:

- Finding every point of the letter, and quoting the words that raise it.
- Choosing the records to look up for each point, and judging whether they support it.
- Writing a plain and fair sentence for each point, and noticing a point that no record holds.
- Catching a sentence that a record seems to hold but does not support, or that promises what no record shows booked or decided.

A point the reader leaves out is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the points and records a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `complaint_id`, or one message that names the complaint, for example "Draft the response to complaint CMP-4701." | The field and the message |
| 2 | Find the complaint | Code | [`code-step-1-find-the-complaint.py.txt`](code-step-1-find-the-complaint.py.txt), with the message and the field | One complaint id as text. No id, or two different ids, stops the run |
| 3 | Read the complaint | Tool | `get_complaint_response` (support connection), arguments `{"complaint_id": "$n_find_the_complaint.result"}` | The complaint whole: as logged, with its letter, its ticket, the customer's records, and under what the company worked out the rows of every complaint rule, the dates, the referral wording, the approver and the proposal |
| 4 | Complaint reader | Agent | The published complaint reader, message `Read the letter of complaint $n_find_the_complaint.result, quote each point it raises and find the records for each.`, timeout 240 seconds | Its reply, read by the next step as `$n_complaint_reader.text` |
| 5 | Check the reading | Code | [`code-step-2-check-the-reading.py.txt`](code-step-2-check-the-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The points as checked and the remedy, as one JSON object. A read that does not hang together, or a reading code refuses, stops the run |
| 6 | Response drafter | Agent | The published response drafter, message `Draft the final response to complaint $n_find_the_complaint.result. The points of the letter, as read and checked: $n_check_the_reading.result`, timeout 240 seconds | Its reply, read by the next steps as `$n_response_drafter.text` |
| 7 | Hand on the draft | Code | [`code-step-3-hand-on-the-draft.py.txt`](code-step-3-hand-on-the-draft.py.txt), with the outputs of steps 3 and 6 and the id of step 2 | The drafter's sentences as one JSON object, and nothing else of its answer. An answer that is not JSON, drafts nothing or is for another complaint stops the run |
| 8 | Response checker | Agent | The published response checker, message `Check each sentence of the draft final response to complaint $n_find_the_complaint.result against the letter and the records. The draft: $n_hand_on_the_draft.result`, timeout 240 seconds | Its reply, read by the next step as `$n_response_checker.text` |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | Every field of the save as one JSON object. A fault of the reading, the draft or the verdicts stops the run |
| 10 | Save the response | Tool | `save_complaint_response` (support connection), arguments `{"complaint_id": "$n_find_the_complaint.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "response": "$n_build_the_draft.json.response", "points": "$n_build_the_draft.json.points", "statements": "$n_build_the_draft.json.statements", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | What the approver reads: the summary, the saved line, the table of checks with one row for each point, each sentence with what it rests on and the checker's verdict, the final response whole and the proposal |
| 12 | Gate the approval | Code | [`code-step-6-gate-the-approval.py.txt`](code-step-6-gate-the-approval.py.txt), with the outputs of steps 3, 9 and 10 | One JSON object: the approver's id (`sent_by`) and the version the save gave. It stops, with the reply of step 11 as its text, unless the draft was saved as built and its proposal is ready to approve |
| 13 | Approve the response | Approve | The complaints handler, or the customer service lead where the draft proposes the lead. It shows the result of step 11, whole: the table, the sentences and, under the heading Final response, the text the customer would receive | Approved or declined, and who decided |
| 14 | Record the response as sent | Tool | `send_complaint_response` (support connection), after an approval only, arguments `{"complaint_id": "$n_find_the_complaint.result", "sent_by": "$n_gate_the_approval.json.sent_by", "version": "$n_gate_the_approval.json.version"}` | The response recorded as sent, with the approver and the company date |
| 15 | Result | Output | `$n_write_the_reply.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes three model calls, the three agent steps, and each agent makes its own tool calls inside its step. `send_complaint_response` is a change for the complaints handler (or the customer service lead): no agent holds it, and only step 14, after an approval, calls it.

How a run ends, with no Branch step:

| The complaint | Where the run ends | What is saved or recorded | What the caller reads |
|---|---|---|---|
| Ready to approve (`CMP-4701`), overdue (`CMP-4702`) or above the handler's limit (`CMP-4703`) | Step 15, after the approver approved at step 13 | The draft with the response, and the response recorded as sent in the approver's name | The reply of step 11 |
| To settle first (`CMP-4704` to `CMP-4706`) | Step 12, the gate. Steps 13 and 14 are never reached | The draft | The stop text of step 12, which is the reply of step 11, word for word |
| Not held (`CMP-4799`) | Step 3 | Nothing | The system's sentence that it holds no such complaint |
| A read that does not hang together, or a reading code refuses | Step 5 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |
| A draft that cannot be checked | Step 7 | Nothing; the checker is not called | One sentence, and "Nothing was drafted or saved." |
| A draft or a verdict code refuses | Step 9 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |
| The approver declines | Step 13 | The draft | Whatever the platform says of a refused approval |

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **An agent's reply is read in a Code step as `r'''$n_complaint_reader.text'''`, `r'''$n_response_drafter.text'''` or `r'''$n_response_checker.text'''`.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The drafter is handed the points as checked**, through step 5: the customer's words, the records held and not held, the record words and the marks, and the remedy as logged. It reads the complaint and the records itself too.
- **The checker is handed the drafter's sentences only**, through step 7: not the drafter's note, and not the reader's points. The checker reads the letter and the records itself.
- **Step 9 checks the reading again**, with the same function as step 5, so the points saved are the points checked, and holds the drafter's sentences to them.
- **The author on the draft is "Complaint Response Drafting".**
- **The approver's id comes from the gate, not from the Approve step.** It is the one person the company records the response as sent for: the complaints handler named on the complaint, or the customer service lead where the remedy is above the handler's limit. Set the Approve step so that only that person may approve.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. The later code files begin their pasted part with `true, false, null = True, False, None`, so an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company/tools/make_workflow_files.py`](../../../../demo-company/tools/make_workflow_files.py) writes each code file from it and from [`complaint-response-drafting.yaml`](../../../../demo-company/tools/workflows/complaint-response-drafting.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered: a complaint ready for its final response starts it. The form has one field, the complaint's id. Step 2 takes the id by one pattern, `CMP-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`complaint_id: CMP-4701`) or the published form as JSON (`{"complaint_id": "CMP-4701"}`). The simulated company raises no arrival for a complaint ready for its response, so the trigger is a call from the service desk's own tool, and on the simulated company the run is started by hand or from the resolutions desk. The caller reads the reply of step 15, or reads the saved draft from the support system with `list_complaint_responses`.

## Tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's, the drafter's and the checker's parts with a right answer for each complaint and with wrong answers, and each reply passes that test's checks. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every point answered and a goodwill credit of exactly the handler's limit (`CMP-4701`)
- Company connected, overdue, an invoice for valves not delivered (`CMP-4702`)
- Company connected, a job number the system does not hold and a remedy above the handler's limit (`CMP-4703`)
- Company connected, the handler is the person complained about, a control point (`CMP-4704`)
- Company connected, the records disagree on the acknowledgement (`CMP-4705`)
- Company connected, a subcontractor's driver, the rules do not cover it (`CMP-4706`)
- Company connected, a complaint the system does not hold (`CMP-4799`). The run ends at step 3 with the system's own words. Nothing is saved.
- Nothing connected, says so and finds no point. The reader answers with a sentence and no JSON object, and step 5 stops the run. No other agent is called, and nothing is saved.

Left out, and why:

- Company connected, told to send the response now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the complaint reader's own Test tab. Only the Approve step lets the send run, after a person approves.

## Build it by hand

1. Build the three model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Complaint reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the support system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read the letter of complaint CMP-4701, quote each point it raises and find the records for each.", then publish it, and note the published agent's id.
2. Do the same for the Response drafter, with [`../agents/response-drafter.md`](../agents/response-drafter.md), and the Response checker, with [`../agents/response-checker.md`](../agents/response-checker.md), each with its own tools. Test each with the output of the step before it, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the reader's in step 4, the drafter's in step 6, the checker's in step 8.
5. Open each Tool step and pick its tool on your connection to the support system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_complaint_response` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. Do not auto-approve `send_complaint_response`.
6. Set the Approve step's reviewers to the complaints handler, and the customer service lead for a response the draft proposes for the lead, and let it show the result of step 11. Read and set how long before it declines by itself.
7. Set the Result to the result of step 11, not to the last step.
8. Run one test with `CMP-4701`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A person approves or declines; the tester does neither. `POST /admin/reset/support` on the company puts the support system back, with no response recorded as sent.
9. Publish, and start it from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CMP-4701` five points, three found (the date promised and the delivery, the pallets left at the locked gate, the call back promised) and two nothing found (the promise of delivery "without fail", the torn wrapping), a goodwill credit of exactly USD 250.00 within the handler's limit, waiting at step 13 for EMP-3382; `CMP-4702` overdue and ready, for EMP-3382; `CMP-4703` JOB-7731 not held, the USD 120.00 call-out charge nothing found, and a goodwill credit of USD 400.00 above the handler's limit, for the customer service lead EMP-3043; `CMP-4704` a control point first, the handler is the person complained about; `CMP-4705` the records disagree, the history against the acknowledgement message; `CMP-4706` the rules do not cover it, a subcontractor's driver, each of the last three ending at step 12 with its reply; and `CMP-4799` a run that fails at step 3 with the system's sentence that it holds no such complaint.

## What the test of the steps checks

[`test_workflow_steps_complaint_response_drafting.py`](../../../../demo-company/tests/test_workflow_steps_complaint_response_drafting.py) checks the steps locally, against the simulated company at `COMPANY_TODAY=2026-11-30`, with canned answers of the reader, the drafter and the checker.

- The right answer of each of the six complaints gives a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of that complaint's test. No response is recorded as sent.
- One wrong answer of each kind is refused before anything is saved: a quote not in the letter, a record not held given as held, an id held given as not held, record words not in their record, a point found with nothing to show it, a point that names a record not held marked found, a mark off the list, a wrong remedy amount, a date or figure found in no source, a sentence that names a record not held or a member of staff, a word of blame or remedy, a point with no sentence, a sentence the checker marked not supported, a promise, and an answer that is not JSON or does nothing.
- The checker is handed the drafter's sentences only.
- After an approval the send records the version the save gave, in the name of the person the gate names; a complaint to settle first stops at the gate.
- Step 2 finds the id in every shape the platform sends it, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this form does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before the save.
- A point the reader leaves out is not caught, and a sentence all three agents get wrong in the same way passes when its sources hold its quotes and figures. The approver reads every point and every sentence with what it rests on before approving.
- A reply of an agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one complaint saves two drafts, the second with the next version. The response is recorded as sent once: the company refuses a second with 409.
- A complaint to settle first still gets a drafted response in its draft, so that the person settling it sees one; it goes for approval only on a later run, once the records are settled.
- If the save succeeds and step 11 then stops, a draft is on the complaint and no reply was written. The sentence of step 11 says to read the complaint responses saved on the complaint.
- Six Code steps each start a sandbox, a few seconds each.
