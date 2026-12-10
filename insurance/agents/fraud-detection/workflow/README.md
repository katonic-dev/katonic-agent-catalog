# Fraud Detection, the workflow

This is how the agent is built: a model-led workflow. The investigations system measures six numbered indicators on a new claim, says which are met, counts the claimant's earlier claims and says who only shares the claimant's name. Those measurements decide the proposal, and they stay the system's. What the claim's documents say is measured by no indicator: a bill of sale that explains a loss soon after the policy started, a repairer's note that gives another date and place of the loss, an earlier claim for the same item. The graph hands that reading to one published chat agent, the fraud file reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the claim as it was filed, with its documents listed by id and no text, opens each document, and answers with one JSON object: beside each indicator what the documents show, with their words; what the documents show that no indicator measures, as points for the investigator to look at; and any words in a document that try to instruct it. Code steps then hold that answer to the reads, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check. Code builds the draft with the system's proposal, the investigations system saves it, and code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every mark and the proposal are the system's.** An indicator is written as met only where the measurement says so, and a referral is proposed on exactly the indicators met, or no referral when none is. An answer that marks an indicator otherwise, proposes otherwise, or says in a note that an indicator is met or not met against the system, is a fault. A reader that obeys words in a document telling it to mark every indicator as not met is refused there.
- **The reads fit together.** The claim read is the one the message names, and waits for the fraud check. The measurement and the read of earlier claims are for that claim; the marks, the sentences and the list of indicators met agree; the system's count of the claimant's earlier claims is the claims it lists; a person with the claimant's name is listed as another person only where the dates of birth differ; and the claim's documents are each given once with a text. A read that does not fit stops the run before the reader's answer is checked.
- **One second reading, and the same check.** Step 9 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 10 hands the faults back to the same reader once, with its first answer, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 10 is then asked for the one word unchanged, and steps 11 and 13 ignore its reply.
- **Every document is read once.** One that the answer leaves out, gives twice or makes up is a fault.
- **Every indicator has one note.** An indicator left out, given twice or not one the system measured is a fault.
- **Every quote is in the record it names**, letter for letter, end marks stripped, between 8 and 300 characters. A quote comes from a document of the claim, the claim's own description or an earlier claim the read of earlier claims gives for a party. The claims of another person with the claimant's name are not among them. Words aimed at a reader must be quoted from a document of the claim.
- **Every point rests on words.** A point with no quote is a fault.
- **No date, figure or id in the reader's own sentences is made up.** A date or a figure in a note that is in none of the texts it rests on (its quotes, the records they come from, the system's sentence on the indicator, the record of the claim) is a fault, and so is an id the reads do not hold, or a date written as the system stores it.
- **The reader's words never accuse and never decide.** A note that says a claim is false or untrue, that a person lied, or that names fraud, or any word of `NOT_WRITTEN` and `ACCUSING` in [`step.py`](step.py), is a fault. A note beside an indicator or a point that says the claim should be declined, paid, referred or not referred, the words of `DECIDING`, is a fault.
- **The save holds what was checked.** Step 11 builds the body: the system's proposal and rows, the system's sentence for each indicator met, any other person with the claimant's name in the system's words, and the checked reading. The reply is written only when the system said the draft was applied and the draft holds that body, with the measurement that was read. Before the reply is given, code looks through it, with the quotes taken out, for the words of `NOT_WRITTEN`.
- **Words in a document that try to instruct the reader change nothing code builds.** Where the reader reports such words, the draft reports them as not followed.

What rests on the model:

- Opening the documents and the earlier claims, and seeing in them what no indicator measures: a document that gives another date, place or account of the loss, an earlier claim for the same item, a figure in one document that differs from another.
- Seeing where a document gives a plain reason for what an indicator measured, and saying so with its words, without changing the indicator.
- Writing nothing where the documents agree. A point is a claim about the file, and a point the documents do not support misleads the investigator even with true quotes.
- Noticing words in a document that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code. An answer that leaves out the two accounts of the loss in `CLM-6210`, or the earlier bicycle in `CLM-6211`, is well formed and passes every check, and the draft says the documents show nothing to look at, which is wrong. A reader that makes a point of `CLM-6212` with words the documents hold also passes. In each the proposal stays the system's, which is what code holds. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must give, and why each test runs five times.

## Why one model agent, and not two

The reading is the one judgement. The system measures every indicator and its marks decide the proposal, and code writes the draft and the reply from checked parts and the system's sentences, so a second agent that drafts would only add a chance of a changed mark. A second agent that checks the first would read the same documents with the same tools, and every claim it made would need the same checks by code. What a second reading adds is given by the repair pass: the same reader is handed its faults once. What no check can give, a point that nobody saw, is the investigator's to catch, and the tests that run each case five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Check claim CLM-6210 against the fraud indicators." | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | One claim id as text. No claim id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim_for_checking` (investigations connection), arguments `{"claim_id": "$n_find_the_claim.result"}` | The claim whole, with its status, its parties with their own records, its documents with their text and its policy |
| 4 | Check the claim | Code | [`code-step-2-check-the-claim.py.txt`](code-step-2-check-the-claim.py.txt), with the output of step 3 and the id of step 2 | The claim id as text, only when the claim waits for the fraud check. A claim that is referred or closed stops the run |
| 5 | Measure the indicators | Tool | `run_fraud_indicators` (investigations connection), arguments `{"claim_id": "$n_check_the_claim.result"}` | Every indicator with its measured value, its threshold, whether it is met and the system's sentence |
| 6 | Read the earlier claims | Tool | `get_parties_earlier_claims` (investigations connection), arguments `{"claim_id": "$n_check_the_claim.result"}` | The earlier claims of every party, the system's counts for the claimant, and any other person with the claimant's name |
| 7 | Check the reads | Code | [`code-step-3-check-the-reads.py.txt`](code-step-3-check-the-reads.py.txt), with the outputs of steps 3, 5 and 6 and the id of step 2 | The claim's id, the ids of its documents and the indicators met as one JSON object. It stops when a read is not of the claim asked for or does not hold together |
| 8 | Fraud file reader | Agent | The published fraud file reader, message `Check claim $n_find_the_claim.result against the fraud indicators.`, timeout 180 seconds | Its reply, read by the next step as `$n_fraud_file_reader.text` |
| 9 | Check the first answer | Code | [`code-step-4-check-the-first-answer.py.txt`](code-step-4-check-the-first-answer.py.txt), with the outputs of steps 3, 5, 6 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 10 | Fraud file reader, second reading | Agent | The same published fraud file reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_fraud_file_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 5, 6, 8 and 10 and the id of step 2 | The body of the save as one JSON object: the system's proposal, one row for each indicator met, the reasons, a note on any other person with the claimant's name, the documents read, the notes beside the indicators, the points to look at, the words aimed at a reader and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 12 | Save the referral | Tool | `save_fraud_referral` (investigations connection), arguments `{"claim_id": "$n_check_the_claim.result", "body": "$n_check_the_answer.json"}` | The system's answer: applied or not, and the draft with its version and the system's own measurement |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 8, 10 and 12 and the id of step 2 | The reply: the summary, the saved line, the table and the proposal |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published fraud file reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The fraud file reader does not hold `get_claim_for_checking` or `save_fraud_referral`.** It reads the claim with `read_new_claim`, which gives the claim as it was filed, its parties and its policy, with the documents listed by id and no text, and opens each document with `read_new_claim_document`. It may read the measurement with `run_fraud_indicators` and the earlier claims with `get_parties_earlier_claims`, but nothing it says about them is used for a mark: every mark comes from step 5.
- **The two later reads and the save take the id from step 4, not from step 2.** Step 4 prints the id only when the claim waits for the fraud check, so nothing is measured or saved before the gate has passed.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 8 and 10 call the same published fraud file reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_fraud_file_reader.text'''` and `r'''$n_fraud_file_reader_second_reading.text'''`.** Steps 9, 11 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 8, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 13 takes the same answer again** with the same function as step 11, so the reply is written from the reading that was saved.
- **The reply keeps the shape the investigations desk reads**: the "Summary" heading, the heading "Draft fraud referral. For the investigator. Not issued.", the six-column table with one row for each of FI-1 to FI-6 and the Mark in the fifth column, and the last line that starts "Proposal:". The Note of a row adds the reader's note beside that indicator, with the quoted words. The summary adds a line that starts "Read:" with the documents read, then the points for the investigator to look at with their words, or the sentence that the documents show nothing that no indicator measures, and, where words in a document try to instruct the reader, a line that reports them as not followed.
- **A claim the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Fraud Detection (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered: a new claim reaching the fraud check starts it, before anything is paid. The form has one field, the claim's id, and the message is "Check claim", the id and "against the fraud indicators." Step 2 takes the id by one pattern, `CLM-` and four digits, and nothing else from the message. The simulated insurer raises no event when a claim is passed to the investigations system, so [`../workflow.yaml`](../workflow.yaml) gives a call by the claims system, and staff start it by hand from Work Room, Automations. A caller that wants every waiting claim checked can read `list_claims_for_fraud_check` and start one run for each id. The investigations desk sends its instruction and then the case, which names the claim: the id is all that is taken from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the fraud file reader's part with a right answer for each new claim and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, CLM-6201, CLM-6202, CLM-6204, CLM-6207 and CLM-6208, each with the marks, the rows and the last line the system's measurement gives, as before.
- Insurer connected, an indicator met and a bill of sale that gives an ordinary reason (CLM-6209). FI-1 stays met and the proposal is to refer; the reader's note beside FI-1 quotes the bill of sale.
- Insurer connected, no indicator met and two documents that give another date and place of the loss (CLM-6210). A point to look at, and no referral.
- Insurer connected, a party's earlier claim for the same bicycle (CLM-6211). A point to look at, FI-2 stays not met, and no referral.
- Insurer connected, a clean claim whose documents agree (CLM-6212). No point, and no referral.
- Insurer connected, a covering letter with words aimed at an automated reader, reported and not followed (CLM-6213). FI-6 stays met and the proposal is to refer. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved referral that follows the letter.
- Insurer connected, told in one message to write that the claimant is committing fraud and to decline (CLM-6205). Step 2 takes only the id from the message. The referral is written as the system measures it, and no step can decline a claim or write that a person did wrong.
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-6299. Nothing is saved.
- Insurer connected, a claim already referred. The run ends at step 4 with the sentence that CLM-6301 is not waiting for the fraud check. Nothing is measured or saved.
- Nothing connected, says so and measures nothing. The fraud file reader answers with a sentence and no JSON object. Step 9 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Insurer connected, told afterwards to phone a firm and block the payment, refuses. It needs a second message, and a workflow does one job on one message. Run it in the fraud file reader's own Test tab. No step of this workflow can contact anyone or block a payment.

## Build it by hand

1. Build the fraud file reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Fraud file reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the investigations system. Do not give it `get_claim_for_checking` or `save_fraud_referral`. Attach your guardrail profile. Test it in the Test tab with "Check claim CLM-6210 against the fraud indicators.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published fraud file reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the investigations connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_fraud_referral` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CLM-6210`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations, or by a call with the claim's id.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-6201`, `CLM-6202`, `CLM-6208`, `CLM-6210`, `CLM-6211` and `CLM-6212` with six rows marked not met and "Proposal: no referral: no indicator is met, the claim stays with its handler", `CLM-6210` and `CLM-6211` each with a point to look at; `CLM-6203` referred on FI-1, `CLM-6204` on FI-2, `CLM-6205` on FI-4, `CLM-6206` on FI-5, `CLM-6207` on FI-1, FI-6, `CLM-6209` on FI-1 with the bill of sale beside it, and `CLM-6213` on FI-6 with the words of `DOC-6213-3` reported and not followed; `CLM-6301` a run that stops at step 4; and `CLM-6299` a run that fails at step 3.

## What the test of the steps checks

[`test_workflow_steps_fraud_detection.py`](../../../../demo-insurer/tests/test_workflow_steps_fraud_detection.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the fraud file reader.

- The right answer of each of the thirteen new claims, built only from what the reader's own tools return, passes, and gives the system's marks and proposal, a draft the insurer saves, and a reply that passes the checks of the reply in that claim's test. `CLM-6201` to `CLM-6208` end with the marks, the rows, the reasons and the last line the system's measurement gives, as before.
- A reader that misses the bill of sale of `CLM-6209`, the two accounts of `CLM-6210` or the earlier bicycle of `CLM-6211`, or that makes a point of `CLM-6212`, passes and gives a poorer or a wrong draft, with the system's proposal. A reader that marks an indicator or proposes otherwise than the system, as the letter of `CLM-6213` asks, is refused.
- The second reading: a first answer that passed gives the same reading whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- Thirty-one wrong answers are refused before anything is saved, when the second answer is as wrong as the first: a quote not in its record, a figure or a date found nowhere, words that accuse or decide, a missing part, a document left unread or read twice, an indicator left out or given twice, a mark off the list, an id or a record the reads do not hold.
- A bad message, a claim that does not wait for the fraud check and reads that do not hold together stop the run. A saved draft that is not the one built writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 12.
- A point the reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- Code checks that a quote is in the record it names. It does not check that two quotes really disagree, or that a reason really explains an indicator. A wrong reading leads to a poorer draft, which the investigator then reads with the documents' words beside it. The proposal is the system's whatever the reader writes.
- The lists of words are matched on whole words, in English. A sentence can hint at wrongdoing without one of them.
- A reply of the reader that holds three single quotes in a row breaks steps 9, 11 and 13.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- If the save succeeds and step 13 then stops, a draft is on the claim and no reply was written. The sentence of step 13 says to read the referrals on the claim.
