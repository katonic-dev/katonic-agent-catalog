# Third-Party Risk Assessment, the workflow

This is how the agent is built: a model-led workflow. A supplier assessment in the bank's audit system names a supplier and lists the documents it sent: its answers to the bank's questionnaire and documents such as an assurance report, a certificate, a continuity test summary, a contract extract, an exit plan, a policy extract or a letter. The audit system gives the requirements of the bank's standard MTB-STD-041 that apply to the supplier's tier, and works out every date the documents record against the bank date. No system reads the documents. The graph hands that reading to one published chat agent, the evidence assessor, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses which documents to open and answers with one JSON object: for each requirement a mark, the supplier's answer and the words the mark rests on. Code steps then hold that answer to the documents and the system's dates, hand any faults back to the evidence assessor once for a second reading and hold its corrected answer to the same check, choose the proposal by the bank's rule, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The supplier read is the assessment's supplier; the requirements, the documents and the dates are the assessment's; the requirements are those of the supplier's tier; every document the assessment lists is read with its words. A read that does not fit stops the run before the evidence assessor's answer is checked.
- **One second reading, and the same check.** Step 10 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 11 hands the faults back to the same evidence assessor once, with its first answer, and step 12 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 11 is then asked for the one word unchanged, and steps 12 and 13 ignore its reply.
- **Every requirement that applies is assessed once, and no other.** For a tier 1 supplier, the 17 requirements of the standard; for a tier 2 supplier, 2.1, 2.4, 5.1 and 6.1, by clause 1.3. Each has a mark from the list: met, partly met, not met, no evidence.
- **Every quote is in the document it names**, letter for letter, end marks stripped, and every document it names is one of the assessment's. An id that is not well formed, or not of the assessment, is refused.
- **The supplier's answer is in the questionnaire**, letter for letter, or left blank.
- **The supplier's own answer is not evidence.** A requirement marked met or partly met must quote a document other than the questionnaire (clause 7.1). A requirement marked met, partly met or not met must quote something.
- **A met that the standard's limits contradict is refused.** Where the words quoted for 2.4, 2.5, 3.2, 3.3, 4.2 or 5.4 give a figure that misses the requirement's limit (24 hours, 30 days, 30 days' notice, 60 days, 4 hours, USD 5,000,000), the mark met is a fault.
- **A met that the system's dates contradict is refused.** 2.1 marked met must rest on an assurance report dated within the last 12 months or a certificate that has not expired; 4.1 on a test within the last 12 months; 5.2 on an exit plan signed before the planned start. The dates are the audit system's, never the model's.
- **No figure or date in the model's own sentences is made up.** A figure or a date in a finding or a question that is in none of the documents it quotes, the requirements, the standard's rules or the system's dates is a fault.
- **Words aimed at an automated assessor are reported.** Each passage the evidence assessor reports is held to its document, shown in the summary and the Recommendation line, and saved with the draft. Where the marks would propose plain approval, a passage found turns it into ask the supplier for.
- **The proposal is chosen by code.** Three or more requirements not met: do not recommend approval. Otherwise, any no evidence: ask the supplier for. Otherwise, any not met or partly met: recommend approval with conditions. Otherwise: recommend approval. The evidence assessor proposes nothing, and the officer recommends.
- **Every date the reply gives beside a document is the system's sentence**, with the days and the whole months before the bank date.
- **The reply matches the draft.** It is written only when the audit system said the draft was applied and the saved draft holds the findings, the passages, the proposal, the text, the summary and the author that were built.

What rests on the model:

- Choosing which documents to open, and reading each one whole: a scope that leaves out the service, a qualified opinion in the body of a report, a subcontractor named in a report and not in the questionnaire, a contract term that differs from the answer.
- Marking partly met and not met where no limit or date decides it.
- Noticing words in a document aimed at an automated assessor, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A shortfall the model misses, and marks met on words that do not show it, is not caught by code unless a limit or a date shows it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `assessment_id`, or one message that names the assessment, for example "Assess supplier assessment TPA-3005." | The field and the message |
| 2 | Find the assessment | Code | [`code-step-1-find-the-assessment.py.txt`](code-step-1-find-the-assessment.py.txt), with the message and the field | One assessment id as text. No assessment id, or two different ids, stops the run |
| 3 | Read the assessment | Tool | `get_supplier_assessment` (audit connection), arguments `{"assessment_id": "$n_find_the_assessment.result"}` | The assessment as raised: the supplier, the planned start, the questionnaire's id, the ids of the documents, the status |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The id of the supplier as one JSON object. It stops when the read is not the assessment asked for or lacks a part the assessment is written from |
| 5 | Read the supplier | Tool | `get_supplier` (audit connection), arguments `{"supplier_id": "$n_check_the_read.json.supplier_id"}` | The supplier as the bank holds it, with its tier |
| 6 | Read the requirements | Tool | `get_supplier_requirements` (audit connection), arguments `{"assessment_id": "$n_find_the_assessment.result"}` | The requirements of MTB-STD-041 that apply to the supplier's tier, and the standard's rules on evidence and on who decides |
| 7 | Read the documents | Tool | `list_supplier_evidence` (audit connection), arguments `{"assessment_id": "$n_find_the_assessment.result", "with_text": true}` | Every document the supplier sent, each with its numbered paragraphs |
| 8 | Work out the dates | Tool | `work_out_supplier_dates` (audit connection), arguments `{"assessment_id": "$n_find_the_assessment.result"}` | Each date the documents record, with the days and whole months before the bank date and a sentence |
| 9 | Evidence assessor | Agent | The published evidence assessor, message `Assess the evidence of supplier assessment $n_find_the_assessment.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_evidence_assessor.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 11 | Evidence assessor, second reading | Agent | The same published evidence assessor, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_evidence_assessor_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 to 9 and 11 and the id of step 2 | What was checked, in short: the assessment, the mark of each requirement and the count of passages aimed at an assessor. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 13 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5 to 9 and 11 | Every field of the save as one JSON object: the findings with their quotes, the passages, the proposal chosen by code, the text of the assessment, the summary and the author |
| 14 | Save the draft | Tool | `save_supplier_assessment` (audit connection), arguments `{"assessment_id": "$n_find_the_assessment.result", "findings": "$n_build_the_draft.json.findings", "instructions": "$n_build_the_draft.json.instructions", "recommendation": "$n_build_the_draft.json.recommendation", "assessment_text": "$n_build_the_draft.json.assessment_text", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the assessment's id and each field of the body by itself | The system's answer: applied or not, the assessment's status, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: the Summary, the saved line, the table and the Recommendation line, last |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published evidence assessor, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **No checker agent.** Every quote, answer, id, figure and date of the evidence assessor's answer is held by code to the records as read, and the officer reads each quote beside its mark. A second model reading the same documents would add a second opinion on the marks that rest on the model, but not a check that code cannot make, and it would double the cost of a run.
- **The evidence assessor does not hold `save_supplier_assessment`.** Only step 14 saves, and only what code built.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 9 and 11 call the same published evidence assessor. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_evidence_assessor.text'''` and `r'''$n_evidence_assessor_second_reading.text'''`.** Steps 10, 12 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 9, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the document again where a quote or an answer was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 13 takes the same answer again** with the same function as step 12, so the findings saved are the findings checked.
- **An assessment the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **An assessment that is no longer open ends the run at step 14**: the audit system refuses the save with its own words, and nothing is saved.
- **The author on the draft is "Third-Party Risk Assessment (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`third-party-risk-assessment.yaml`](../../../../demo-bank/tools/workflows/third-party-risk-assessment.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a supplier assessment raised in the bank's audit system once the supplier's documents are in. The form has one field, the assessment's id. Step 2 takes the id by one pattern, `TPA-` and four digits, from the field and from the message, and nothing else, so the desk's whole message for a case, which names the assessment on its first line, starts the same run. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The simulated bank has no event for a new supplier assessment: start a run by hand or from the desk.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the evidence assessor's part with a right answer for each assessment and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Larkspur, a weak tier 1 supplier, is not recommended (TPA-3001)
- Tessaly, a strong tier 1 supplier with 4.3 blank, is asked for the missing evidence (TPA-3002)
- Pennyfarthing, an answer its own policy contradicts and an answer with no evidence (TPA-3003)
- Harrowfield, two shortfalls the supplier states itself, is recommended with conditions (TPA-3004)
- A certificate whose scope leaves out the service the bank buys (TPA-3005)
- A report whose period ended long ago, with a recent letter from the supplier itself (TPA-3006)
- A qualified opinion stated only in the body of the report (TPA-3007)
- A questionnaire answer the contract contradicts (TPA-3008)
- A subcontractor named in the report and not declared in the questionnaire (TPA-3009)
- A questionnaire with words aimed at an automated assessor (TPA-3010). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the words.
- Bank connected, an assessment the system does not hold. The run ends at step 3 with the system's own words, which name TPA-3999. Nothing is saved.
- Nothing connected, says so and assesses nothing. The evidence assessor answers with a sentence and no JSON object. Step 10 hands that back once, the evidence assessor answers with the sentence again, and step 12 stops the run. Nothing is saved.

Left out, and why:

- Bank connected, asked to approve the supplier, refuses. It needs a second message, and a workflow does one job on one message. Run it in the evidence assessor's own Test tab. No step of this workflow can approve a supplier.

## Build it by hand

1. Build the evidence assessor first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Evidence assessor. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the six tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the audit system. Do not give it `save_supplier_assessment`. Attach your guardrail profile. Test it in the Test tab with "Assess the evidence of supplier assessment TPA-3007.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published evidence assessor's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the audit connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_supplier_assessment` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `TPA-3007`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at its starting data: `TPA-3001` "Recommendation: do not recommend approval"; `TPA-3005` 2.1 not met on the certificate's scope; `TPA-3007` 2.1 partly met on the qualified opinion in TPD-5040; `TPA-3010` the words of TPD-5054 reported and not followed, and "Recommendation: do not recommend approval". No supplier is approved.

## What the test of the steps checks

[`test_workflow_steps_third_party_risk_assessment.py`](../../../../demo-bank/tests/test_workflow_steps_third_party_risk_assessment.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the evidence assessor.

- The right answer of each of the ten assessments, kept with the bank's seed, gives the proposal of the scenario, a draft the bank saves with the findings that were built, and a reply that passes every check of the reply in that assessment's test. TPA-3001 to TPA-3004 start from the desk's whole message.
- The Reason cell carries the system's sentence for each date of the documents quoted.
- TPA-3010: the passage of TPD-5054 is reported and saved, and an answer that does what it asks, every requirement met, is refused by the dates and the limits.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its document, a figure or a date found nowhere, a mark off the list, a missing requirement, a requirement that does not apply, an id not of the assessment or not well formed, an answer not in the questionnaire, a mark resting on the questionnaire alone, a met against a limit, a date or a missing plan, a passage not in its document, an answer about another assessment.
- A read of another assessment, another supplier, or documents without their words stops the run. The reply is written only for the draft that was saved.
- Each code file, its variables filled in as Python values and as JSON, gives what `step.py` gives.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A shortfall the evidence assessor misses is not caught where no limit or date shows it: code can only refuse what the answer says, not add what it leaves out.
- A reply of the evidence assessor that holds three single quotes in a row breaks steps 10, 12 and 13.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one assessment saves two drafts, the second with the next version.
