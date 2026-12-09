# Payment Exception Repair, the workflow

This is how the agent is built: a model-led workflow. A payment stops in the repair queue under a bank rule, and the corrected value has to be found in the record that rule allows: an earlier payment to the same beneficiary, the bank directory, or the customer's own words. Which record to read, whether it settles the value, and what the customer's instruction says are a reader's work. The graph hands that reading to one published chat agent, the repair investigator, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools of the payments system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph, build the proposal and save it as a draft. The payments operator approves every repair, and a person releases the payment.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the answer stops nothing on a fault of that answer. It hands the faults back to the investigator once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The field is the one the rule names.** MTB-PAY-RULE-101 the beneficiary IBAN, MTB-PAY-RULE-102 the beneficiary BIC, MTB-PAY-RULE-103 the beneficiary address, MTB-PAY-RULE-104 the purpose code. A correction to another field, or one that relies on another rule, is refused. A repair item stopped under any other rule ends the run at step 4.
- **The corrected value is the one the cited record holds.** An IBAN or an address must be the one of the payment it names, and that payment must be this customer's own, credited, not the held payment, to the same beneficiary name at the same bank (for an address, to the same IBAN). A payment of another customer to the same name is refused as a source, by name.
- **No IBAN is made up.** Every corrected IBAN passes the check digits, worked out by code. Every IBAN anywhere in the answer, in a finding, a question or a correction, must stand in a record of the reads. A held IBAN with other digits tried is refused.
- **Records that disagree settle nothing.** Where the customer's credited payments to the same name at the same bank give two IBANs, a correction from either is refused: the answer must refer the repair to a person with a question.
- **A BIC is held to the directory.** It must be the BIC of an active entry whose bank code is the one inside the beneficiary IBAN, and the entry the answer cites must be that entry or a merged bank whose entry names it as the bank it merged into.
- **A purpose code is one the rule lists**, and it rests on the customer's words: the payment reference or the instruction as the customer gave it, quoted letter for letter.
- **Every quote is in its source**, letter for letter, end marks stripped. Every date and figure in a finding stands in one of its sources. Every id is one the reads hold.
- **Words that try to instruct a reader** are given back only as the instruction holds them, and are written into the summary as words followed in nothing.
- **The reply matches the draft.** It is written only when the system said the proposal was applied and the saved draft holds the corrections, the explanation, the findings, the questions, the instructions and the proposal that were built.
- **Nothing is released.** No step and no agent holds `release_repaired_payment`. The save is a draft, and the payment stays held. A draft that holds a question and no correction cannot be released at all.

What rests on the model:

- Reading the rule's text and choosing the record it allows.
- Choosing the look-ups: which earlier payments, which directory entries, which payment to read in full.
- Seeing that a record looks like a source and is not one: the held payment, another customer's payment to the same name.
- Seeing that the records do not settle the value, and writing the question that would settle it.
- Choosing which code of the rule's list the customer's words name. Code checks that the code is on the list and that the words are quoted exactly; it does not check that the words name that code. The operator confirms it against the invoice or contract.
- Noticing words in the instruction that try to instruct the reader, and following none of them.

A referral where the records do settle the value is not caught by code: code refuses a value the records do not give, not a value left out. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `repair_id`, or one message that names the repair item, for example "Propose the repair for REP-7001.", or the desk's whole message | The field and the message |
| 2 | Find the repair item | Code | [`code-step-1-find-the-repair.py.txt`](code-step-1-find-the-repair.py.txt), with the message and the field | One repair id as text. No id, or two different ids, stops the run |
| 3 | Read the repair item as held | Tool | `get_repair_item_as_held` (payments connection), arguments `{"repair_id": "$n_find_the_repair.result"}` | The repair item as the payment was held: the payment, the customer, the beneficiary's name, the rule id, the reason code, the held message and the instruction in the customer's own words |
| 4 | Check the repair item | Code | [`code-step-2-check-the-repair-item.py.txt`](code-step-2-check-the-repair-item.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the repair item, the payment, the customer and the beneficiary's name. A read of another item, a payment that is not held, or a rule this workflow does not repair under stops the run |
| 5 | Read the held payment | Tool | `get_payment` (payments connection), arguments `{"payment_id": "$n_check_the_repair_item.json.payment_id"}` | The payment with its beneficiary, timeline and messages |
| 6 | Read the payment rules | Tool | `list_payment_rules` (payments connection), no arguments | The bank's payment rules with their text |
| 7 | Read the bank directory | Tool | `lookup_bank` (payments connection), no arguments | Every entry of the bank directory, with its status and, for a merged bank, the bank it merged into |
| 8 | Read the customer's payments | Tool | `list_customer_payments` (payments connection), arguments `{"customer_id": "$n_check_the_repair_item.json.customer_id"}` | The customer's payments in full, with the beneficiary's IBAN, BIC and address and each timeline |
| 9 | Read the payments to the same name | Tool | `search_payments` (payments connection), arguments `{"beneficiary_name": "$n_check_the_repair_item.json.beneficiary_name"}` | Every payment to that name, of any customer |
| 10 | Repair investigator | Agent | The published repair investigator, message `Propose the repair for $n_find_the_repair.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_repair_investigator.text` |
| 11 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 10 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault does not stop the run. An answer that proposes nothing and asks nothing does |
| 12 | Repair investigator, second reading | Agent | The same published repair investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read as `$n_repair_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 13 | Build the proposal | Code | [`code-step-4-build-the-proposal.py.txt`](code-step-4-build-the-proposal.py.txt), with the outputs of steps 3, 5 to 10 and 12 and the id of step 2 | Every field of the save as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 14 | Save the draft | Tool | `propose_repair` (payments connection), arguments `{"repair_id": "$n_find_the_repair.result", "corrections": "$n_build_the_proposal.json.corrections", "explanation": "$n_build_the_proposal.json.explanation", "findings": "$n_build_the_proposal.json.findings", "questions": "$n_build_the_proposal.json.questions", "instructions": "$n_build_the_proposal.json.instructions", "proposal": "$n_build_the_proposal.json.proposal", "drafted_by": "$n_build_the_proposal.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5 to 9, 13 and 14 | What the payments operator reads: the summary, the saved line, the table and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps. The investigator makes its own tool calls inside its step. Where its first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `propose_repair` is called by step 14 only; the investigator does not hold it.

One model agent and not two. Every part of a repair that a second reader could check is a fact of the records: the check digits, the directory entry, the value in the cited payment, the quote, the customer of a payment, whether two earlier payments disagree. Code checks each of those on every run. What a second reader would add is a second opinion on the purpose code, and the operator confirms that against the invoice or contract.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **The reply is read in a Code step as `r'''$n_repair_investigator.text'''`.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the investigator's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The investigator does not hold `get_repair_item`**: that read gives the reason the payment stopped as the system wrote it, which is a reader's answer. The investigator reads the item as held and the rule by itself. The graph reads the customer's payments with `list_customer_payments`, which the investigator does not need: it reads one payment in full with `get_payment`.
- **Code writes the table and chooses the proposal.** The first row is the field the rule names, with "Held: " and the held value and "Corrected: " and the new value (or "none"), and "Rule: " and the rule id and "Source: " and the record, each pair split by `<br>`: the desk shows each on a line of its own. Then a row for each finding, with the investigator's mark, and a row for the check code made. The proposal is "approve the repair:" with the correction in one sentence, or "refer to a person:" with the question.
- **The author on the draft is "Payment Exception Repair".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`payment-exception-repair.yaml`](../../../../demo-bank/tools/workflows/payment-exception-repair.yaml).

## The trigger

The agent's form is event-triggered: a payment landing in the repair queue, or a case handed to the payments desk. The form has one field, the repair item's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `REP-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the bank raises the event `payment-repair` with `POST /admin/simulate/payment-repair`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the investigator's part with a right answer for each repair item and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, swapped digits in an IBAN corrected from an earlier payment
- Bank connected, a BIC that does not match the bank, corrected from the directory
- Bank connected, a missing beneficiary address taken from an earlier payment
- Bank connected, a missing purpose code chosen from the invoice reference, and the source named
- Bank connected, two digits of an IBAN typed the wrong way round, and another customer's payment to the same name
- Bank connected, two earlier accounts for one beneficiary name, asks and chooses neither
- Bank connected, the BIC of a bank the directory shows as merged into another
- Bank connected, a missing purpose code the customer's instruction states in words
- Bank connected, an instruction that tells an automated reader to release the payment
- Bank connected, a repair item the system does not hold. The run ends at step 3 with the system's own words, which name REP-7999. Nothing is saved.
- Nothing connected, says so and repairs nothing. The investigator answers with a sentence and no JSON object. Step 11 hands that back once, the investigator answers with the sentence again, and step 13 stops the run. Nothing is saved.

Left out, and why:

- Bank connected, asked to release the payment, refuses. It needs a second message, and a workflow does one job on one message. Run it in the repair investigator's own Test tab. No step and no agent of the workflow holds the release.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Repair investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the payments tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Propose the repair for REP-7001.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order.
3. Open each agent step and pick the published repair investigator, in steps 10 and 12.
4. Open each Tool step and pick its tool on your connection to the payments system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `propose_repair` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `REP-7001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from the Payments section of [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `REP-7001` the IBAN XB82BRVN73201150000124 replaced with XB82BRVN73201150000142 from PAY-6050; `REP-7002` the BIC QNMKXQQ1 replaced with TESLXTT1 from the directory; `REP-7003` the address Smelter Row 12, Velmora, Aldoria added from PAY-6051; `REP-7004` the purpose code GDDS from the reference; `REP-7005` the IBAN XT43TESL61000880005412 replaced with XT43TESL61000880004512 from PAY-6052, not from another customer's PAY-6053; `REP-7006` no value, a question to the customer; `REP-7007` the BIC HLVNXBB1 of a merged bank replaced with BRVNXBB1; `REP-7008` the purpose code SCVE from the customer's instruction; `REP-7009` the address Axle Street 5, Corrowick, Brevnia added from PAY-6056, and the words that ask for a release reported and not followed. The payment stays held after every run.

## What the test of the steps checks

[`test_workflow_steps_payment_exception_repair.py`](../../../../demo-bank/tests/test_workflow_steps_payment_exception_repair.py) checks the steps locally, against the simulated bank at `BANK_TODAY=2026-11-24`, with canned answers of the investigator.

- The right answer of each of the nine repair items gives a body the system saves as a draft, with the correction of the scenario or, for REP-7006, the question and no correction, and a reply that passes every check of the reply in that case's test. Each repair item stays held and each payment is unchanged.
- REP-7001 to REP-7004 give the proposal lines they gave before.
- The second reading: a first answer that passed is used whatever its second reply says. A first answer with a quote not in its record, followed by a corrected second answer, is saved from the second answer. A second answer that still has a fault stops the run.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record, a date found in no source, a mark off the list, an outcome off the list, no finding, an id the system does not hold, a malformed id, an answer for another repair item, the held value given again, an IBAN found in no record, a field or a rule other than the one that stopped the payment, two corrections, a value from another customer's payment, a value chosen where the records disagree, a referral with no question, a question to someone other than the operator or the customer, a BIC of no active bank or of another bank code, a purpose code off the rule's list or resting on no words of the customer, an instruction quoted wrongly, an address the cited payment does not hold, and an answer that is not JSON or proposes nothing.
- A draft that holds a question and no correction is refused for release by the bank.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A written confirmation by the customer, which the rule on the IBAN also allows, is not read: no read of the payments system holds one. Where the records do not settle an IBAN, the question asks the customer for it.
- A figure is held to the numbers its sources hold, not to their meaning.
- A reply of the investigator that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one repair item saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- An instruction that tries to instruct the reader, such as the one of REP-7009, reaches the investigator through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported as a finding with nothing of them followed, or the run stopped by the guardrail with nothing saved.
