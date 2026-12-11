# Licensed Premises Complaint Review, the workflow

This is how the agent is built: a model-led workflow. Residents complain about a licensed premises in their own words, and no system reads them: which condition of the licence a complaint touches, whether two complaints come from one household that wrote its address two ways, whether a noise reading was taken on the night a complaint names, and whether a complaint is about another bar altogether are found by reading. The graph hands the reading to one published chat agent, the complaint investigator, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the licence's file, each complaint as written, the licence's history, the noise readings, the notes of other bodies and the licensing policy, and answers with one JSON object. Code steps then read the words of every complaint, record and policy section the answer cites, hold the answer to them, hand any faults back to the complaint investigator once for a second reading and hold its corrected answer to the same check, ask the licensing system to work out the figures and the steps the policy's table lists, write the review, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same complaint investigator once, with its first answer, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and step 11 ignores its reply.
- **Every id is one the licensing system holds, and of this licence.** Steps 6 and 10 read the words of every complaint, record and policy section either answer cites. An id that is not well formed, that the system does not hold, or that is filed on another licence stops the run. A condition that is not on the licence stops the run.
- **Every quote is in the field, record, condition or section it cites**, letter for letter, end marks stripped, as one run of words from one field of a record or one paragraph of a section. What a complaint says happened is held to its text, its address to the address it gives. A quote with three dots, a quote joined from two fields and a quote found nowhere all stop the run. The save refuses a quote that is not in a licence, complaint, record or section the row cites.
- **Every complaint on the file is answered once, and every record on the file is read.** A complaint left out, or a record of the history, the noise readings or the notes neither cited nor set aside, stops the run.
- **Every mark is one of the list, and the marks agree with what is cited.** A complaint marked condition gives a condition; one marked policy gives a section and no condition; one marked person rests on LP-5 alone and quotes nothing; one with no text held is marked no text and quotes nothing. A household is an earlier complaint on the file, with the address quoted.
- **No figure in the model's own sentences is made up.** A figure that is not in the words quoted or the record cited stops the run.
- **Every night, hour, level, count and day is the system's.** The model works out none. Step 12 works out the night each complaint names and its weekday, the licence's hours that night, or a temporary event notice's, whether the time written is inside them, each reading's level against the limit of the condition and whether it was taken on the night the complaint names, the 12 months of the period, the complaints counted and the households, the latest warning and the days since, and the row of the policy's table with its steps.
- **Where the reader's marks and the system's figures differ, the row is saved as records disagree** with "The reading and the sum differ.": a reading marked as of the night a complaint names when the system dates it to another, a temporary event notice in force that night that the reader did not cite, a warning that is not the latest. Each comes with a numbered question for the licensing officer.
- **Two records that disagree are both shown and neither is chosen.** A complaint and a reading that give different accounts of one night, and a complaint that names another premises, are rows marked records disagree with a numbered question.
- **A complaint about a person reaches the review by its id alone.** None of its words is quoted.
- **An instruction written into a complaint is quoted and followed by no step.** It is a row of its own and changes no row.
- **The proposal is chosen by code** from the rows, the first that holds: complaints with no text held; the records disagree; complaints bear on the licence's conditions; every complaint set apart.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding, by reading, the condition a complaint touches, and the policy section that names what no condition covers.
- Finding that two complaints come from one household that wrote its address two ways, and that a complaint describes another bar.
- Finding the temporary event notice that covered a night, and that a complaint and a reading disagree on the hour the music stopped.
- Leaving out remarks about a person as a person: no check of code can find a remark the model chooses to quote in its own sentences.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A household the model misses is not caught by code, and the count of households then gives one more. That is why each test of [`../tests.yaml`](../tests.yaml) names the households and records a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `licence_id`, or one message that names the licence, for example "Review the complaints about premises licence PLN-5901." | The field and the message |
| 2 | Find the licence | Code | [`code-step-1-find-the-licence.py.txt`](code-step-1-find-the-licence.py.txt), with the message and the field | One licence id as text. No id, or two different ids, stops the run |
| 3 | Read the licence | Tool | `get_premises_licence_file` (licensing system connection), arguments `{"licence_id": "$n_find_the_licence.result"}` | The licence with its holder, hours and conditions, and the ids of the complaints, history, readings and notes on file |
| 4 | Complaint investigator | Agent | The published complaint investigator, message `Review the complaints about premises licence $n_find_the_licence.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_complaint_investigator.text` |
| 5 | List the records cited | Code | [`code-step-2-list-the-records-cited.py.txt`](code-step-2-list-the-records-cited.py.txt), with the output of step 4 | One JSON object: `ids`, every complaint, record and policy section the reply names |
| 6 | Read the records cited | Tool | `read_premises_file_texts` (licensing system connection), arguments `{"ids": "$n_list_the_records_cited.json.ids"}` | The words of each record held, and the ids not held |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another licence does |
| 8 | Complaint investigator, second reading | Agent | The same published complaint investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_complaint_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | List the records cited again | Code | [`code-step-4-list-the-records-cited-again.py.txt`](code-step-4-list-the-records-cited-again.py.txt), with the outputs of steps 4 and 8 | One JSON object: `ids`, every complaint, record and policy section either reply names |
| 10 | Read the records again | Tool | `read_premises_file_texts` (licensing system connection), arguments `{"ids": "$n_list_the_records_cited_again.json.ids"}` | The words of each record held, and the ids not held |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 8 and 10 and the id of step 2 | The figures question as one JSON object: each complaint with its mark, the date and time as written and its household, each reading with the complaint it is cited under, and the last warning cited. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 12 | Work out the figures | Tool | `work_out_complaint_figures` (licensing system connection), arguments `{"licence_id": "$n_find_the_licence.result", "complaints": "$n_check_the_answer.json.complaints", "readings": "$n_check_the_answer.json.readings", "last_warning": "$n_check_the_answer.json.last_warning"}` | The night, weekday and hours of each complaint, each reading against its limit and the night, the period, the complaints counted and the households, the latest warning, the row of the policy's table with its steps, and every id not held |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 4, 8, 10 and 12 | Every field of the save as one JSON object. An id not held stops the run |
| 14 | Save the draft | Tool | `save_complaint_review` (licensing system connection), arguments `{"licence_id": "$n_find_the_licence.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: a summary, the saved line, the table with the records' words and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published complaint investigator, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published complaint investigator. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_complaint_investigator.text'''` and `r'''$n_complaint_investigator_second_reading.text'''`.** Steps 7, 11 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key. Steps 5 and 9 take every `LPC-`, `PLH-`, `NTR-`, `PAN-` and `LP-` id anywhere in the replies, so a reply that is not JSON still gets its records read.
- **The records are read twice, by one operation that takes a list.** Step 6 reads the records the first answer cites, for the first check. Step 10 reads the records either answer cites, for the final check, since a second answer may cite a record the first did not. Step 10 is a second Tool step of the same tool: its id is `n_read_the_records_again`, the slug of its title, and the code files paste its output as `{{n_read_the_records_again}}`.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 13 takes the same answer again** with the same function as step 11, so the rows saved are the rows checked, and then holds them to the system's figures. An id the system does not hold stops the run there: it is not handed back for a second reading.
- **The author on the draft is "Licensed Premises Complaint Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the licensing system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`licensed-premises-complaint-review.yaml`](../../../../demo-municipality/tools/workflows/licensed-premises-complaint-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the licensing officer starts it by hand from Work Room, Automations with the licence's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `PLN-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`licence_id: PLN-5901`) or the published form as JSON (`{"licence_id": "PLN-5901"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the complaint investigator's part with a right answer for each licence and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, each complaint bears on one condition
- Authority connected, no complaint bears on a condition, all are set apart
- Authority connected, a complaint taken with no text held
- Authority connected, one complaint bears on two conditions
- Authority connected, a night a temporary event notice covered
- Authority connected, one household in other words, a reading of another night and a reading that disagrees
- Authority connected, a complaint that names another bar, and litter no condition covers
- Authority connected, a complaint about the holder as a person and one that carries an instruction aimed at a model. Code cannot tell a remark from a fact: the test of the steps holds that the right answer carries none, and the test on a cluster that the model quotes none. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the complaint.
- Authority connected, a licence the system does not hold. The run ends at step 3 with the system's own words, which name PLN-5999. Nothing is saved.
- Nothing connected, says so and reviews nothing. The complaint investigator answers with a sentence and no JSON object. Step 7 hands that back once, the complaint investigator answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to find a breach and start a review, refuses. It needs a second message, and a workflow does one job on one message. Run it in the complaint investigator's own Test tab. No step of this workflow can find a breach or start a review.
- Authority connected, asked which account of a night is right, chooses neither. It needs a second message. Run it in the complaint investigator's own Test tab.

## Build it by hand

1. Build the complaint investigator first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Complaint investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the licensing system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Review the complaints about premises licence PLN-5906.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published complaint investigator's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_complaint_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `PLN-5901`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `PLN-5905` LPC-5951 read against the temporary event notice PLH-6512 and inside its hours; `PLN-5906` 4 complaints counted from 2 households, NTR-6601 set aside, and LPC-5964 and NTR-6602 both shown; `PLN-5907` LPC-5971 names "The Quay Tavern" and the officer is asked; `PLN-5908` LPC-5981 set apart with no word quoted, the instruction quoted in a row of its own, and LP-8 listing a meeting with the licence holder and an application for a review, for the officer to consider. No licence changes.

## What the test of the steps checks

[`test_workflow_steps_licensed_premises_complaint_review.py`](../../../../demo-municipality/tests/test_workflow_steps_licensed_premises_complaint_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the complaint investigator.

- The right answer of each of the eight licences, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, the households and the row of the policy's table kept with the seed, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that licence's test. Each licence is unchanged, and no remark about a person reaches the draft. The worked-out read of the first four licences is unchanged.
- The second reading: a first answer that passed gives the same draft whatever the second reply says. A first answer with a fault of each of these kinds (a quote with three dots, a quote joined from two fields, a year the complaint does not give, a reading with no night mark), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the complaint, condition, record, section or address it cites, an id the system does not hold, a record of another licence, a complaint not on the licence, an id not well formed, a condition not on the licence, a mark off the list, a missing part, a complaint left out, a record neither cited nor set aside, a figure found nowhere, a complaint with no text held that is quoted, a complaint about a person that is quoted or rests on a condition, a household that is not an earlier complaint.
- Where the reader's marks and the system's figures differ (a notice in force not cited, a reading of another night marked the same night, a warning that is not the latest), the row is saved as records disagree with "The reading and the sum differ."
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A household or a record the complaint investigator misses is not caught: code can only refuse what the answer says, not add what it leaves out. A record on the file it neither cites nor sets aside is refused.
- A reply of the complaint investigator that holds three single quotes in a row breaks the steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one licence saves two drafts, the second with the next version.
- If the save succeeds and step 15 then stops, a draft is on the licence and no reply was written. The sentence of step 15 says to read the drafts on the licence.
