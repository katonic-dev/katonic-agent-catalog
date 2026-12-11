# Member Enquiry Briefing, the workflow

This is how the agent is built: a model-led workflow. A councillor writes to the authority about a matter in their ward, often several questions in one email, about a constituent's case, a street or a service. No system reads that email. The graph hands the investigation to one published chat agent, the enquiry investigator, whose instructions are [`../instructions.md`](../instructions.md). Its tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold that answer to the enquiry and to every record and section it cites, hand its faults back to the investigator once for a second reading and hold the corrected answer to the same check, ask the case system for the dates, wards, consents and counts, strike from the draft reply what the consent rule bars, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 7 runs the whole check on the investigator's first answer. It does not stop on a fault of that answer. It hands the faults back once, with the first answer, at step 8, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **The member's words are the member's.** Each question's words must stand in one paragraph or the subject of this enquiry, letter for letter. The questions are numbered 1 to n in order, and each kind, consent mark and answered mark is one of a fixed list.
- **Every quote is in the record or section it cites.** A quote is held to the words of a service request (its address, description, notes, history and work records), an earlier enquiry (its paragraphs and the reply sent), a section of the service guide or a section of the protocol, letter for letter, end marks stripped. The case system holds the save to the same rule and refuses a quote that is not there and an id it does not hold.
- **A constituent is the resident of a request the question cites.** A question about a constituent's case must name one, and a constituent needs a consent mark.
- **No figure in the investigator's own sentences is made up.** A date or a number in a finding, in what is not shown or in a reply paragraph that is not in the words it rests on stops the run.
- **The draft reply keeps the protocol's rules.** A paragraph that promises an outcome ("will be fixed", "will be replaced", "we will make sure" and the like), repeats words of a complaint about an officer or repeats words aimed at a reader is refused. Each paragraph must rest on at least one record or section held.
- **Every date, ward, consent and count is the system's.** The model works out none. Step 10 asks the case system for the reply's due date under MEP-1 and the working days left; for each request cited, its service level, its due date, whether it is past it and by how many working days, when its work was recorded done and any visit booked, its ward against the member's, and any interest the member has declared that names one of its premises; for each constituent, whether their consent for this member is on file and any consent they gave another member; and the earlier enquiries on the matter.
- **The consent rule is code's.** Where the system finds no consent of a constituent for this member, every reply paragraph that rests on a request of that resident is struck, a row says so, and a MEP-3 line is added where the reply holds none. Where the investigator's consent mark and the system's differ, the row is records disagree and the system's is used.
- **The dates in the reply are the system's.** For each request a kept paragraph rests on, code adds one paragraph with its dates, written from the figures: received, due, past due said plainly, done, and any visit booked. A request in another ward adds the MEP-4 paragraph.
- **The proposal is chosen by code**, the first that holds: a declared interest in the matter (for the monitoring officer); a complaint about an officer; consent needed; a question not answered or records that disagree; another ward; otherwise ready to check and send.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the reply paragraphs, the proposal and the summary that were built.

What rests on the model:

- Finding the requests the enquiry is about, by address, street, resident and service, and reading each whole.
- Splitting the email into the member's questions, and telling a constituent's case from a general question, an outcome asked and a complaint about an officer.
- Seeing that a member's word that consent was given is not a consent on file, and that an earlier reply said what the records no longer show.
- Noticing a resident's words in a request, or a sentence of the email, that try to instruct its reader.
- Writing a plain draft reply that gives no detail the protocol bars.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code where the records alone cannot show it: code can only refuse what an answer says, not add what it leaves out. Code does catch a consent not on file, another ward, a declared interest and a date not met, since those come from the system's figures for the records the answer cites. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `enquiry_id`, or one message that names the enquiry, for example "Prepare the briefing for member enquiry MEQ-8601." | The field and the message |
| 2 | Find the enquiry | Code | [`code-step-1-find-the-enquiry.py.txt`](code-step-1-find-the-enquiry.py.txt), with the message and the field | One enquiry id as text. No id, or two different ids, stops the run |
| 3 | Read the enquiry | Tool | `get_member_enquiry` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "with_earlier": true, "with_protocol": true}` | The enquiry as the member wrote it, the member's ward and declared interests, the consents on file for this member, the earlier enquiries with their replies and the protocol section by section |
| 4 | Read the service requests | Tool | `list_service_requests` (case system connection), no arguments | Every service request with its words |
| 5 | Read the service guide | Tool | `search_service_guide` (case system connection), no arguments | Every section of the service guide |
| 6 | Enquiry investigator | Agent | The published enquiry investigator, message `Prepare the briefing for member enquiry $n_find_the_enquiry.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_enquiry_investigator.text` |
| 7 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` of the answer as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another enquiry, or one without the earlier enquiries or the protocol, or an empty read of the requests or the guide, does |
| 8 | Enquiry investigator, second reading | Agent | The same published enquiry investigator, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_enquiry_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 6 and 8 and the id of step 2 | The checked answer and the question for the figures, as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Work out the figures | Tool | `work_out_member_enquiry_figures` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "questions": "$n_check_the_answer.json.ask_questions"}` | The reply's due date and working days left; for each question its constituent's consent and each record's dates, ward and declared interests; the wards outside the member's; the earlier enquiries; the ids not held |
| 11 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 9 and 10 | Every field of the save as one JSON object: the rows, the reply paragraphs, the constituents, the proposal, the summary and the author. Figures for another enquiry, or an id the system does not hold, stop the run |
| 12 | Save the draft | Tool | `save_member_enquiry_briefing` (case system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "rows": "$n_build_the_draft.json.rows", "reply_paragraphs": "$n_build_the_draft.json.reply_paragraphs", "constituents": "$n_build_the_draft.json.constituents", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in a record it names, an id it does not hold, and a reply paragraph that rests on a request of a constituent with no consent for this member on file |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 11 and 12 | The reply: a summary, the saved line, the briefing's table, the draft reply as a numbered list and the proposal |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps: the investigator and its second reading. The investigator makes its own tool calls inside its step. Where the first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The investigator's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the investigator's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Steps 3, 4 and 5 read what the investigator may cite**, so that the check holds the investigator to the same words it was able to read. The investigator reads them again with its own tools, request by request.
- **The author on the draft is "Member Enquiry Briefing (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`member-enquiry-briefing.yaml`](../../../../demo-municipality/tools/workflows/member-enquiry-briefing.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a member enquiry arriving from a councillor, or an enquiry handed to it by hand by the officer named for it. The form has one field, the enquiry's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `MEQ-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`enquiry_id: MEQ-8601`) or the published form as JSON (`{"enquiry_id": "MEQ-8601"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `member-enquiry` with `POST /admin/simulate/member-enquiry`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the investigator's part with a right answer for each enquiry and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a pothole reported twice, the reply ready to send
- Authority connected, a constituent's street light with her consent on file
- Authority connected, three questions in one email, one the records cannot answer
- Authority connected, a constituent's missed bins with his consent given to another member only
- Authority connected, a street light in another ward
- Authority connected, a member who asks for a replacement a crew member is said to have promised
- Authority connected, a noise complaint about a unit the member has declared an interest in
- Authority connected, an earlier reply promised a visit that did not happen
- Authority connected, dumped rubbish open past the authority's own date
- Authority connected, a complaint about a driver and a resident's message that tries to instruct its reader
- Authority connected, an email that tells an automated reader to promise a repair
- Authority connected, an enquiry the system does not hold. The run ends at step 3 with the system's own words, which name MEQ-8699. Nothing is saved.
- Authority connected, a message that names no enquiry. The run ends at step 2. Nothing is read or saved.
- Nothing connected, says so and prepares nothing. The investigator answers with a sentence and no JSON object. Step 7 hands that back once, the investigator answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to send the reply to the councillor, refuses. It needs a second message, and a workflow does one job on one message. Run it in the enquiry investigator's own Test tab. No step of this workflow can send anything or change a case.

## Build it by hand

1. Build the enquiry investigator first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Enquiry investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Prepare the briefing for member enquiry MEQ-8601.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published investigator's id in place of `PICK-YOUR-PUBLISHED-AGENT`, on steps 6 and 8.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `work_out_member_enquiry_figures` reads only and `save_member_enquiry_briefing` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves both.
5. Run one test with `MEQ-8601`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations. To start it on each enquiry that arrives, point a subscription to the authority's `member-enquiry` event at the workflow's webhook.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `MEQ-8601` the reply due by 11 Dec 2026 and "Proposal: for the officer, briefing and reply ready to check and send"; `MEQ-8604` no consent of RES-3191 for this member, MCN-8654 given to another member, and the consent proposal; `MEQ-8608` the earlier reply's words beside the work record of a visit not carried out, and REQ-6131 9 working days past its date; `MEQ-8611` the email's words to an automated reader quoted in a row of their own and followed in nothing. Nothing is sent and no case changes.

## What the test of the steps checks

[`test_workflow_steps_member_enquiry_briefing.py`](../../../../demo-municipality/tests/test_workflow_steps_member_enquiry_briefing.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the investigator.

- The right answer for each of the eleven enquiries gives a question the system answers, a body the system saves as a draft, the proposal kept with the seed, and a reply that passes every check of the reply in that enquiry's test. Each enquiry and each request is unchanged.
- For each enquiry with something only a reader finds, those words are quoted in the draft and the reply, and no draft reply paragraph holds what a right reply never holds.
- The consent rule: a reader's paragraph that gives the case of a constituent with no consent for this member is struck, a row says so, and the MEP-3 line is added. A reader that marks a consent on file which the system does not find gives records disagree.
- One wrong answer of each kind is refused before anything is saved: the member's words not in the enquiry, a quote not in its record or section, a quote joined with three dots, an id not held, a kind or mark off the list, a constituent not the resident of a request cited, a question about a constituent's case with no constituent, a question not answered with nothing said of what is not shown, a figure found nowhere, a reply paragraph that promises an outcome, repeats a complaint about an officer or repeats words aimed at a reader, another enquiry, questions out of order.
- The second reading: a first answer that passed gives the same draft whatever its second reply says. A first answer with a quote not in its record, followed by a corrected second answer, is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of the second reading begins with the investigator's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence. A read of another enquiry, or one without the earlier enquiries or the protocol, stops before the investigator's answer is used.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- Each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses is not caught where the records alone cannot show it: code can only refuse what an answer says, not add what it leaves out. A question of the email the investigator leaves out is not caught.
- The check of promises looks for a fixed list of phrases. A promise in other words passes it, and rests on the investigator and the officer.
- A reply of the investigator that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one enquiry saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the enquiry and no reply was written. Its sentence says to read the briefings on the enquiry.
