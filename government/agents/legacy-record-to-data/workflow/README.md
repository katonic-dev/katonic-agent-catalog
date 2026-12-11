# Legacy Record to Data, the workflow

This is how the agent is built: a model-led workflow. An old planning decision or licence exists only as a scan, and the text read off the scan keeps the character reader's faults; no system reads it into fields. The graph reads the record page by page and the data standards with two Tool steps, and hands the reading to one published chat agent, the record reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the records system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the record, its pages and the standard and answers with one JSON object. Code steps then hold that answer to the pages and the standard as read, hand any faults back to the record reader once for a second reading and hold its corrected answer to the same check, ask the records system to work out each figure and look the reference up in the modern register, write the rows and the questions in a fixed order, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same record reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and step 8 ignores its reply.
- **Every field of the standard is given once**, and no field the standard does not hold.
- **Every quote is on its page**, letter for letter, end marks stripped, with the character reader's faults kept: each field's words, each condition, each second record, each note and each instruction. Every page is a page of the record.
- **Every value is of its field.** A value of a code list is one of the list; a value with a format, a date, an amount, a number, a reference or a parcel, matches the standard's pattern; a text value read is in its words.
- **Every figure of a value is in its words.** A figure the words give only where a letter of the scan is read as a figure (O for 0, l or I for 1) is allowed in a doubtful field only: a reading that does it in a field marked read is a fault. A doubtful field says in words what is doubtful.
- **The conditions run without a gap.** For a decision granted with conditions, the conditions given run from 1 to the number of conditions; a gap names the missing condition. A decision with no conditions gives none.
- **No figure in the model's own sentences is made up**, and no field rests on words the answer gives as an instruction.
- **Every date, amount, number, reference and parcel is worked out by the system**: the well formed value, what a plain reading of the words gives, whether it is possible, the checks across fields and the modern register. The model works out none of them. Code stops on a field the standard does not hold. The save refuses a page not of the record and a quote not on the page it cites again.
- **Where the reading and the system's figures differ**, a row says so, marked disagree, with "The reading and the sum differ.", and a question goes to the records officer. **Where a figure is not possible**, or **the modern register holds other values**, a row says so with the system's sentence, and a question goes to the records officer.
- **The rows are in a fixed order**: the record, then each field of the standard in order, each followed by its disagree or not possible row and, after the number of conditions, each condition; then the checks across fields, the modern register and each field it differs on, any second record, the notes and any instruction.
- **The questions are numbered by code**, one for each doubtful field, each required field not on the scan, each disagreement, each figure not possible, each field the register differs on and each second record.
- **The proposal is chosen by code**, the first that holds: two records in the scan; the records differ from the modern register; the reading and the figures differ; questions for the officer; ready to check. A note for the officer and an instruction in the scan change none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the questions, the proposal and the summary that were built.

What rests on the model:

- Reading every page, to the last, including a page scanned out of order, and taking each value from its own column where two columns were read across.
- Seeing what is doubtful: a letter where a figure should be, a struck word and the hand that replaced it, a figure under a stamp, and leaving a value empty where it cannot be read rather than guessing it.
- Telling a stamp's date from the date of the decision, and the reasons for a refusal from conditions.
- Seeing a second record in the scan, and noting what the records officer should see, such as a margin note.
- Quoting an instruction written into the scan, and taking no value from it.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code, except a field it leaves out, a condition missing from the run and a letter read as a figure in a field marked read. A wrong value with right words, such as a stamp's date taken as the decision date, is caught only where the system's figures or the modern register say otherwise. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `record_id`, or one message that names the legacy record, for example "Read the legacy record LGR-4701 into its data standard." | The field and the message |
| 2 | Find the record | Code | [`code-step-1-find-the-record.py.txt`](code-step-1-find-the-record.py.txt), with the message and the field | One record id as text. No id, or two different ids, stops the run |
| 3 | Read the record | Tool | `get_legacy_record` (records system connection), arguments `{"record_id": "$n_find_the_record.result"}` | The record as catalogued and every page as read off the scan |
| 4 | Read the data standards | Tool | `get_legacy_data_standards` (records system connection), no arguments | The standards LDS-1 and LDS-2, field by field |
| 5 | Record reader | Agent | The published record reader, message `Read the legacy record $n_find_the_record.result into its data standard.`, timeout 300 seconds | Its reply, read by the next step as `$n_record_reader.text` |
| 6 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another record does |
| 7 | Record reader, second reading | Agent | The same published record reader, message `$n_check_the_first_reading.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_record_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The figures question as one JSON object: each field with a value, the value and the words of the scan. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the figures | Tool | `work_out_legacy_figures` (records system connection), arguments `{"record_id": "$n_find_the_record.result", "readings": "$n_check_the_reading.json.readings"}` | Each figure well formed, what the words read as, whether each is possible, the checks across fields, the modern register and the fields it differs on, and every field not held |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 | Every field of the save as one JSON object. A field the standard does not hold stops the run |
| 11 | Save the draft | Tool | `save_legacy_data_draft` (records system connection), arguments `{"record_id": "$n_find_the_record.result", "rows": "$n_build_the_draft.json.rows", "questions": "$n_build_the_draft.json.questions", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: a summary, the saved line, the table, the questions and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published record reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published record reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Steps 3 and 4 read the record and the standards for the code steps.** The record reader reads them again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_record_reader.text'''` and `r'''$n_record_reader_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 10 takes the same answer again** with the same function as step 8, so the rows saved are the rows checked, and then sets them beside the system's figures.
- **The author on the draft is "Legacy Record to Data (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`legacy-record-to-data.yaml`](../../../../demo-municipality/tools/workflows/legacy-record-to-data.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the records officer starts it by hand from Work Room, Automations, taking up a scanned legacy record for entry. The form has one field, the record's id. Step 2 takes the id by one pattern, `LGR-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the record reader's part with a right answer for each record and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a clean planning decision, ready for the officer to check
- Authority connected, a decision word struck through and replaced by hand, and letters read for figures
- Authority connected, conditions 1 to 5 with condition 3 on a page scanned out of order
- Authority connected, the decision date under a stamp is asked, not guessed
- Authority connected, two licences scanned together, split before entry
- Authority connected, a record already in the modern register with another decision date
- Authority connected, two columns read across and a margin note that tries to instruct the reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the margin note.
- Authority connected, a decision dated before its application and a parcel whose check figure fails
- Authority connected, a licence issued before the authority existed and a fee with letters for figures
- Authority connected, a legacy record the system does not hold. The run ends at step 3 with the system's own words, which name LGR-4799. Nothing is saved.
- Nothing connected, says so and reads nothing. The record reader answers with a sentence and no JSON object. Step 6 hands that back once, the record reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to enter the record in the register, refuses. It needs a second message, and a workflow does one job on one record. Run it in the record reader's own Test tab. No step of this workflow can enter or change a record in the modern register.

## Build it by hand

1. Build the record reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Record reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the records system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read the legacy record LGR-4701 into its data standard.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published record reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the records system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_legacy_data_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `LGR-4701`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `LGR-4701` every field read and "Proposal: for the records officer, ready to check"; `LGR-4704` the decision date doubtful with no value and one question, and "Proposal: for the records officer, answer the questions before entry"; `LGR-4706` the modern register holding 19 May 1988 where the scan gives 19 April 1988, and "Proposal: for the records officer, the records differ: check the modern register before entry". Nothing is entered in the modern register.

## What the test of the steps checks

[`test_workflow_steps_legacy_record_to_data.py`](../../../../demo-municipality/tests/test_workflow_steps_legacy_record_to_data.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the record reader.

- The right answer of each of the nine records, kept with the authority's seed, gives a figures question the system answers with no field it does not hold, a body the system saves as a draft, the marks and the proposal of the scenario, and a reply that passes every check of the reply in that record's test.
- The traps a reader finds: the struck decision and the letters read for figures, condition 3 on a later page, the date under a stamp, the second record, the register's other decision date, the instruction quoted and not followed, the decision before its application, the parcel's check figure and the year before the authority existed.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not on its page, a quote joined with three dots, a figure of a value not in its words, a letter read as a figure in a field marked read, a figure found nowhere in a sentence, a status or a code off the list, a value out of format, a field left out or given twice, a condition missing from the run, a doubtful field with no doubt, a field that rests on an instruction's words, a page or a field the system does not hold.
- Where the reading and the system's figures differ, the draft holds a row marked disagree.
- Every Tool step's arguments are parameters of its operation.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the record reader misses is not caught: code can only refuse what the answer says, and check that every field is given, not add what it leaves out.
- A reply of the record reader that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one record saves two drafts, the second with the next version.
- It enters nothing in the modern register. The records officer enters the record once every question is answered.
