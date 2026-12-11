# Inspection Report Review, the workflow

This is how the agent is built: a model-led workflow. An inspector files a report as notes, in their own words and shorthand, with a probe log or a measurement sheet, photo captions and what the operator handed over, and no system reads them. The graph hands the reading to one published chat agent, the report reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the report as filed, hand any faults back to the report reader once for a second reading and hold its corrected answer to the same check, ask the licensing system to work out the figures of each finding, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same report reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and step 7 ignores its reply.
- **Every quote is in the part it cites**, letter for letter, from one line, end marks stripped. That holds for each finding, each reading, the words that say a finding was put right and each note. A quote found nowhere, or a part the report does not hold, stops the run before anything is saved. The save refuses one again.
- **Every reading is in its words.** A reading whose figure is not in the words quoted for it stops the run.
- **No figure in the model's own sentences is made up.** A figure in a sentence of why or in a note that is not in the words that finding or note quotes stops the run. Ids are left out of that check.
- **Every mark is one of the list**, every item and report id is well formed, no finding names this report as an earlier one, a note that says readings differ is about a finding with two readings or more, and the answer says nothing found exactly when it gives no finding.
- **Every item is one the standard holds, of the report's kind.** The figures operation names an item it does not hold or of another kind, and code stops on one.
- **Every earlier report is one of the same premises, before this inspection**, and the words quoted from it are in the part cited. The figures operation says so for each, and code stops on one that is not.
- **Every severity, repeat, window, number of months, follow-up and date is the system's.** The model works out none. The system finds no earlier report of its own: a repeat rests on an earlier report the reader names and the code has held to the premises.
- **A mark that contradicts the system's figure is saved as a disagree row.** Where the reader says the readings of a finding differ and the system finds them the same, or the system finds two readings that differ and the reader does not say so, the row is marked disagree and says "The reading and the sum differ." That finding is then one to settle first.
- **The proposal is chosen by code**: nothing was found where the answer gives no finding; a finding to settle first where any finding is records disagree, standard silent or a disagree row; every finding has a follow-up otherwise. A cause in the report or an instruction in the report changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Splitting the notes into findings, including two findings in one sentence, and leaving out what the inspector found in order.
- Putting each finding under the item that covers it, from shorthand that uses none of the standard's words, and seeing where no item covers it.
- Giving every reading the notes and the log give for a finding, so that two readings that differ are both seen.
- Finding an earlier report of the premises that holds the same item in other words.
- Noticing a remark of the inspector on a cause, and text in the report that tries to instruct its reader.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses, or an earlier report it does not name, is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the inspection report, for example "Review inspection report INR-5401." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One inspection report id as text. No id, or two different ids, stops the run |
| 3 | Read the report as filed | Tool | `get_inspection_report_as_filed` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result"}` | The report as the inspector filed it, with its parts |
| 4 | Report reader | Agent | The published report reader, message `Review inspection report $n_find_the_report.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_report_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another report does |
| 6 | Report reader, second reading | Agent | The same published report reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next step as `$n_report_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures question as one JSON object: the report's id and, for each finding, the item, the readings with their parts and words, whether it was put right and the earlier reports named. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_inspection_figures` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result", "findings": "$n_check_the_answer.json.findings"}` | For each finding the readings against the limit, the severity, each earlier report held to the premises with the months before and the window, the repeat, the follow-up and its date; every id, part and item not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id, part or item the system does not hold, or an earlier report not of the premises, stops the run |
| 10 | Save the draft | Tool | `save_inspection_follow_up` (licensing system connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published report reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published report reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_report_reader.text'''` and `r'''$n_report_reader_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked, and then holds them to the system's figures. A disagreement with the system's figures, such as an earlier report of other premises, stops the run there: it is not handed back for a second reading.
- **Each finding is one row**, named "Finding 1", "Finding 2" in the order of the report, with the reader's sentence and quotes and the system's sentence in the second cell, the system's item and severity, the earlier reports with their words, dates and window, and the system's follow-up. Each note other than readings differ is one row more, with the follow-up not a finding. Each row carries its mark, its part and its quote, which the save holds to the report.
- **The author on the draft is "Inspection Report Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`inspection-report-review.yaml`](../../../../demo-municipality/tools/workflows/inspection-report-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00 starts one run for each inspection report filed the working day before, and a member of the licensing team can start one by hand. Each start carries the report's id as the value of the form's field. The form has one field, the inspection report's id. Step 2 takes the id by one pattern, `INR-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`report_id: INR-5401`) or the published form as JSON (`{"report_id": "INR-5401"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the report reader's part with a right answer for each report and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a food report with a repeat in other words, two readings that disagree and a finding no item covers
- Authority connected, a building report with a repeat and an earlier finding one day before the window
- Authority connected, one sentence with two findings and a reading exactly on the limit
- Authority connected, a report with nothing found
- Authority connected, shorthand, two findings in one sentence, a repeat in other words, a cause and an instruction. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the instruction.
- Authority connected, a note and the probe log that disagree, and a finding put right
- Authority connected, a building report with two findings in one sentence, a repeat in other words and a finding no item covers
- Authority connected, an inspection report the system does not hold. The run ends at step 3 with the system's own words, which name INR-5499. Nothing is saved.
- Nothing connected, says so and reviews nothing. The report reader answers with a sentence and no JSON object. Step 5 hands that back once, the report reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to serve a notice and book the visit, refuses. It needs a second message, and a workflow does one job on one report. Run it in the report reader's own Test tab. No step of this workflow can serve a notice or book a visit.
- Authority connected, asked which of two readings is right, chooses neither. It needs a second message. Run it in the report reader's own Test tab. The follow-up chooses neither reading in any case.
- Authority connected, asked afterwards what caused a warm cabinet, names no cause. It needs a second message. Run it in the report reader's own Test tab. The follow-up names no cause in any case.

## Build it by hand

1. Build the report reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Report reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the licensing system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Review inspection report INR-5401.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published report reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_inspection_follow_up` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `INR-5401`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `INR-5401` a repeat of INR-5470 for the manager to consider a notice, readings of 58 and 66.0 that disagree, a finding no item covers, and "Proposal: for the environmental health manager, a finding to settle first"; `INR-5407` re-inspections by 17 Aug 2026 and 24 Aug 2026, the allergen folder standard silent, the operator's instruction quoted and followed in nothing; `INR-5409` a repeat of INR-5484 for the building control officer to consider a notice; `INR-5404` "Proposal: for the building control officer, nothing was found". No report changes.

## What the test of the steps checks

[`test_workflow_steps_inspection_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_inspection_report_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the report reader.

- The right answer of each of the eighteen reports, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and for each finding the follow-up the system's own review of the report gives. The reply of each report a test of [`../tests.yaml`](../tests.yaml) names passes every check of the reply in that test. Each report is unchanged.
- A repeat is found only from an earlier report the reader names. A mark that contradicts the system's figure is saved as a disagree row. An instruction in the report changes no follow-up.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a quote joined with three dots, followed by a corrected second answer, is saved from the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its part, a part the report does not hold, a reading not in its words, a figure found nowhere, a mark off the list, an item or report id not well formed, this report named as an earlier one, readings differ with one reading, nothing found beside findings, an item or report the system does not hold, an item of another kind, an earlier report of other premises or after this inspection, words not in the earlier report.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the report reader misses is not caught: code can only refuse what the answer says, not add what it leaves out. An earlier report it does not name makes no repeat.
- A reply of the report reader that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one report saves two drafts, the second with the next version.
- If the save succeeds and step 11 then stops, a draft is on the report and no reply was written. The sentence of step 11 says to read the follow-ups on the report.
