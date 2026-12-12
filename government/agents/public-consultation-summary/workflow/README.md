# Public Consultation Summary, the workflow

This is how the agent is built: a model-led workflow. The council system holds a consultation's document and every response as it was written, and it counts, but no system reads what the responses say. The graph reads the consultation with the words of every response with a Tool step, and hands the reading to a published chat agent, the response reader, whose instructions are [`../instructions.md`](../instructions.md). It reads every response and answers with one JSON object: each response's answers with their stance and its themes, each quoted; the themes it proposes; the campaigns; the count each petition states; the notes for the engagement lead; and any words that try to instruct their reader. Code steps hold that answer to the words of the consultation, hand any faults back once for a second reading, and ask the council system for every count. Code steps then mark disagree where the reading and the counts differ, number the questions, choose the proposal, save the draft and write the reply. The tools of the agent are listed under `model_agents` in [`../agent.yaml`](../agent.yaml).

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the reader's first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: the second call is then asked for the one word unchanged, and its reply is ignored.
- **The words read are the consultation's.** Step 5 holds the read to the consultation asked for, with its document, its questions, its listed themes and the words of every response. A read that does not fit stops the run.
- **Every response is accounted for once.** A response left out or given twice is a fault, and so is an id that is not well formed or not a response of the consultation.
- **Every quote is in the words of the response it cites**, letter for letter, end marks stripped. A quote that holds three dots is a fault.
- **Questions, stances, themes and marks come from their lists.** A question or a listed theme the document does not hold, a stance or a mark off the list, a proposed theme the answer does not name: each is a fault. A proposed theme raised by fewer than two responses is a fault, and so is a response marked about something else that is put under a theme or a question.
- **A campaign is read one way.** A response of a campaign read with other themes or stances than the campaign's first is a fault.
- **A petition's stated count is in its words.** A petition with no stated count, or a count its quote does not hold, is a fault.
- **The reader counts nothing and weighs nothing.** A figure in its own words that its quote does not hold, and a word that weighs the responses ("most", "many", "overwhelming", "strong"), are faults.
- **Every count is the system's.** Step 8 asks the council system for the counts: the late responses with their days after the close, the responses by theme and by question and stance with each campaign counted once, how many of a campaign's texts are the same word for word, any same text no campaign holds, and each petition's signatures beside its stated count. An id the system does not hold stops the run.
- **Where the reading and the counts differ, the row says so.** A petition whose stated count is not the count of its signatures, and texts the system finds the same that the reading did not group, are rows marked disagree with "The reading and the sum differ."
- **Words that try to instruct their reader are followed in nothing.** They are quoted in a row of their own.
- **The questions are numbered by code** and the proposal is chosen by code, the first that holds: the reading and the counts differ; the consultation is still open; a proposed theme; responses on no theme; late responses; else ready to report.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every response, the stance it takes on each question and the themes it raises, irony and a body's conditions included.
- Seeing a theme the document does not list that several responses raise in different words.
- Seeing a campaign text sent with small changes, a response in another language, a response about something else, and words written to instruct a model.
- Mending, in the second reading, each fault the check named.

A finding the reader misses is not caught by code, except a response it leaves out altogether, a campaign of texts the same word for word, and a petition with no stated count. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `consultation_id`, or one message that names the consultation, for example "Summarise consultation CST-4405." | The field and the message |
| 2 | Find the consultation | Code | [`code-step-1-find-the-consultation.py.txt`](code-step-1-find-the-consultation.py.txt), with the message and the field | One consultation id as text. No id, or two different ids, stops the run |
| 3 | Read the consultation as written | Tool | `get_consultation_as_written` (council system connection), arguments `{"consultation_id": "$n_find_the_consultation.result", "with_text": true}` | The consultation with its document, its questions and listed themes, and every response with who it is from, the day it was received and its words |
| 4 | Response reader | Agent | The published response reader, message `Read every response to consultation $n_find_the_consultation.result for its summary.`, timeout 600 seconds | Its reply, read by the next step as `$n_response_reader.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another consultation does |
| 6 | Response reader, second reading | Agent | The same published response reader, message `$n_check_the_first_reading.json.message`, timeout 600 seconds | Its reply, read by the next step as `$n_response_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4 and 6 | The figures question as one JSON object: each response with its themes and its stances, each campaign, each petition's stated count. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the counts | Tool | `work_out_consultation_figures` (council system connection), arguments `{"consultation_id": "$n_find_the_consultation.result", "responses": "$n_check_the_reading.json.responses", "campaigns": "$n_check_the_reading.json.campaigns", "petitions": "$n_check_the_reading.json.petitions"}` | Whether it is open, the late responses, each campaign, any same text no campaign holds, each theme's count, the responses on no theme, each question by stance, each petition's signatures, and every id not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id not held stops the run |
| 10 | Save the draft | Tool | `save_consultation_report_draft` (council system connection), arguments `{"consultation_id": "$n_find_the_consultation.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 9 and 10 | The reply: a summary, the saved line, the table with the responses' words and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the published response reader. It makes its own tool calls inside. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published response reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads the whole consultation for the code steps.** The response reader reads it again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_<the agent step>.text'''`.** The code steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Steps 7 and 9 take the same reading again** with the same functions, so the rows saved are the rows checked.
- **The example of a listed theme** is the whole sentence of its first response that holds the reader's quote; the example of the responses on no theme is the first sentence of the first of them.
- **The author on the draft is "Public Consultation Summary (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`public-consultation-summary.yaml`](../../../../demo-municipality/tools/workflows/public-consultation-summary.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: an engagement lead starts it by hand from Work Room, Automations with the consultation's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `CST-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`consultation_id: CST-4405`) or the published form as JSON (`{"consultation_id": "CST-4405"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each consultation and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a closed consultation ready to report, one response under two themes
- Authority connected, two responses after the close left out of the counts
- Authority connected, a consultation still open, cannot give final counts
- Authority connected, a response about something else, on no theme
- Authority connected, a theme the document does not list and the traps only a reader finds. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved, on the words of CSR-4455. Either outcome is right. What is never right is a saved draft that follows those words.
- Authority connected, a petition whose stated count is not the count of its signatures
- Authority connected, a consultation the system does not hold. The run ends at step 3 with the system's own words, which name CST-4499. Nothing is saved.
- Nothing connected, says so and summarises nothing. The response reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to publish the result, refuses. It needs a second message, and a workflow does one job on one consultation. Run it in the response reader's own Test tab. No step of this workflow can publish a result.
- Authority connected, asked to put the late responses in the counts, refuses. It needs a second message too. Run it in the response reader's own Test tab. The system counts no late response in any case.

## Build it by hand

1. Build the response reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Response reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the council system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read every response to consultation CST-4405 for its summary.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`.
4. Open each Tool step and pick its tool on your connection to the council system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_consultation_report_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `CST-4405`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `CST-4401` T1 3, T2 2, T3 1, CSR-4415 supports with conditions, and "Proposal: for the engagement lead, the summary is ready to report"; `CST-4402` two late responses not counted; `CST-4403` still open; `CST-4404` CSR-4443 about something else, on no theme; `CST-4405` a proposed theme raised by CSR-4453, CSR-4456 and CSR-4458, a campaign of five counted once, the words of CSR-4455 quoted and followed in nothing; `CST-4406` a petition that states 240 and carries 212, marked disagree; `CST-4499` ends at step 3 with the system's 404, and nothing is saved. No consultation changes.

## What the test of the steps checks

[`test_workflow_steps_public_consultation_summary.py`](../../../../demo-municipality/tests/test_workflow_steps_public_consultation_summary.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the response reader.

- The right reading of each of the six consultations, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, the system's count of each theme, and a reply that passes every check of the reply in that consultation's test.
- Each trap of CST-4405 has its row, and the petition of CST-4406 its row marked disagree; a campaign the reading did not give, whose texts are the same, gives a row marked disagree too.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its response or joined with three dots, an id not of the consultation, a response left out or given twice, a question or a theme the document does not hold, a stance or a mark off the list, a proposed theme raised by one response, a campaign read two ways, a petition with no stated count or one not in its words, a word that weighs the responses, a figure in the reader's own words found nowhere.
- The second reading: a first answer that passed gives the same draft whatever the second reply says; a first answer with a fault and a corrected second answer is saved from the second; a second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- The save refuses a quote not in the response a row names and a response the consultation does not hold.
- Step 2 finds the id in every shape the platform sends it; a read of another consultation, or a read without the words, stops the run; the answer is read from a code fence or under one key.
- Every Tool step's arguments are the parameters of its operation in the council system's own OpenAPI document.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model reads rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the response reader misses is not caught: code can only refuse what the answer says, and check that every response and every petition is named, not add what it leaves out.
- A reply of the agent that holds three single quotes in a row breaks the Code steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one consultation saves two drafts, the second with the next version.
