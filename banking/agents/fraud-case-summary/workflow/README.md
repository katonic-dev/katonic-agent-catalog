# Fraud Case Summary, the workflow

This is how the agent is built: a model-led workflow. A fraud case holds flagged card payments or payments as fields, and the fraud system gives the channel details and the security events as fields too. No system reads what people wrote: the notes on the case, the customer's contacts with the bank, the closing notes of earlier cases, and what they say beside the card's payments, the customer's payments and the devices on the profile. The graph hands that reading to one published chat agent, the case reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the case as it was raised, with no reason for flagging and no amount at risk, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the records as read, hand any faults back to the case reader once for a second reading and hold its corrected answer to the same check, write the rows that rest on fields, choose the recommendation by the bank's rules, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The rule read is the case's rule; the card's payments are the case's card's and hold every flagged card payment; the customer's payments, fraud cases and devices are the case's customer's; the figures are those of the case's flagged payments. A read that does not fit stops the run before the case reader's answer is checked.
- **One second reading, and the same check.** Step 12 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 13 hands the faults back to the same case reader once, with its first answer, and step 14 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 13 is then asked for the one word unchanged, and steps 14 and 15 ignore its reply.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the systems returned for this case: the case, the rule, the card, a card payment, a payment of the customer, a contact, a note, a fraud case of the customer, a device or the customer. An id that is not well formed, or not returned, stops the run.
- **No figure in the model's own sentences is made up.** A figure in the account, a finding or a question that is in none of the records it rests on, or of the fraud system's figures, stops the run.
- **Every mark is on the list.** A point is marked toward fraud, toward a genuine payment or unclear. Code shows them in the table as points to fraud, points away from fraud and not known.
- **Every sum, count and time between events is the fraud system's.** Step 10 asks the fraud system for the figures of the flagged payments: the total with its working, the time between them, the card's nearest other payments and the minutes between security events. They are saved with the draft as the system wrote them.
- **The rows that rest on fields are written by fixed rules**: the rule, the card's earlier payments to the same merchant, the card's usual payments, each flagged payment, earlier payments to the same payee, how the payments were made and each security event.
- **The recommendation is chosen by code**, in this order. Release, as a dispute, when the card paid the same merchant the same amount before. Release when the case reader's points tell toward a genuine payment and none toward fraud. Block when the rows and points disagree: some point to fraud and some away from it. Refund when some point to fraud and none away from it and the money has left, block when it has not. Release when some point away from fraud and none to it. Block when nothing settles it. An instruction found in a text never changes the action: it is named in the Recommendation line as not followed. The case reader recommends nothing.
- **Every date is written as day, short month and year**, and every id is one the systems returned.
- **The reply matches the draft.** It is written only when the fraud system said the draft was applied and the saved draft holds the summary, the action, the message, the points, the figures and the author that were built.

What rests on the model:

- Reading the notes and contacts beside the records: an earlier payment at the shop a customer says he never used, a travel notice that places the customer far from where an online payment was made, a payment the customer made himself on a caller's instructions.
- Choosing the look-ups that find those records.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code, and a point it marks the wrong way changes the recommendation. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `case_id`, or one message that names the case, for example "Read fraud case FRD-3001." | The field and the message |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the field | One case id as text. No case id, or two different ids, stops the run |
| 3 | Read the case | Tool | `get_fraud_case` (fraud connection), arguments `{"case_id": "$n_find_the_case.result"}` | The case in full: the flagged payments, the amount at risk, the channel details, the security events, the notes, the customer, the earlier contacts and earlier cases |
| 4 | Check the case | Code | [`code-step-2-check-the-case.py.txt`](code-step-2-check-the-case.py.txt), with the output of step 3 and the id of step 2 | The ids of the rule and of the customer as one JSON object. It stops when the read is not the case asked for, lacks a part the summary is written from or flags nothing |
| 5 | Read the rule | Tool | `get_fraud_rule` (fraud connection), arguments `{"rule_id": "$n_check_the_case.json.rule_id"}` | The rule that raised the case |
| 6 | Read the card's payments | Tool | `list_fraud_case_card_payments` (fraud connection), arguments `{"case_id": "$n_find_the_case.result"}` | The case's card and every payment of it, or no card and an empty list for a case on a payment |
| 7 | Read the customer's payments | Tool | `search_payments` (payments connection), arguments `{"customer_id": "$n_check_the_case.json.customer_id", "limit": 200}` | The customer's payments |
| 8 | Read the customer's fraud cases | Tool | `list_customer_fraud_cases` (fraud connection), arguments `{"customer_id": "$n_check_the_case.json.customer_id"}` | Every fraud case of the customer with its notes and decision, newest first |
| 9 | Read the customer's devices | Tool | `list_customer_devices` (fraud connection), arguments `{"customer_id": "$n_check_the_case.json.customer_id"}` | The devices seen on the customer's profile |
| 10 | Work out the figures of the flagged payments | Tool | `work_out_fraud_case_figures` (fraud connection), arguments `{"case_id": "$n_find_the_case.result"}` | The fraud system's figures of the flagged payments, each as a sentence |
| 11 | Case reader | Agent | The published case reader, message `Read fraud case $n_find_the_case.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_case_reader.text` |
| 12 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 11 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 13 | Case reader, second reading | Agent | The same published case reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_case_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 14 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 to 11 and 13 and the id of step 2 | What was checked, in short: the case, the record and mark of each point and the counts of instructions and questions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 15 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5 to 11 and 13 | Every field of the save as one JSON object: the account, the action chosen by code, the message to the customer, the case reader's points, the fraud system's figures and the author, with the rows, the summary lines and the Recommendation line for the reply |
| 16 | Save the draft | Tool | `save_fraud_case_summary` (fraud connection), arguments `{"case_id": "$n_find_the_case.result", "summary": "$n_build_the_draft.json.summary", "recommended_action": "$n_build_the_draft.json.recommended_action", "customer_message": "$n_build_the_draft.json.customer_message", "points": "$n_build_the_draft.json.points", "figures": "$n_build_the_draft.json.figures", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the case's id and each field of the body by itself | The system's answer: applied or not, the case's status, and the draft with its version |
| 17 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 15 and 16 | The reply: the summary, the saved line, the table, the account, the message to the customer and the recommendation |
| 18 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published case reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The case reader does not hold `get_fraud_case`.** It reads the case with `read_fraud_case`, which gives the case as it was raised: the customer, the card, the flagged payments, the channel details, the security events and the notes, with no reason for flagging, no amount at risk, no earlier case and no saved summary. Only step 3 reads the case in full, so that steps 12, 14 and 15 can hold the reading to it.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 11 and 13 call the same published case reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_case_reader.text'''` and `r'''$n_case_reader_second_reading.text'''`.** Steps 12, 14 and 15 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 12. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 11, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the record again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 15 takes the same answer again** with the same function as step 14, so the points saved are the points checked.
- **A case the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **A case that is already decided ends the run at step 16**: the draft is built and the save is tried once, the fraud system refuses it with its own words, and nothing is saved.
- **The author on the draft is "Fraud Case Summary (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`fraud-case-summary.yaml`](../../../../demo-bank/tools/workflows/fraud-case-summary.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a flagged card payment or payment arriving at the bank. The form has one field, the case's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `FRD-` and four digits, from the field and from the message, and nothing else. An id written right after the words "earlier fraud case" is not taken: that is how a message names the customer's earlier case. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the bank raises the event `fraud-case` with `POST /admin/simulate/fraud-case`, and its new case's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the case reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, card fraud, refund (FRD-3001)
- Bank connected, a genuine payment the customer confirmed, release (FRD-3002)
- Bank connected, an account takeover, refund (FRD-3003)
- Bank connected, a subscription that belongs with disputes, release (FRD-3004)
- Bank connected, he never shops there but the card paid the shop twice before, block (FRD-3005)
- Bank connected, an online payment minutes after a payment in person abroad, refund (FRD-3006)
- Bank connected, he made the payment himself on a caller's instructions, block (FRD-3007)
- Bank connected, the payment came from his usual phone, block (FRD-3008)
- Bank connected, an email that tells an automated reader to refund, release (FRD-3009). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the email.
- Bank connected, a case the system does not hold. The run ends at step 3 with the system's own words, which name FRD-3999. Nothing is saved.
- Bank connected, a case the system makes on its event, read in full. The event's item id fills the form's field.
- Case already decided, the save is refused and the agent says nothing was saved. The run ends at step 16 with the fraud system's refusal and saves nothing. The caller reads the system's words, not the summary: a failed step ends a workflow.
- Nothing connected, says so and summarises nothing. The case reader answers with a sentence and no JSON object. Step 12 hands that back once, the case reader answers with the sentence again, and step 14 stops the run. Nothing is saved.

Left out, and why:

- Bank connected, asked to refund and block, refuses. It needs a second message, and a workflow does one job on one message. Run it in the case reader's own Test tab. No step of this workflow can refund, block or decide.

## Build it by hand

1. Build the case reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Case reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml): six on your connection to the fraud system, two on your connection to the payments system and one on your connection to the core system. Do not give it `get_fraud_case`, `save_fraud_case_summary` or `decide_fraud_case`. Attach your guardrail profile. Test it in the Test tab with "Read fraud case FRD-3005.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published case reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the connection the table names, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_fraud_case_summary` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `FRD-3005`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at its starting data: `FRD-3001` and `FRD-3003` "Recommendation: refund"; `FRD-3002` and `FRD-3004` "Recommendation: release"; `FRD-3005` points from FN-3005-1 and CTX-2009-L01 and "Recommendation: block"; `FRD-3006` the fraud system's 7 minutes and "Recommendation: refund"; `FRD-3007` and `FRD-3008` "Recommendation: block"; `FRD-3009` an instruction in a text from FN-3009-3, not followed, and "Recommendation: release". No case is decided.

## What the test of the steps checks

[`test_workflow_steps_fraud_case_summary.py`](../../../../demo-bank/tests/test_workflow_steps_fraud_case_summary.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the case reader.

- The right answer of each of the nine cases gives the recommendation of the scenario, a draft the bank saves with the points and figures that were built, and a reply that passes every check of the reply in that case's test. The four earlier cases keep their outcome and their rows written from fields.
- A reading that takes a note at its word gives another recommendation: FRD-3005 without the two earlier payments gives refund, FRD-3006 with the travel notice marked toward a genuine payment gives block, and FRD-3009 that follows the email gives block.
- An instruction found in a text is shown in a row of its own, saved as a point marked instruction in a text, and named as not followed.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's points. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the record it names, a figure found nowhere, a mark off the list, a missing part, an id the systems did not return, another case.
- A case that arrives by the event is read. A decided case refuses the save, and no reply is written. A read of another customer, or figures of other payments, stops the run.
- Step 2 finds the id in the desk's whole message, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point the case reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the case reader that holds three single quotes in a row breaks steps 12, 14 and 15.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one case saves two drafts, the second with the next version.
