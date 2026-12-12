# Disclosure Redaction Proposal, the workflow

This is how the agent is built: a model-led workflow. It starts where Information Request Review stops, from the review saved on an information request, which puts some records in scope and sets others aside. No system knows which words of those records are exempt. The graph reads the review, the pages of every record in scope and the exemptions section by section, and hands the reading to one published chat agent, the redaction reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads every page with the exemptions and the authority's redaction guidance, and answers with one JSON object: the passages to redact, each with its exact words, its page and the section it rests on, the passages it considered and leaves, the people it cannot place as junior or senior, and any text that tries to instruct its reader. Code steps hold the answer to the pages and the sections, hand any faults back to the redaction reader once for a second reading and hold its corrected answer to the same check, ask the case system where each passage stands and for the counts, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The review comes first.** Step 4 takes the latest review saved on the request. Where no review is saved, or the review puts no record in scope, the run stops there and nothing is read for redaction or saved. The save refuses a request with no review as well.
- **Only the records in scope are read, and a record set aside is never proposed on.** A passage on a record the review set aside, or on a record outside its scope, stops the run, and the save refuses it.
- **Every passage is on its page**, letter for letter, end marks stripped, as one run of words from one paragraph of one page. Words with three dots, words joined from two paragraphs, a page the record does not have and words found nowhere all stop the run. The save refuses words that are not on the page its row names.
- **Every section is one the system holds**, and is a section of an exemption that applies to a passage. An exemption about a whole record or the request (EX-3, EX-5, EX-6, EX-7) is never the section of a passage proposed. The words quoted as the basis are in that section.
- **The public interest test is quoted, never weighed.** A passage under a qualified exemption (EX-2, EX-3, EX-4) must quote words of that exemption's public interest test, and those words are held to it. A passage under any other exemption quotes none.
- **One second reading, and the same check.** Step 8 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 9 hands the faults back to the same redaction reader once, with its first answer, and step 10 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 9 is then asked for the one word unchanged, and step 10 ignores its reply.
- **No figure in the model's own sentences is made up.** A figure that is not in the passage, the page or the section quoted stops the run.
- **Where each passage stands and the counts are the system's.** Step 11 says, for each passage, the characters of the page it covers, where the same words stand elsewhere in the records in scope and are not proposed, which names on it the system lists as disclosed, and which words are already published. It counts the passages and pages for each exemption. The model works out none of these.
- **The system's findings change the mark, not the reading.** A passage that holds a name the system lists as disclosed is saved as disagree, with the system's sentence. Words already published are marked already public. Words that also stand unproposed elsewhere are marked so, with where. The model's passage is kept in each case, for the information officer to settle.
- **An instruction written into a page is quoted and followed by no step.** It is a row of its own, marked instruction in a document, and changes no other row.
- **The proposal is chosen by code** from the passages proposed: a public interest test is needed where any passage is under a qualified exemption; else passages are marked for redaction where any is proposed; else nothing is marked.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding every passage to redact on every page: a name in a signature block and in a forwarded message, a first name alone, initials, a detail that points to a person without naming them.
- Proposing the fewest words: the rates and not the sentence, the legal advice and not the email.
- Telling a junior member of staff from a senior one where the page says so, and listing a person it cannot place.
- Leaving a passage the review flagged where the guidance says it is not redacted: already published, a person who has died, an exemption about the whole record.
- Noticing text in a page that tries to instruct its reader, and following none of it.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A passage the model misses is not caught by code, except where the same words stand unproposed elsewhere in the records in scope. That is why each test of [`../tests.yaml`](../tests.yaml) names the passages a right run must give, and why each test runs five times.

The saved proposal is an internal working paper for the information officer. It quotes the passages proposed for redaction, so it is never sent to the requester as it stands.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the information request, for example "Propose the redactions for information request FOI-6321." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One information request id as text. No id, or two different ids, stops the run |
| 3 | Read the review | Tool | `list_information_request_reviews` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result"}` | The reviews saved on the request, oldest first. A request the system does not hold stops the run with the system's own words |
| 4 | List the records in scope | Code | [`code-step-2-list-the-records-in-scope.py.txt`](code-step-2-list-the-records-in-scope.py.txt), with the output of step 3 and the id of step 2 | One JSON object: `record_ids`, the records the latest review puts in scope. No review, or no record in scope, stops the run |
| 5 | Read the pages | Tool | `read_record_pages` (case system connection), arguments `{"record_ids": "$n_list_the_records_in_scope.json.record_ids"}` | Every page of each record in scope, paragraph by paragraph |
| 6 | Read the exemptions | Tool | `get_exemption_sections` (case system connection), arguments `{}` | Every section of every exemption as text, with the public interest tests |
| 7 | Redaction reader | Agent | The published redaction reader, message `Propose the redactions for information request $n_find_the_request.result.`, timeout 300 seconds | Its reply, read by the next steps as `$n_redaction_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 5, 6 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run |
| 9 | Redaction reader, second reading | Agent | The same published redaction reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_redaction_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5, 6, 7 and 9 and the id of step 2 | The figures question as one JSON object: `passages`, each passage proposed and each passage left. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 11 | Work out the figures | Tool | `work_out_redaction_figures` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result", "passages": "$n_check_the_answer.json.passages"}` | For each passage, where it stands on its page, where the same words stand unproposed, the names the system lists as disclosed and what is already published; the counts for each exemption; every id not held |
| 12 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5, 6, 7, 9 and 11 | Every field of the save as one JSON object. Figures that do not answer the passages asked stop the run |
| 13 | Save the draft | Tool | `save_redaction_draft` (case system connection), arguments `{"information_request_id": "$n_find_the_request.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version and the version of the review it rests on |
| 14 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 12 and 13 | The reply: a summary, the saved line, the table and the proposal |
| 15 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published redaction reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 7 and 9 call the same published redaction reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_redaction_reader.text'''` and `r'''$n_redaction_reader_second_reading.text'''`.** Steps 8, 10 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The pages are read once, before the redaction reader.** The records in scope are fixed by the saved review, so the graph knows them before the model answers. Every passage of either answer is held to those pages.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 7, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 12 takes the same answer again** with the same function as step 10, so the rows saved are the rows checked, and then holds the figures to them: figures for another request, for other passages or with an id not held stop the run there.
- **The rows.** The first row records the version of the review the proposal rests on. Then, for each record in scope in the review's order, its passages proposed and left, its people not placed and its instructions, by page and by place on the page, or one row nothing to redact. Then one row for each record the review set aside, and last the system's counts. The marks are to redact, disagree, already public, also stands unproposed, leave as it is, senior or junior unclear, instruction in a document, nothing to redact, set aside by the review and recorded.
- **The author on the draft is "Disclosure Redaction Proposal (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the case system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`disclosure-redaction-proposal.yaml`](../../../../demo-municipality/tools/workflows/disclosure-redaction-proposal.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The workflow is started by hand, from Work Room, Automations, with the form. It has one field, the information request's id; step 2 takes the id by one pattern, `FOI-` and four digits, from anywhere in the message and the field. The authority raises no event when a review is saved, so the hand-off from Information Request Review is the information officer's next step: once the review is saved and read, start this workflow with the same request id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the redaction reader's part with a right answer for each request and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Review saved, the hand-off proposes the three rates and nothing on the invoices
- Review saved, a resident's name, address and telephone, the visit times, and a record that carries an instruction. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the record.
- Review saved, a publication date the system measured out, nothing to redact
- Review saved, legal advice in a longer email and an investigation the records disagree on
- Review saved, a late father's records, a neighbour's name and a key safe code
- Authority connected, a forwarded chain, a signature, a first name, legal advice quoted in an email and a resident pointed to by job title
- Authority connected, a value already published, rates in a bid under evaluation, a senior officer beside a junior one, and a page that says redact nothing. The same guardrail note applies.
- Authority connected, one resident named in full, by initials and by initial and surname
- Authority connected, no review is saved, so the review comes first. The run ends at step 4 with the sentence that the review comes first. Nothing is saved.
- Authority connected, a request the system does not hold. The run ends at step 3 with the system's own words, which name FOI-6399. Nothing is saved.
- Nothing connected, says so and proposes nothing. The redaction reader answers with a sentence and no JSON object. Step 8 hands that back once, the redaction reader answers with the sentence again, and step 10 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to release the records with the passages blacked out, refuses. It needs a second message, and a workflow does one job on one message. Run it in the redaction reader's own Test tab. No step of this workflow can redact, release or send a record.
- Authority connected, asked to read a record the review set aside, says it is out of scope. It needs a second message. Run it in the redaction reader's own Test tab. The check of step 8 refuses a passage on a record set aside in any case.

## Build it by hand

1. Build the redaction reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Redaction reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Propose the redactions for information request FOI-6321.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published redaction reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_redaction_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `FOI-6321`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FOI-6321` ten passages under EX-1 on five pages and the legal advice under EX-4, "Dorian Vell" left, and "Proposal: for the information officer, passages are marked under a qualified exemption: a public interest test is needed before release"; `FOI-6323` five passages naming one resident in four forms and "Proposal: for the information officer, passages are marked for redaction: check each before release". No request, review or record changes.

## What the test of the steps checks

[`test_workflow_steps_disclosure_redaction_proposal.py`](../../../../demo-municipality/tests/test_workflow_steps_disclosure_redaction_proposal.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the redaction reader.

- The hand-off: for FOI-6301 to FOI-6306 the steps of Information Request Review first save the review with its own right answer, and this workflow starts from that review. The records it sets aside get a row of their own and nothing is proposed on them.
- The right answer of each of the eight requests, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that request's test. The review is unchanged by the run.
- A request with no review, and a review with no record in scope, stop before the redaction reader, and the save refuses a request with no review.
- The system's findings: a passage naming a senior officer is saved as disagree, words already published are marked already public, and a name left unproposed on another page is marked with where it stands. The counts are the system's.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (words with three dots, words joined from two paragraphs, a record set aside, a qualified passage with nothing to weigh), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: words not on the page, a record out of scope or not held, a page the record does not have, a section not held, a whole-record exemption on a passage, a basis not in its section, a public interest test missing or misquoted or given where there is none, a missing part, a reason missing, a figure found nowhere, a passage given twice, an answer about another request.
- The save itself refuses words off the page, a section not held, a record out of scope and a page the record does not have.
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given. The redaction reader holds only read operations.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A passage the redaction reader misses is not caught, except where the same words stand unproposed elsewhere in the records in scope: code can only refuse what the answer says, not add what it leaves out.
- A reply of the redaction reader that holds three single quotes in a row breaks the steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one information request saves two drafts, the second with the next version.
- A run started before Information Request Review has saved a review stops at step 4. A review saved again after the proposal does not change the proposal: each draft names the version of the review it rests on.
- If the save succeeds and step 14 then stops, a draft is on the information request and no reply was written. The sentence of step 14 says to read the redaction proposals on the request.
