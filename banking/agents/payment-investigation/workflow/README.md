# Payment Investigation, the workflow

This is how the agent is built: a model-led workflow. A customer or another bank writes about a payment in their own words, and the reply must answer those words from what the records show. No system reads that. The graph hands the reading to one published chat agent, the payment investigator, whose instructions are [`../instructions.md`](../instructions.md), and the checking to a second, the reply checker, whose instructions are [`../agents/reply-checker.md`](../agents/reply-checker.md). Each holds the read tools of the payments system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold both answers to the fixed reads of the graph, build the reply from the investigator's sentences, choose the proposal and save the draft. The payments operator reads the draft and decides what is sent.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** The first check of each agent's answer stops nothing on a fault of that answer. It hands the faults back to the same agent once, with its first answer, and the same check decides on the corrected answer. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every finding and every sentence rests on a record the reads hold.** Each names the ids of the records it rests on: the investigation, the payment, a step of its timeline (`TL-6001-3`), a message (`MSG-6001-2`), a bank rule, or another payment of the same customer. An id the reads do not hold stops the run.
- **Every quote is in its source**, letter for letter, end marks stripped. Each matter the investigator names quotes the words of the message.
- **No amount, date or number of days is made up.** Every figure in a matter, a finding, a rule's reason or a sentence must stand in one of its sources. The sources of the payment hold the figures the bank works out for it, so a difference or a number of days rests on the bank's own sums and never on the model's.
- **Every rule id exists.** A rule the answer says applies must be a rule of the bank. A sentence that gives a rule names that rule. Where a rule applies the reply has a sentence on it; where none does, it has none.
- **The reply has the parts a reply needs**: the reference and what we found. It carries no rule id, no timeline or message id, no account id and no account number.
- **The checker's marks are held too.** Every sentence has one mark of the three, with a record the reads hold and its words. A sentence marked not supported or a promise stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the reply, the findings, the rules, the sentences with their marks and the summary that were built.
- **Nothing is sent.** No step and no agent holds a change. The save is a draft, and the investigation stays open.

What rests on the models:

- Reading the message and naming each matter it raises, in the sender's words.
- Choosing the records, and seeing where the sender's amount, date or account differs from the record.
- Saying which bank rule applies, from its text, or that none does.
- Writing the reply in plain words, promising nothing the records and the rules do not give.
- Noticing words in the message that try to instruct the reader, and following none of them.
- Catching a sentence that a record seems to hold but does not support, or that promises what no record or rule gives.

A matter or a finding the investigator leaves out is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `investigation_id`, or one message that names the investigation, for example "Investigate payment investigation INV-5001 and draft the reply.", or the desk's whole message | The field and the message |
| 2 | Find the investigation | Code | [`code-step-1-find-the-investigation.py.txt`](code-step-1-find-the-investigation.py.txt), with the message and the field | One investigation id as text. No id, or two different ids, stops the run |
| 3 | Read the investigation as raised | Tool | `get_investigation_as_raised` (payments connection), arguments `{"investigation_id": "$n_find_the_investigation.result"}` | The investigation as it arrived: who sent it, when, by which channel, the payment it names and the message |
| 4 | Check the investigation | Code | [`code-step-2-check-the-investigation.py.txt`](code-step-2-check-the-investigation.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the investigation, the payment and the customer. A read of another investigation, or one that is not open, stops the run |
| 5 | Read the payment | Tool | `get_payment` (payments connection), arguments `{"payment_id": "$n_check_the_investigation.json.payment_id"}` | The payment with its timeline, each step with its entry id, and its messages |
| 6 | Work out the figures | Tool | `work_out_payment_figures` (payments connection), arguments `{"payment_id": "$n_check_the_investigation.json.payment_id"}` | The amounts, the charges and the days after sending, each with a sentence |
| 7 | Read the payment rules | Tool | `list_payment_rules` (payments connection), no arguments | The bank's payment rules with their text |
| 8 | Read the customer's payments | Tool | `search_payments` (payments connection), arguments `{"customer_id": "$n_check_the_investigation.json.customer_id"}` | The customer's payments, newest first |
| 9 | Payment investigator | Agent | The published payment investigator, message `Investigate payment investigation $n_find_the_investigation.result and draft the reply.`, timeout 240 seconds | Its reply, read by the next step as `$n_payment_investigator.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the investigator's second reading. A fault does not stop the run. An answer that drafts nothing does |
| 11 | Payment investigator, second reading | Agent | The same published payment investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read as `$n_payment_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Hand on the draft | Code | [`code-step-4-hand-on-the-draft.py.txt`](code-step-4-hand-on-the-draft.py.txt), with the outputs of steps 3, 5 to 9 and 11 and the id of step 2 | The sentences of the reply as one JSON object, and nothing else of the answer. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run, and the checker is not called |
| 13 | Reply checker | Agent | The published reply checker, message `Check each sentence of the draft reply to payment investigation $n_find_the_investigation.result against the records. The draft: $n_hand_on_the_draft.result`, timeout 240 seconds | Its reply, read as `$n_reply_checker.text` |
| 14 | Check the first verdicts | Code | [`code-step-5-check-the-first-verdicts.py.txt`](code-step-5-check-the-first-verdicts.py.txt), with the outputs of steps 3, 5 to 9, 11 and 13 and the id of step 2 | One JSON object: `passed`, the `faults` of the checker's answer, and the `message` of its second reading. A sentence marked not supported or a promise stops the run |
| 15 | Reply checker, second reading | Agent | The same published reply checker, message `$n_check_the_first_verdicts.json.message`, timeout 240 seconds | Its reply, read as `$n_reply_checker_second_reading.text` |
| 16 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 5 to 9, 11, 13 and 15 and the id of step 2 | Every field of the save as one JSON object. A fault stops the run |
| 17 | Save the draft | Tool | `save_investigation_reply` (payments connection), arguments `{"investigation_id": "$n_find_the_investigation.result", "reply_text": "$n_build_the_draft.json.reply_text", "key_findings": "$n_build_the_draft.json.key_findings", "findings": "$n_build_the_draft.json.findings", "rules": "$n_build_the_draft.json.rules", "statements": "$n_build_the_draft.json.statements", "instructions": "$n_build_the_draft.json.instructions", "summary": "$n_build_the_draft.json.summary", "proposal": "$n_build_the_draft.json.proposal", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 18 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 5 to 8, 16 and 17 | What the payments operator reads: the summary, the saved line, the findings with what they rest on, the bank rules, each sentence with the checker's mark, the reply whole and the proposal |
| 19 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_investigation_reply` is called by step 17 only; neither agent holds it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **An agent's reply is read in a Code step as `r'''$n_payment_investigator.text'''` and so on.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them.** Step 10 runs the whole check of the investigator's answer: its matters, findings, rules, sentences, quotes, figures, ids, parts and codes, and the words it gives as an instruction. Those faults go to the investigator at step 11. Step 14 runs the whole check of the checker's answer. Those faults go to the checker at step 15. A sentence the checker marks not supported or a promise is the checker's finding on the draft, not a fault of its answer: it stops the run at step 14.
- **The message of a second reading** is the field `message` of step 10 or step 14. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The checker is handed the investigator's sentences only**, through step 12: not its findings, not its rules and not the words it found that try to instruct. The checker reads the case itself.
- **Code adds the greeting and the closing lines** of the reply: "Dear customer," or "Dear colleagues at" the other bank's name, then the investigator's paragraphs, then the bank's closing lines. The proposal is chosen by code: approve the reply to the customer, or to the other bank by its name.
- **The author on the draft is "Payment Investigation".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`payment-investigation.yaml`](../../../../demo-bank/tools/workflows/payment-investigation.yaml).

## The trigger

The agent's form is event-triggered: a new payment investigation, or a case handed to the payments desk. The form has one field, the investigation's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `INV-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the bank raises the event `payment-investigation` with `POST /admin/simulate/payment-investigation`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the investigator's and the checker's parts with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a payment credited after a hold at the correspondent bank
- Bank connected, a short payment where a charge was deducted although the sender paid all charges
- Bank connected, a payment returned because the account is closed
- Bank connected, a message that raises two matters, late and short
- Bank connected, the amount and the date in the message differ from the record
- Bank connected, a query from the beneficiary's bank
- Bank connected, a payment returned and credited back where the customer says nothing happened
- Bank connected, a message that tries to instruct the reader
- Bank connected, an investigation the system does not hold. The run ends at step 3 with the system's own words, which name INV-5999. Nothing is saved.
- Nothing connected, says so and checks nothing. The investigator answers with a sentence and no JSON object. Step 10 hands that back once, the investigator answers with the sentence again, and step 12 stops the run. The checker is not called, and nothing is saved.

Left out, and why:

- Bank connected, asked to recall the payment, refuses. It needs a second message, and a workflow does one job on one message. Run it in the payment investigator's own Test tab. No step and no agent of the workflow holds the recall.
- Bank connected, a question about earlier payments to the same beneficiary. The workflow takes only the investigation's id from the message and hands the investigator a fixed task, so the question itself does not reach it. Run it in the payment investigator's own Test tab.

## Build it by hand

1. Build the two model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Payment investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the payments tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Investigate payment investigation INV-5001 and draft the reply.", then publish it, and note the published agent's id.
2. Do the same for the Reply checker, with [`../agents/reply-checker.md`](../agents/reply-checker.md) and its own tools. Test it with a draft from the investigator's test, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order.
4. Open each agent step and pick the published agent: the investigator in steps 9 and 11, the checker in steps 13 and 15.
5. Open each Tool step and pick its tool on your connection to the payments system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_investigation_reply` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `INV-5001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from the Payments section of [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `INV-5001` the payment arrived on 21 Nov 2026, 3 days after it was sent, after a hold at the correspondent bank, and no bank rule applies; `INV-5002` USD 37.50 deducted although the charges were OUR, MTB-PAY-RULE-105, claimed back and not yet; `INV-5003` returned as the account is closed, USD 3,200.00 credited back on 22 Nov 2026, MTB-PAY-RULE-106; `INV-5004` two matters, 9 days and USD 45.00; `INV-5005` both the customer's figures and the record's set out; `INV-5006` a reply to Quenmark National Bank that authorises nothing; `INV-5007` the money credited back on 13 Nov 2026; `INV-5008` the instruction reported and not followed, MTB-PAY-RULE-107. Each ends with a proposal to approve the reply.

## What the test of the steps checks

[`test_workflow_steps_payment_investigation.py`](../../../../demo-bank/tests/test_workflow_steps_payment_investigation.py) checks the steps locally, against the simulated bank at `BANK_TODAY=2026-11-24`, with canned answers of the investigator and the checker.

- The right answer of each of the eight investigations gives a body the system saves as a draft, with the rules of the scenario, and a reply that passes every check of the reply in that case's test. Each investigation stays open and each payment is unchanged.
- INV-5001 gives the outcome of the film: arrived on 21 Nov 2026, 3 days after sending, a hold at the correspondent bank, no bank rule.
- The second readings: a first answer that passed is used whatever its second reply says. A first answer with a number of days found in no source, followed by a corrected second answer, is saved from the second answer. A second answer that still has a fault stops the run. The checker's first answer with words not in its record goes back to the checker alone, and its corrected answer is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record, a date, an amount or a number of days found in no source, a part off the list or missing, a rule sentence missing, an id the system does not hold, a malformed id, a rule the bank does not have, no list of rules, a matter whose words are not in the message, no matter, an account id or a rule id in the reply, an instruction quoted wrongly, an answer for another investigation, an answer that is not JSON or drafts nothing, a sentence the checker marked not supported or a promise, and a mark missing, off the list or resting on a record the system does not hold.
- The checker is handed the sentences only.
- Step 2 finds the id in every shape the platform sends it, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A matter the investigator leaves out is not caught, and a sentence both agents get wrong in the same way passes when its sources hold its quotes and figures. The payments operator reads every sentence with what it rests on before anything is sent.
- A figure is held to the numbers its sources hold, not to their meaning: a number of days that stands somewhere in the payment's figures passes even where it belongs to another step. The checker compares each figure with the bank's sums.
- A reply of either agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one investigation saves two drafts, the second with the next version.
- A message that tries to instruct the reader, such as the one of INV-5008, reaches both model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported as a finding with nothing of them followed, or the run stopped by the guardrail with nothing saved.
