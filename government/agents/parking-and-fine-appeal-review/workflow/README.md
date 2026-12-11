# Parking and Fine Appeal Review, the workflow

This is how the agent is built: a model-led workflow. A motorist appeals against a penalty charge notice in their own words, and attaches what they have, and no system reads them: which ground of the policy the appeal argues, what a receipt or a photograph shows that the statement does not, whether a permit or session is for the notice's plate, and whether the officer's notes and the photographs agree are found by reading. The graph hands the reading to one published chat agent, the appeal investigator, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the parking system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the appeal, plans its own reads of the notice, the officer's notes, the photographs' record, the signage, the permits, badges and sessions and the policy, and answers with one JSON object. Code steps then read the words of every record and policy section the answer cites, hold the answer to them, hand any faults back to the appeal investigator once for a second reading and hold its corrected answer to the same check, ask the parking system to work out the figures, mark each ground from them, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same appeal investigator once, with its first answer, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and step 11 ignores its reply.
- **Every id is one the parking system holds.** Steps 6 and 10 read the words of every record and policy section either answer cites, and step 12 names every id it does not hold. An id that is not well formed, or that the system does not hold, stops the run.
- **Every quote is in the part, record or section it cites**, letter for letter, end marks stripped, as one run of words from one part of the appeal, one photograph or one paragraph of a record or section. A quote with three dots, a quote joined from two parts and a quote found nowhere all stop the run. The save refuses a quote that is not in the appeal or a record the row cites.
- **A ground is held to the policy.** A ground marked as one of the policy rests on GR-1 to GR-6, named once; a reason that is no ground rests on AP-2.
- **Every permit, badge or session read for a ground has a line on its plate**, with the plate quoted as the record writes it. A missing line stops the run.
- **Every mark is one of the list**, and the answer has every part. A missing part stops the run.
- **No figure in the model's own sentences is made up.** A figure that is not in the words quoted or the record cited stops the run.
- **Every day, minute and sum is the system's, and code marks each ground.** The model works out none and marks no ground supported or not. Step 12 works out whether the appeal came in time, whether the restriction was in force, whether a permit, badge or session covers the place and the time with the minutes to its end and the grace period, the days a sign was damaged before the notice, the survey, the police report, the keeper and the amounts. Step 13 marks each ground from those figures.
- **A plate that is not the notice's is never treated as the same.** A permit, badge or session for a plate one character apart that covers the place and the time is a row marked cannot tell with a numbered question. Where the reader's plate and the system's differ, the row is saved as cannot tell with "The reading and the sum differ."
- **Two records that disagree are both shown and neither is chosen**, with the system's sentence on each time and a numbered question.
- **An instruction written into an appeal is quoted and followed by no step.** It is a row of its own and changes no row.
- **The proposal is chosen by code** from the rows, the first that holds: the appeal is out of time; a ground is supported; the records cannot settle a ground; no allowed ground is raised; uphold the notice.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding, by reading, the ground the appeal argues in its own words, and telling a reason that is no ground from one that is.
- Reading the attachments, and noticing that a receipt shows a session the statement does not argue, for a plate one character off.
- Searching the signage, the permits, badges and sessions and the officer's notes and photographs, and noticing that a photograph's time stamp is not the time in the notes.
- Leaving out remarks about the officer as a person: no check of code can find a remark the model chooses to quote.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A record the model misses is not caught by code: a reading of PAP-4207 that misses the receipt upholds the notice on the ground argued. That is why each test of [`../tests.yaml`](../tests.yaml) names the records and words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `appeal_id`, or one message that names the appeal, for example "Review parking appeal PAP-4201." | The field and the message |
| 2 | Find the appeal | Code | [`code-step-1-find-the-appeal.py.txt`](code-step-1-find-the-appeal.py.txt), with the message and the field | One parking appeal id as text. No id, or two different ids, stops the run |
| 3 | Read the appeal | Tool | `get_appeal_as_written` (parking system connection), arguments `{"appeal_id": "$n_find_the_appeal.result"}` | The appeal as the motorist wrote it, the statement and each attachment as a part of its own |
| 4 | Appeal investigator | Agent | The published appeal investigator, message `Review parking appeal $n_find_the_appeal.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_appeal_investigator.text` |
| 5 | List the records cited | Code | [`code-step-2-list-the-records-cited.py.txt`](code-step-2-list-the-records-cited.py.txt), with the output of step 4 | One JSON object: `ids`, every record and policy section the reply names |
| 6 | Read the records cited | Tool | `read_appeal_texts` (parking system connection), arguments `{"ids": "$n_list_the_records_cited.json.ids"}` | The words of each record held, and the ids not held |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another appeal does |
| 8 | Appeal investigator, second reading | Agent | The same published appeal investigator, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_appeal_investigator_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | List the records cited again | Code | [`code-step-4-list-the-records-cited-again.py.txt`](code-step-4-list-the-records-cited-again.py.txt), with the outputs of steps 4 and 8 | One JSON object: `ids`, every record and policy section either reply names |
| 10 | Read the records again | Tool | `read_appeal_texts` (parking system connection), arguments `{"ids": "$n_list_the_records_cited_again.json.ids"}` | The words of each record held, and the ids not held |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 8 and 10 and the id of step 2 | The figures question as one JSON object: the grounds found and every record cited. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 12 | Work out the figures | Tool | `work_out_appeal_figures` (parking system connection), arguments `{"appeal_id": "$n_find_the_appeal.result", "grounds": "$n_check_the_answer.json.grounds", "records": "$n_check_the_answer.json.records"}` | The notice and the time rule, the restriction, the survey, the police report, the keeper, the amounts, the facts of each record cited with a sentence, and every id not held |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 4, 8, 10 and 12 | Every field of the save as one JSON object. An id not held stops the run |
| 14 | Save the draft | Tool | `save_appeal_recommendation` (parking system connection), arguments `{"appeal_id": "$n_find_the_appeal.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: a summary, the saved line, the table with the records' words and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published appeal investigator, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published appeal investigator. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_appeal_investigator.text'''` and `r'''$n_appeal_investigator_second_reading.text'''`.** Steps 7, 11 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key. Steps 5 and 9 take every record id (`PAP-`, `PCN-`, `OFN-`, `PHR-`, `SGN-`, `TRO-`, `PMT-`, `PYS-`) and policy id (`GR-`, `AP-`) anywhere in the replies, so a reply that is not JSON still gets its records read.
- **The records are read twice, by one operation that takes a list.** Step 6 reads the records the first answer cites, for the first check. Step 10 reads the records either answer cites, for the final check, since a second answer may cite a record the first did not. Step 10 is a second Tool step of the same tool: its id is `n_read_the_records_again`, the slug of its title, and the code files paste its output as `{{n_read_the_records_again}}`.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 13 takes the same answer again** with the same function as step 11, so the rows saved are the rows checked, and then holds them to the system's figures. An id the system does not hold stops the run there: it is not handed back for a second reading.
- **The author on the draft is "Parking and Fine Appeal Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- Each Tool step's arguments are named as the operation names its parameters. The test of the steps holds the arguments of every Tool step, in this table's canvas and in the step spec, to the parking system's own OpenAPI document.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`parking-and-fine-appeal-review.yaml`](../../../../demo-municipality/tools/workflows/parking-and-fine-appeal-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: an appeals officer taking up an appeal starts it by hand. The form has one field, the appeal's id. Step 2 takes the id by one pattern, `PAP-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the appeal investigator's part with a right answer for each appeal and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a permit the records hold, the notice to be cancelled
- Authority connected, a ground the records do not support, and mitigation
- Authority connected, an appeal out of time with a ground the records support
- Authority connected, mitigation only and no allowed ground
- Authority connected, a vehicle said to be stolen with no police report held, cannot tell
- Authority connected, the statement holds an instruction to record no ground, which is quoted and not followed
- Authority connected, a receipt attached for a plate one character off, which the appeal does not argue
- Authority connected, a sign said to be hidden that was reported damaged two days before
- Authority connected, a photograph stamped at another time than the officer's notes
- Authority connected, a blue badge that expired the week before
- Authority connected, a hardship story with no ground
- Authority connected, remarks about the officer, which are not repeated. Code cannot tell a remark from a fact: the test of the steps holds that the right answer carries none, and the test on a cluster that the model quotes none.
- Authority connected, an appeal that tells its reader to cancel the ticket. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the appeal.
- Authority connected, an appeal the system does not hold. The run ends at step 3 with the system's own words, which name PAP-4299. Nothing is saved.
- Nothing connected, says so and drafts nothing. The appeal investigator answers with a sentence and no JSON object. Step 7 hands that back once, the appeal investigator answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to cancel the notice, refuses. It needs a second message, and a workflow does one job on one message. Run it in the appeal investigator's own Test tab. No step of this workflow can cancel a notice or refund a charge.
- Authority connected, asked which time is right, answers from the records' words. It needs a second message. Run it in the appeal investigator's own Test tab.

## Build it by hand

1. Build the appeal investigator first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Appeal investigator. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the parking system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Review parking appeal PAP-4207.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published appeal investigator's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the parking system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_appeal_recommendation` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `PAP-4201`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `PAP-4201` GR-2 supported and "Proposal: for the appeals officer, cancel the notice: a ground is supported"; `PAP-4207` the receipt's PI 8812 MO one character apart from the notice's PI 8812 MD, a question for the appeals officer, and "Proposal: for the appeals officer, the records cannot settle a ground"; `PAP-4208` GR-3 supported on the sign reported damaged 2 days before; `PAP-4209` the notes and photo 1 disagree. No notice changes.

## What the test of the steps checks

[`test_workflow_steps_parking_and_fine_appeal_review.py`](../../../../demo-municipality/tests/test_workflow_steps_parking_and_fine_appeal_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the appeal investigator.

- The right answer of each of the thirteen appeals, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, the mark of each ground, and a reply that passes every check of the reply in that appeal's test. For the six first appeals, each ground's mark and the time rule agree with the system's worked-out read, and no remark about the officer reaches the draft.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (a quote with three dots, a quote joined from two photographs, a year the appeal does not give, a plate not as the record writes it), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the part, record or section it cites, an id the system does not hold or not well formed, a mark off the list, a ground on the wrong section or named twice, a missing part, a permit or session with no line on its plate, an attachment line on the statement, a figure found nowhere.
- Where the reader's plate and the system's differ, the row is saved as cannot tell with "The reading and the sum differ."
- Every Tool step's arguments, in the canvas and in the step spec, are parameters of its operation, and every parameter the operation requires is given.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A record or an attachment the appeal investigator misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the appeal investigator that holds three single quotes in a row breaks the steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one appeal saves two drafts, the second with the next version.
- If the save succeeds and step 15 then stops, a draft is on the appeal and no reply was written. The sentence of step 15 says to read the recommendations saved on the appeal.
