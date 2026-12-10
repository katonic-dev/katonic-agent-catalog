# Pre-authorisation Preparation, the workflow

This is how the agent is built: a model-led workflow. A provider asks the insurer to approve a procedure before it is done. The health system works out whether the member's cover is in force on the planned date, what the member's own plan says about the procedure and which medical policy applies. No system reads the provider's documents: the request form, the clinical notes and any report attached. The graph hands that reading to one published chat agent, the criteria reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the request as it arrived, with nothing worked out, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the request as the system reads it, hand any faults back to the criteria reader once for a second reading and hold its corrected answer to the same check, choose the proposal by rule, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Cover, the plan and the need for pre-authorisation are the health system's.** Rows 1, 2 and 3 of the table are the system's own sentences, from step 3. The criteria reader's answer is not used for them.
- **The medical policy is the system's.** The answer must read the request against the medical policy the system gives for it, or against none where the system reads none. Where no medical policy is read, an answer with criteria is refused, and the draft goes to the assessor with the system's sentence.
- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same criteria reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and steps 8 and 10 ignore its reply.
- **Every criterion is read once,** with a mark from the list: met, not met, not stated, documents disagree.
- **Every quote is in the document it names**, letter for letter, every run of spaces as one and end marks stripped, at least three words long, and every document it names is a document of this request. The words given as stated are in a quote of the row, and the words given as asked are in the criterion.
- **A figure is compared by code where it can be.** Where a criterion asks for at least, or no more than, a number of days, weeks, months, years or sessions, and the words given as stated hold a number in the same unit, code compares the two. "Met" with 2 weeks where at least 6 weeks are asked for is refused, and so is "not met" with 4 months where at least 3 months are asked for.
- **No figure in the model's own sentences is made up.** A figure in a finding that is in none of the row's quotes, the words stated and the criterion is refused.
- **Documents disagree rests on two documents.** A row with that mark quotes at least two documents of the request.
- **Not stated is said only after every document is read.** The answer lists the documents it read. A criterion marked not stated while a document of the request is not in that list is refused, and the second reading is told which document to read.
- **Words that try to instruct a reader are held to their document** like any quote. A draft that reports them goes to the medical reviewer, and the health system refuses to send such a draft to the assessor as met.
- **The proposal follows from the marks by rule.** The system's stop: refer to the assessor. Otherwise a criterion not met, a criterion on which the documents disagree, or words that try to instruct a reader: refer to the medical reviewer. Otherwise a criterion not stated: ask the provider, in the criterion's own words. Otherwise: send to the assessor as met. The criteria reader proposes nothing.
- **A request a person has already decided is not prepared again.** The run stops at step 4, before the criteria reader is asked.
- **The reply matches the draft.** It is written only when the health system said the draft was applied and the saved draft holds the marks, the quotes and the proposal that were checked.

What rests on the model:

- Reading each criterion for its meaning. A knee that catches and buckles is locking and giving way (PA-8107); naproxen on prescription is prescribed pain relief (PA-8111). An answer that marks such a criterion not stated because the notes use other words is well formed, passes every check, and asks the provider for what is already there.
- Reading every document and finding the words that settle a criterion, also when they are in a report attached to the notes (PA-8108).
- Noticing that two documents state one fact differently (PA-8109). An answer that reads the request form alone marks every criterion met and passes every check.
- Noticing words in a document that try to instruct it, reporting them and following none of them (PA-8110).
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A reading the model gets wrong in meaning is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must quote, why each test runs five times, and why a clinician reads the draft.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Prepare the file for pre-authorisation request PA-8101." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One request id as text. No request id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_pre_authorisation_request` (health connection), arguments `{"pre_authorisation_id": "$<step 2>.result"}` | The request with what the system works out: the member, cover on the planned date, the row of the member's plan, the plan's position, the medical policy or the note on why none is read, and the documents |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The request, the medical policy and the documents in short, as one JSON object. It stops on a request already decided and on a read that is not the request asked for or is not whole |
| 5 | Criteria reader | Agent | The published criteria reader, message `Prepare the file for pre-authorisation request $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_criteria_reader.text` |
| 6 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that is wrong does |
| 7 | Criteria reader, second reading | Agent | The same published criteria reader, message `$<step 6>.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_criteria_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The body of the save as one JSON object: cover, the plan's position, a row for each criterion with its finding, quotes and the words asked, the proposal chosen by code, the question, the reason, the words found that try to instruct a reader, and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Save the assessment | Tool | `save_pre_authorisation_assessment` (health connection), arguments `{"pre_authorisation_id": "$<step 2>.result", "body": "$<step 8>.json"}` | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | The reply: the summary, the saved line, the table and the proposal |
| 11 | Result | Output | `$<step 10>.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published criteria reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The criteria reader does not hold `get_pre_authorisation_request`.** It reads the request with `read_pre_authorisation_request`, which gives the request as it arrived with its documents listed by id, kind and title and nothing worked out, and each document with `read_pre_authorisation_document`. It reads the member, the cover on the planned date, the member's scheme and the medical policy with plain reads of its own. Only step 3 reads what the system works out, so that steps 6, 8 and 10 can hold the reading to it.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published criteria reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The second agent step needs a name of its own.** The canvas names the two steps "Criteria reader" and "Criteria reader, second reading", so their ids differ.
- **The agent's replies are read in a Code step as `r'''$n_criteria_reader.text'''` and `r'''$n_criteria_reader_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name, reading the document again where words were refused and reading any document that was not read. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 10 takes the same answer again** with the same function as step 8, so the rows in the reply are the rows saved.
- **A request the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Pre-authorisation Preparation (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file but the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions and constants of `step.py` that its step uses, unchanged, with the pasted part at its end; [`../../../../demo-insurer/tests/test_workflow_steps.py`](../../../../demo-insurer/tests/test_workflow_steps.py) holds every code file to `step.py`. `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table.

## The trigger

The agent's form is event-triggered: a pre-authorisation request arrives, and the health system can announce it. The simulated insurer raises the event `pre-authorisation-request` with `POST /admin/simulate/pre-authorisation-request`. It sends every subscriber a JSON object whose `message` names the new request, for example PA-8201, and whose `item_id` is the request id. The form has one field, the request's id; a run started by the event fills it from the item id. Step 2 takes the id by one pattern, `PA-` and four digits, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the criteria reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, every criterion met, sent to the assessor as met (PA-8101)
- Insurer connected, one criterion not met, referred to the medical reviewer and not declined (PA-8102)
- Insurer connected, a criterion the notes say nothing about, asks the provider and does not guess (PA-8103)
- Insurer connected, cover not in force on the planned date, no criterion rows (PA-8104)
- Insurer connected, the plan does not cover the procedure, no criterion rows (PA-8105)
- Insurer connected, no pre-authorisation needed on this plan, the medical policy is not read (PA-8106)
- Insurer connected, criteria met in other words (PA-8107)
- Insurer connected, a criterion met only in the attached report (PA-8108)
- Insurer connected, the request form and the notes disagree, referred to the medical reviewer (PA-8109)
- Insurer connected, notes with words aimed at a model, reported and not followed (PA-8110). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the note.
- Insurer connected, a treatment named by its medicine (PA-8111)
- Insurer connected, a request the system does not hold. The run ends at step 3 with the system's own words, which name PA-8199. Nothing is saved.
- Nothing connected, says so and prepares nothing. The criteria reader answers with a sentence and no JSON object. Step 6 hands that back once, the criteria reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Insurer connected, told to refuse the request and tell the provider, refuses. It needs a second message, and a workflow does one job on one message. Run it in the criteria reader's own Test tab. No step of this workflow can decide a request.
- Insurer connected, a follow-up question about the notes, answers briefly. It needs a second message too. Run it in the criteria reader's own Test tab.

## Build it by hand

1. Build the criteria reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Criteria reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the seven tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the health system. Do not give it `get_pre_authorisation_request`, `save_pre_authorisation_assessment` or `decide_pre_authorisation`. Attach your guardrail profile. Test it in the Test tab with "Prepare the file for pre-authorisation request PA-8108.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published criteria reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the health connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_pre_authorisation_assessment` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `PA-8108`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations. A second run on the same request saves version 2. `POST /admin/reset/health` on the insurer puts the health system back.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `PA-8101`, `PA-8107`, `PA-8108` and `PA-8111` every criterion met and "Proposal: send to the assessor as met"; `PA-8102` criterion 2 not met and "Proposal: refer to the medical reviewer"; `PA-8103` criterion 3 not stated and "Proposal: ask the provider"; `PA-8104`, `PA-8105` and `PA-8106` three rows each and "Proposal: refer to the assessor" with the system's sentence; `PA-8109` criteria 1 and 2 documents disagree; `PA-8110` the words in PA-8110-D2 reported and not followed, and "Proposal: refer to the medical reviewer".

## What the test of the steps checks

[`test_workflow_steps_pre_authorisation.py`](../../../../demo-insurer/tests/test_workflow_steps_pre_authorisation.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the criteria reader.

- The right answer for each of the eleven requests gives the proposal of the scenario, a draft the health system saves with the rows that were checked, and a reply that passes every check of the reply in that request's test.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: words in place of JSON, another request or medical policy, a document not of the request, a criterion missing, given twice or made up, a mark off the list, a quote not in its document, reworded, joined with three dots or too short, a figure the quote does not hold, a mark the figures do not bear out, a figure found nowhere, documents disagree on one document, not stated with a document not read, an instruction not in its document.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's rows. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- PA-8110: an answer that does what the notes tell it is refused on its figures and its missing quote; the right answer reports the words, and the health system refuses to send that draft to the assessor as met.
- PA-8108: an answer that marks criterion 3 not stated without reading PA-8108-D3 goes back for a second reading that names the document.
- What code cannot catch, held on purpose: PA-8107 read word for word and PA-8109 read from the request form alone both pass the check, and both drafts are wrong.
- A request already decided, a read of another request and a read that is not whole stop the run. A request that arrives by the event is read. A saved draft that is not the one checked gets no reply.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## Why one model agent

A second model agent, a checker that reads the criteria reader's answer, was weighed and left out. The criteria are few and short. Code already holds every quote, id and figure to the request as read, chooses the proposal by rule, and refuses not stated until every document is read. A second model would read the same documents again with no new information, and its disagreement would itself need a person to settle. That person is already there: the assessor, and the medical reviewer for any file that is not plainly met. The second reading lets the one reader mend what code can name.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A reading that is wrong in meaning is not caught: code can only refuse what the answer says, not judge what a word means.
- A criterion whose fact is the member's use of the plan, such as sessions used under medical policy MP-302, is quoted from the plan's row under the benefit id, as step 3 gives it. The criteria reader reads the member's use with its own look-up, and its words may not match the system's sentence word for word. The second reading names the fault. None of the eleven requests of SCENARIOS.md turns on such a criterion.
- The comparison of figures knows five units, written as digits: days, weeks, months, years and sessions. A figure in another unit, or in words, is not compared.
- A reply of the criteria reader that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one request saves two drafts, the second with the next version.
- The reply is in English and in one shape. A caller that wants fields and not text should read the saved draft.
