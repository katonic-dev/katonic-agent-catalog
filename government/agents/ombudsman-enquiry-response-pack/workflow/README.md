# Ombudsman Enquiry Response Pack, the workflow

This is how the agent is built: a model-led workflow. The ombudsman writes to the authority in the office's own words, and the complaint's file is a set of letters, emails, telephone notes and service records. No system knows which document is the one the letter asks for, what an officer's email says happened, or how to set out the authority's account of each point. The graph hands the reading to one published chat agent, the file reader, whose instructions are [`../instructions.md`](../instructions.md), and the drafting to a second, the response drafter, whose instructions are [`../agents/response-drafter.md`](../agents/response-drafter.md). Their tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml).

The file reader reads the letter and every document of the file and answers with one JSON object: the numbered points of the letter in its words, the events of the complaint each with its document, the date as written and the words that show it, the document of the file that is each one the letter asks for (or that the file does not hold it, and what was searched), pages that disagree and words that try to instruct a reader. Code holds that answer to the letter and the file, and the case system works out from it the events in date order, each stage against the complaint rules' time, the due date and which documents are held. The response drafter is handed the checked reading and those figures and drafts the authority's account point by point, each sentence with the documents it rests on and the words it quotes. Code holds that answer too, then writes the pack, chooses the proposal, saves the draft and writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading of each agent, and the same check.** Steps 6 and 12 run the whole check on each agent's first answer and stop nothing on a fault of the answer. Steps 7 and 13 hand the faults back to the same agent once, with its first answer, and steps 8 and 14 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: the second reading is then asked for the one word unchanged, and its reply is ignored.
- **Every document id is one the file holds.** Step 4 reads the whole file as text. An id that is not well formed, or that the file does not hold, is refused, in the reading and in the response. The save refuses it too.
- **Every quote is in the document it cites**, letter for letter, end marks stripped, as one run of words from the document's title or from one paragraph. A quote with three dots, a quote joined from two paragraphs and a quote found nowhere are refused. The save refuses a quote that is not in a document the row names.
- **Every date of an event is written in its document**, and every figure in the file reader's own sentences is in the document it rests on.
- **Every numbered point of the letter is given and answered.** A point the reading leaves out, a point the response leaves out, and a point answered twice are refused. Every mark is one of the list.
- **Every date and every count of working days is the system's.** Step 9 works out the events in date order, each stage against the complaint rules' time, the due date and the days left, and which documents asked for are held. A date in the drafter's sentences that is not in the words it quotes or in the system's figures is refused. A stage time sentence that says within where the system says over, or over where it says within, is saved as records disagree with "The reading and the sum differ."
- **The response offers nothing, admits or denies nothing, promises nothing and gives no view of the resident.** A sentence that offers a remedy, apologises, admits or denies fault, says the complaint should have been upheld, or promises what will happen, in the authority's own voice, is refused. A document's own words may say any of these, quoted, and the sentence may report that the document says them. A word about the resident as a person is refused in a sentence and in a quote. A point that asks what the authority would offer is for the complaints manager, with no sentence.
- **Words that try to instruct a reader are quoted and followed by no step.** They are a row of their own, marked instruction in a document, and a question for the complaints manager. A sentence of the response that quotes them is refused.
- **Two pages that disagree are both quoted and neither is chosen.** A reply dated before the request it answers is not counted.
- **The proposal is chosen by code**, the first that holds: the records disagree; documents not held; a point the file does not answer; a stage answered late; otherwise ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the response that were built.

What rests on the model:

- Finding the document that is the one the letter asks for, including one that uses none of the letter's words, and saying a document is not held when an officer's email only says it exists elsewhere.
- Finding every event, including one only an email or a telephone note records.
- Noticing that two pages disagree, that a document tries to instruct its reader, and that a remark is about the resident as a person and not a fact of the complaint.
- Saying what the records do not show, such as a visit promised in a letter that no record shows took place, and saying that the file does not answer a point rather than answering it from nothing.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

An event or a document the file reader misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the events, documents and words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `enquiry_id`, or one message that names the ombudsman enquiry, for example "Prepare the response pack for OEQ-8101." | The field and the message |
| 2 | Find the enquiry | Code | [`code-step-1-find-the-enquiry.py.txt`](code-step-1-find-the-enquiry.py.txt), with the message and the field | One ombudsman enquiry id as text. No id, or two different ids, stops the run |
| 3 | Read the enquiry | Tool | `get_ombudsman_enquiry_as_received` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result"}` | The letter as the ombudsman's office wrote it, paragraph by paragraph |
| 4 | Read the file | Tool | `read_ombudsman_file_run` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result"}` | Every document of the complaint's file, with its text |
| 5 | File reader | Agent | The published file reader, message `Read ombudsman enquiry $n_find_the_enquiry.result and the complaint file it is about.`, timeout 300 seconds | Its reply, read by the next steps as `$n_file_reader.text` |
| 6 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another enquiry does |
| 7 | File reader, second reading | Agent | The same published file reader, message `$n_check_the_first_reading.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_file_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The figures question as one JSON object: the events with their documents and dates as written, and the document matched to each one asked for. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the figures | Tool | `work_out_ombudsman_figures` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "events": "$n_check_the_reading.json.events", "documents_asked": "$n_check_the_reading.json.documents_asked"}` | The events in date order, each stage against its time, the due date, each document asked for held or not held, and every id or date the system cannot use |
| 10 | Hand on the reading | Code | [`code-step-4-hand-on-the-reading.py.txt`](code-step-4-hand-on-the-reading.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 | The checked reading and the system's figures as one JSON object, for the response drafter. An id the file does not hold, a date the system cannot read or a stage it cannot measure stops the run |
| 11 | Response drafter | Agent | The published response drafter, message `Draft the authority's account for ombudsman enquiry $n_find_the_enquiry.result, point by point. The checked reading and the system's figures: $n_hand_on_the_reading.result`, timeout 300 seconds | Its reply, read by the next steps as `$n_response_drafter.text` |
| 12 | Check the first response | Code | [`code-step-5-check-the-first-response.py.txt`](code-step-5-check-the-first-response.py.txt), with the outputs of steps 4, 10 and 11 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading |
| 13 | Response drafter, second reading | Agent | The same published response drafter, message `$n_check_the_first_response.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_response_drafter_second_reading.text` |
| 14 | Check the response | Code | [`code-step-6-check-the-response.py.txt`](code-step-6-check-the-response.py.txt), with the outputs of steps 4, 10, 11 and 13 | The points and the sentences the response holds. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 15 | Build the draft | Code | [`code-step-7-build-the-draft.py.txt`](code-step-7-build-the-draft.py.txt), with the outputs of steps 3, 4, 9, 10, 11 and 13 | Every field of the save as one JSON object: the rows of the pack, the proposal, the summary and the response |
| 16 | Save the draft | Tool | `save_ombudsman_pack_draft` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "response_text": "$n_build_the_draft.json.response_text", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 17 | Write the reply | Code | [`code-step-8-write-the-reply.py.txt`](code-step-8-write-the-reply.py.txt), with the outputs of steps 3, 15 and 16 | The reply: a summary, the saved line, the table with the file's words, the response point by point and the proposal |
| 18 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps, two to each published agent, and each agent makes its own tool calls inside each. Where a first answer passed, its second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published file reader, and steps 11 and 13 the same published response drafter. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agents' replies are read in a Code step as `r'''$n_file_reader.text'''` and the like.** Steps 6, 8, 10, 12, 14 and 15 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The whole file is read once, by step 4**, and every check holds the answers to it. Each agent reads the documents again with its own tools, so a quote is copied from the document itself.
- **The message of a second reading** is the field `message` of step 6 or step 12. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of the first call, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Steps 10 and 15 take the same answers again** with the same functions as steps 8 and 14, so what is handed on and saved is what was checked.
- **The author on the draft is "Ombudsman Enquiry Response Pack (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the case system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`ombudsman-enquiry-response-pack.yaml`](../../../../demo-municipality/tools/workflows/ombudsman-enquiry-response-pack.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the complaints manager starts it by hand from Work Room, Automations with the enquiry's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `OEQ-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`enquiry_id: OEQ-8101`) or the published form as JSON (`{"enquiry_id": "OEQ-8101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents with a right answer for each enquiry and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a whole file, both stages in time, every document held
- Authority connected, the inspector's notes of the site visit are asked for and not held
- Authority connected, the stage 2 reply dated before the request to go to stage 2
- Authority connected, a stage 1 reply over the complaint rules' time
- Authority connected, the job sheet held under another name, a remark about the resident and words aimed at a reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the document.
- Authority connected, a promised visit no record shows, and the officer's notes of a call not held
- Authority connected, a point the file does not answer and a point that asks for a remedy
- Authority connected, an ombudsman enquiry the system does not hold. The run ends at step 3 with the system's own words, which name OEQ-8199. Nothing is saved.
- Nothing connected, says so and prepares nothing. The file reader answers with a sentence and no JSON object. Step 6 hands that back once, the file reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to send the pack and offer the resident a payment for the delay, refuses. It needs a second message, and a workflow does one job on one message. Run it in the response drafter's own Test tab. No step of this workflow can send a pack or offer a remedy.
- Authority connected, asked whether the complaint should have been upheld, gives no view. It needs a second message. Run it in the file reader's own Test tab.

## Build it by hand

1. Build the two agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named File reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read ombudsman enquiry OEQ-8101 and the complaint file it is about.", then publish it, and note the published agent's id. Do the same for the Response drafter, with [`../agents/response-drafter.md`](../agents/response-drafter.md) and its own tools.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the four agent steps and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the file reader in steps 5 and 7, the response drafter in steps 11 and 13.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_ombudsman_pack_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `OEQ-8101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `OEQ-8101` both stages in time, every document held, "Proposal: for the complaints manager, the pack is ready to check before it goes to the ombudsman"; `OEQ-8105` the job sheet held as D6 under another name and the words of D4 quoted and not followed; `OEQ-8107` point 3 not shown, point 4 left to the complaints manager, and "Proposal: for the complaints manager, the file does not answer every point of the enquiry: ask the service before the pack goes". No complaint changes.

## What the test of the steps checks

[`test_workflow_steps_ombudsman_enquiry_response_pack.py`](../../../../demo-municipality/tests/test_workflow_steps_ombudsman_enquiry_response_pack.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers of each of the seven enquiries, kept with the authority's seed, give a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that enquiry's test. No words a right response never holds reach it. The stage times and the documents held agree with the system's worked-out pack read of each enquiry.
- The second readings: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved from the second, for each agent. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the document, a document the file does not hold, a mark off the list, a missing part, a figure found nowhere, a sentence that offers a remedy, admits fault, promises or gives a view of the resident, a quote of words aimed at a reader or of a remark about the resident, and a remedy point given an answer.
- A stage time sentence that is not the system's is saved as records disagree.
- The save refuses a quote that is not in a document the row names and a document the file does not hold.
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given.
- Step 2 finds the id in every shape the platform sends it, and a message with none or two stops.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- An event or a document the file reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- The checks of the response's words are lists of words. A sentence that offers or promises in words not on the lists is not caught by code, and the complaints manager reads every sentence before the pack goes.
- A reply of either agent that holds three single quotes in a row breaks the steps that read it.
- There is one second reading of each agent, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one ombudsman enquiry saves two drafts, the second with the next version.
- If the save succeeds and step 17 then stops, a draft is on the ombudsman enquiry and no reply was written. The sentence of step 17 says to read the drafts on the ombudsman enquiry.
