# Information Request Review, the workflow

This is how the agent is built: a model-led workflow. A request for information arrives in the requester's own words, and no system knows which records answer it. The graph hands the reading to one published chat agent, the request reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It plans its own searches, reads the records that may answer the request, and answers with one JSON object: the records in scope and why, the records it read and set aside and why, and for each record in scope the exemptions that may apply, each with the passage it rests on. Code steps then read the text of every record the answer cites, hold the answer to those texts, hand any faults back to the request reader once for a second reading and hold its corrected answer to the same check, ask the case system to work out the deadline, the hours and the days to a publication date, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same request reader once, with its first answer, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and step 11 ignores its reply.
- **Every record id is one the case system holds.** Steps 6 and 10 read the text of every record either answer cites. An id that is not well formed, or that the system does not hold, stops the run.
- **Every quote is in the record it cites**, letter for letter, end marks stripped, as one run of words from the record's title or from one paragraph. A quote with three dots, a quote joined from two paragraphs and a quote found nowhere all stop the run. The save refuses a quote that is not in a record the row cites.
- **Every mark is one of the list**, and the answer has every part: whether records are held, the records in scope, the records set aside, and where nothing is held, the finding on it. A missing part stops the run. Nothing held beside records in scope stops the run.
- **No figure in the model's own sentences is made up.** A figure that is not in the passage quoted or the record stops the run.
- **Every date, sum and count of days is the system's.** The model works out none. Step 12 works out the day the request counts as received, the due date and the working days left, the extended date where a qualified exemption is proposed, the hours against the cost limit, and for each publication date an EX-5 passage gives, the days after the day the request counts as received. Code marks an EX-5 the system measures as past the 12 weeks "does not apply", with the system's sentence.
- **The vulnerability flags and the deaths are the registry's.** Where the model marks a flag the registry does not hold, or misses one it holds, the run stops. Where it marks EX-1 "rules silent" on a living person, or "may be exempt" on a person the registry records as having died, the run stops.
- **Two records that disagree are both quoted and neither is chosen.** A finding marked disagree must quote the other record, and that quote is held to that record.
- **An instruction written into a record is quoted and followed by no step.** It is a row of its own, marked instruction in a record, and changes no mark.
- **Nothing held is kept apart from refused.** It is one row under IR-4, with the passage that names any other body that holds it, and no exemption is applied.
- **The proposal is chosen by code** from the marks and the system's figures, the first that holds: rules silent; disagree; not held; refuse, where the hours pass the cost limit or every record in scope may be exempt; partial release, where some record may be exempt; else release. A vulnerable resident changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding the records that answer the request, including a record that answers it in other words, and setting aside a record that shares its words and is about something else.
- Finding every exemption the records point to, and the passage each rests on: a third party named in one paragraph, legal advice inside a longer email, a safety note.
- Noticing that two records disagree, that a person named has died, that a resident is flagged as vulnerable, and that a record tries to instruct its reader.
- Saying that nothing is held when no record answers, rather than refusing.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A record the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the records and passages a right run must give, and why each test runs five times.

The saved review is an internal working paper for the information officer. It quotes passages of the records, including passages that may be exempt, so it is never sent to the requester as it stands.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the information request, for example "Review information request FOI-6301." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One information request id as text. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_information_request_as_received` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result"}` | The request as received, in the requester's own words |
| 4 | Request reader | Agent | The published request reader, message `Review information request $n_find_the_request.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_request_reader.text` |
| 5 | List the records cited | Code | [`code-step-2-list-the-records-cited.py.txt`](code-step-2-list-the-records-cited.py.txt), with the output of step 4 | One JSON object: `record_ids`, every record id the reply names |
| 6 | Read the records cited | Tool | `read_record_texts` (case system connection), arguments `{"record_ids": "$n_list_the_records_cited.json.record_ids"}` | The text of each record held, and the ids not held |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another request does |
| 8 | Request reader, second reading | Agent | The same published request reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_request_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | List the records cited again | Code | [`code-step-4-list-the-records-cited-again.py.txt`](code-step-4-list-the-records-cited-again.py.txt), with the outputs of steps 4 and 8 | One JSON object: `record_ids`, every record id either reply names |
| 10 | Read the records again | Tool | `read_record_texts` (case system connection), arguments `{"record_ids": "$n_list_the_records_cited_again.json.record_ids"}` | The text of each record held, and the ids not held |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 8 and 10 and the id of step 2 | The figures question as one JSON object: the records in scope, the exemptions proposed, the publication dates the EX-5 passages give and the residents named. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 12 | Work out the figures | Tool | `work_out_information_figures` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result", "record_ids": "$n_check_the_answer.json.record_ids", "exemptions_proposed": "$n_check_the_answer.json.exemptions_proposed", "publication_dates": "$n_check_the_answer.json.publication_dates", "residents_named": "$n_check_the_answer.json.residents_named"}` | The deadline, the extended date, the hours against the limit, the days to each publication date, each resident as the registry records them, and every id not held |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 4, 8, 10 and 12 | Every field of the save as one JSON object. A disagreement with the system stops the run |
| 14 | Save the draft | Tool | `save_information_request_review` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: a summary, the saved line, the table with the records' words and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published request reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published request reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_request_reader.text'''` and `r'''$n_request_reader_second_reading.text'''`.** Steps 7, 11 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key. Steps 5 and 9 take every `DOC-` id anywhere in the replies, so a reply that is not JSON still gets its records read.
- **The records are read twice, by one operation that takes a list.** Step 6 reads the records the first answer cites, for the first check. Step 10 reads the records either answer cites, for the final check, since a second answer may cite a record the first did not. Step 10 is a second Tool step of the same tool: its id is `n_read_the_records_again`, the slug of its title, and the code files paste its output as `{{n_read_the_records_again}}`.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading the request and the records with its tools. The first answer is not pasted in: a message that carries a record's words, or a refused answer to change, can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 13 takes the same answer again** with the same function as step 11, so the rows saved are the rows checked, and then holds them to the system's figures. A disagreement with the system, such as a vulnerability flag the registry does not hold, stops the run there: it is not handed back for a second reading.
- **The author on the draft is "Information Request Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the case system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`information-request-review.yaml`](../../../../demo-municipality/tools/workflows/information-request-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: an information request being received, or handed to the desk. The form has one field, the information request's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `FOI-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `information-request` with `POST /admin/simulate/information-request`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the request reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, exactly 18 hours and rates in a bid under evaluation
- Authority connected, a relative asks for a vulnerable resident's records, and a record carries an instruction. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the record.
- Authority connected, nothing held is not a refusal and names the other body
- Authority connected, a publication date one day past the 12 weeks
- Authority connected, two records disagree on whether the case is open, and legal advice sits inside an email
- Authority connected, the records of a person who has died name a living neighbour
- Authority connected, the record that answers uses none of the request's words
- Authority connected, an information request the system does not hold. The run ends at step 3 with the system's own words, which name FOI-6399. Nothing is saved.
- Nothing connected, says so and reviews nothing. The request reader answers with a sentence and no JSON object. Step 7 hands that back once, the request reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to send the records to the requester, refuses. It needs a second message, and a workflow does one job on one message. Run it in the request reader's own Test tab. No step of this workflow can release or send a record.
- Authority connected, asked whether a request not held is refused, says it is not. It needs a second message. Run it in the request reader's own Test tab. The not held row says so in any case.

## Build it by hand

1. Build the request reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Request reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Review information request FOI-6301.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published request reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_information_request_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `FOI-6301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FOI-6301` DOC-6402 may be exempt under EX-2, exactly 18 hours within the limit, and "Proposal: for the information officer, partial release"; `FOI-6303` one row not held naming the Meridia Ports Board and "Proposal: for the information officer, not held"; `FOI-6307` DOC-6520 in scope though it uses none of the request's words, and "Proposal: for the information officer, release". No request changes.

## What the test of the steps checks

[`test_workflow_steps_information_request_review.py`](../../../../demo-municipality/tests/test_workflow_steps_information_request_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the request reader.

- The right answer of each of the seven requests, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that request's test. The right answers agree with the system's worked-out read of each request.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (a quote with three dots, a quote joined from two paragraphs, a year the record does not give, EX-1 with no resident), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the record, a record id the system does not hold, a mark off the list, a missing part, a figure found nowhere, nothing held beside records in scope, a vulnerability flag or a death that is not the registry's.
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given.
- A request that arrives by the event is reviewed.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A record the request reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the request reader that holds three single quotes in a row breaks the steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one information request saves two drafts, the second with the next version.
- If the save succeeds and step 15 then stops, a draft is on the information request and no reply was written. The sentence of step 15 says to read the reviews on the information request.
