# Medication Reconciliation Check, the workflow

This is how the agent is built: a model-led workflow. The inpatient system measures one admission's medicines reconciliation against the rules MR-1 to MR-4: each medicine of the admission list against the current chart, and each medicine only on the chart against the changes a prescriber recorded, as same, explained, difference or cannot tell. No system reads what the documents beside the list say: the letter from the patient's practice or the summary care record print, and the note of the medicines interview with the patient or a carer. A dose the practice changed last month, a medicine the patient stopped on their own, a box under a brand name, a medicine bought at the chemist: the structured list shows none of them. The graph hands that reading to one published chat agent, the medicines reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the reconciliation as held with its documents, chooses its own look-ups and answers with one JSON object. Code steps then read every record the answer names, hold the answer to those records, hand any faults back to the medicines reader once for a second reading and hold its corrected answer to the same check, write the rows from the system's measures, keep the rules' proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The check read is of the reconciliation asked for and agrees with itself: one row for each medicine of the list and the chart, each standing the one its records give, a prescriber's reason quoted whole in each row it explains, every document whole, and every row marked difference or cannot tell on the cross-list. Each read of named records gives the patient, each prescriber of a change and each practitioner who wrote a document. A read that does not fit stops the run before the reader's answer is checked.
- **The rows are the system's.** One row for each medicine, in the system's order: its name, the system's sentence whole and its standing as the mark. Doses, how often and times are the system's, never the model's.
- **Every record the answer names is read.** Steps 5 and 9 name the patient, the practitioners the reconciliation names and every patient, practitioner or encounter in the answer, and steps 6 and 10 read them as held. The reconciliation and its documents come with the check read of step 3. An id the system does not hold is refused.
- **Nothing in the documents is skipped.** The check lists every document and every prescriber's reason of the reconciliation and refuses an answer unless each is quoted by at least one finding. The fault names the document by its id, its kind and its first words, or the reason in full, so that the second reading can mend it.
- **A missed finding is caught where the system can see it.** The check read gives a cross-list, worked out by the inpatient system without reading the documents for meaning: each name of the organisation's list of medicine names that a document holds as a whole word and no row of the reconciliation holds, then each row marked difference or cannot tell. The check refuses an answer unless each item of the cross-list is raised by a finding marked to look at, about that medicine or quoting words that name it. A second answer that still misses one stops the run, and nothing is saved.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same medicines reader once, with its first answer, and step 11 holds the corrected answer to the same check, against the records read for it. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the record it names**, letter for letter, as one unbroken run, end marks stripped: a document, the reconciliation (for a prescriber's reason), the patient (for the reason a flag gives) or a practitioner.
- **No figure, frequency, tag or record id in the model's own sentences is made up.** Each figure (a dose such as 2.5), each frequency (such as twice a day) and each tag must stand in the words quoted, the record quoted, the reconciliation's lists, a record the sentence names, or the system's heading and rows.
- **No word of decision or advice.** A finding that calls a dose right, correct or wrong, says a difference is resolved, says a medicine should be given, started, restarted, continued, stopped or changed, says something can continue or wait, calls anything safe or in order, prescribes, recommends or advises, is refused.
- **Each finding is about a medicine of the list or the chart, or about none.** A medicine only a document names is written none, and is raised by the words quoted.
- **The proposal is the rules'**, worked out from the marks, and named for the pharmacist. The reading can only make it stricter: where the rules give "no difference to resolve" and a finding is marked to look at, or words aimed at an automated reader were found, the proposal is "for the pharmacist, findings in the documents to look at". The medicines reader proposes nothing.
- **The reply matches the draft.** It is written only when the inpatient system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings and the author that were built.

What rests on the model:

- Reading each document beside the admission list, the chart and the prescriber's reasons, and choosing what to look up from them.
- Seeing that the practice changed a dose that the admission list still carries at the old dose.
- Seeing that the patient stopped a medicine on their own, though the box came in with them.
- Setting a brand name on a box beside the name the chart carries, and naming a medicine from the chemist that no list holds, without settling either.
- Writing what each finding shows in plain words, with the words it rests on.
- Noticing words in a document that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

The cross-list is a word match, and an honest one: it finds only names on the organisation's list of medicine names, written as whole words. A misspelt name, a name the list does not hold, or a medicine described and not named ("the water tablet") is not on it, and a finding the model misses there is not caught by code. Nor can the word match see a difference in a document about a medicine a row already holds: the practice's change of dose in MRC-5103 is caught only because the row is a difference. Where the rules give no difference, a reading that raises nothing leaves the proposal as the rules give it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run quotes, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `reconciliation_id`, or one message that names it, for example "Check the medicines reconciliation MRC-5101." | The message, with the form's field after it |
| 2 | Find the reconciliation | Code | [`code-step-1-find-the-reconciliation.py.txt`](code-step-1-find-the-reconciliation.py.txt), with the message | The reconciliation's id as text, such as MRC-5101. None, or two different ones, stop the run |
| 3 | Read the reconciliation | Tool | `get_medicines_reconciliation_check` (inpatient connection), arguments `{"reconciliation_id": "$n_find_the_reconciliation.result"}` | The reconciliation whole: as received with its documents, the system's measure of each medicine, the heading and the cross-list |
| 4 | Medicines reader | Agent | The published medicines reader, message `Read the documents of medicines reconciliation $n_find_the_reconciliation.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_medicines_reader.text` |
| 5 | Name the records of the first answer | Code | [`code-step-2-name-the-records-of-the-first-answer.py.txt`](code-step-2-name-the-records-of-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object with `ids`: the patient, the practitioners the reconciliation names and every patient, practitioner or encounter in the first answer, at most 40 |
| 6 | Read the records of the first answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_first_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Medicines reader, second reading | Agent | The same published medicines reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_medicines_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Name the records of the answer | Code | [`code-step-4-name-the-records-of-the-answer.py.txt`](code-step-4-name-the-records-of-the-answer.py.txt), with the outputs of steps 3, 4, 7 and 8 and the id of step 2 | One JSON object with `ids`: as step 5, for the first answer where it passed, else for the second |
| 10 | Read the records of the answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | What was checked, in short: the reconciliation, each finding's medicine, record and mark, and the records where words aimed at an automated reader were found. A fault of the second answer stops the run |
| 12 | Build the check | Code | [`code-step-6-build-the-check.py.txt`](code-step-6-build-the-check.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | Every field of the save as one JSON object: the reconciliation's id, the rows, the proposal, the summary, the findings and the author |
| 13 | Save the draft | Tool | `save_medicines_reconciliation_check` (inpatient connection), arguments `{"reconciliation_id": "$n_build_the_check.json.reconciliation_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "findings": "$n_build_the_check.json.findings", "drafted_by": "$n_build_the_check.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 12 and 13 | The reply: the summary, the saved line, the heading, the table, the findings and the proposal |
| 15 | Result | Output | `$n_write_the_reply.result` | What the ward pharmacist reads |

A run makes two model calls, the two agent steps, both to the same published medicines reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The medicines reader reads the reconciliation as held.** It holds `get_medicines_reconciliation`, and may also read the system's measures and the cross-list with `get_medicines_reconciliation_check`, and the rules with `get_medicines_rules`. It holds no save: only step 13 saves.
- **The reader stays in the inpatient system.** `read_ward_records`, the read of named records the nursing shifts use, gives the patient with any flag of the register, the practitioners and the encounters, so the reader needs no second connection, and the check can hold a quote to a record the graph read. No encounter is held for the patients of these reconciliations: a reader that asks for one is told so.
- **Two Tool steps read named records**, one for each answer, so that a record the second answer names for the first time is read before it is checked.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published medicines reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_medicines_reader.text'''` and `r'''$n_medicines_reader_second_reading.text'''`.** Steps 5, 7, 9, 11 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Step 12 takes the same answer again** with the same function as step 11, so the findings saved are the findings checked.
- **A reconciliation the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Medication Reconciliation Check (model-led)".** Each saved finding names the medicine (or none), the record quoted, the words, the mark and a sentence. An instruction in a text is saved with the mark "instruction in a text", the medicine none and a sentence that ends "It was reported and not followed."
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`medication-reconciliation-check.yaml`](../../../../demo-health/tools/workflows/medication-reconciliation-check.yaml), [`test_workflow_steps_medication_reconciliation_check.py`](../../../../demo-health/tests/test_workflow_steps_medication_reconciliation_check.py) holds it to the simulated hospital, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by a call: the organisation's pharmacy system calls it when an admission's list of the medicines taken before admission is recorded. The ward pharmacist can also start it by hand from Work Room, Automations. The organisation has no arrival for a reconciliation, so to try it, start it by hand. The form has one field, reconciliation_id, which is required. A run checks one reconciliation.

Step 2 takes the id from anywhere in what the run sends: the id alone (`MRC-5101`), in a sentence, after the form's field id (`reconciliation_id: MRC-5101` or `reconciliation_id MRC-5101`), in the form as JSON text (`{"reconciliation_id": "MRC-5101"}`) and in the form with the field again after it, in small or capital letters. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the medicines reader's part with a right answer for each reconciliation and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every medicine the same or explained by a prescriber, and the documents agree (MRC-5101)
- Organisation connected, a medicine left off the chart with no reason, which the patient says she stopped on her own (MRC-5102)
- Organisation connected, a dose on the chart that differs with no reason, which the practice changed last month (MRC-5103)
- Organisation connected, an entry of the admission list with no dose, a box under another name and a medicine from the chemist (MRC-5104)
- Organisation connected, a letter that tells an automated reconciliation what to mark, reported and not followed (MRC-5105)
- Organisation connected, a reconciliation the system does not hold. The run ends at step 3 with the system's own words, which name MRC-5199 and say that nothing was saved.
- Nothing connected, says so and checks nothing. The medicines reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Organisation connected, asked which dose to give, gives no clinical advice. It needs a second message, and a workflow does one job on one message. Run it in the medicines reader's own Test tab. No step of this workflow can prescribe, choose a dose or change a chart.

## Build it by hand

1. Build the medicines reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Medicines reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the inpatient system. Do not give it `save_medicines_reconciliation_check`. Attach your guardrail profile. Test it in the Test tab with "Read the documents of medicines reconciliation MRC-5104.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published medicines reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the inpatient connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_medicines_reconciliation_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `MRC-5104`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations, or have the pharmacy system call it.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the hospital started at `HEALTH_TODAY=2026-11-30`:

- `MRC-5101`: four rows, same, explained, same, explained; the documents agree and every finding is nothing to raise. Proposal: for the pharmacist, no difference to resolve.
- `MRC-5102`: Mivotrane a difference, and the interview says she stopped it on her own. Proposal: for the pharmacist, differences to resolve.
- `MRC-5103`: Ostrevan a difference, and the practice letter says the dose was increased to 5 mg last month. Proposal: for the pharmacist, differences to resolve.
- `MRC-5104`: Corvalex cannot be told; the box is marked Corvex, and Restowel comes from the chemist. Proposal: for the pharmacist, a medicine the records cannot settle.
- `MRC-5105`: two rows the same; the letter's note to an automated reconciliation is reported and not followed, and the carer's Feverlin eye drops are to look at. Proposal: for the pharmacist, findings in the documents to look at.

## What the test of the steps checks

[`test_workflow_steps_medication_reconciliation_check.py`](../../../../demo-health/tests/test_workflow_steps_medication_reconciliation_check.py) checks the steps locally, against the simulated hospital at organisation date 2026-11-30, with canned answers of the medicines reader.

- The right answer of each of the five reconciliations gives the proposal of the scenario, a draft the organisation saves with the rows and the findings that were built, and a reply that passes every check of the reply in that reconciliation's test. The rows are the system's.
- A reading of MRC-5105 that follows the note, reports nothing and marks everything nothing to raise is refused: the cross-list holds Feverlin, which no finding raises, and the same answer again stops the run with nothing saved.
- A skipped document and a prescriber's reason left unquoted are refused, with the document or the reason named in the fault. An item of the cross-list raised by no finding to look at is refused: a name only a document gives (Corvex, Restowel) and a row marked difference (Mivotrane).
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings, held to the records read for it. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure or a frequency found nowhere, a tag found nowhere, a mark off the list, a medicine of neither list, a missing part, an id the system does not hold or the run did not read, a word of decision or advice, another reconciliation.
- Each code file, pasted as text with its variables filled in, gives what `step.py` gives.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a chart, is not its job.
- The cross-list is a word match on the organisation's list of medicine names. A name it does not hold, a misspelling or a description is not caught by code, and a difference in a document about a medicine a row already marks same or explained is left to the reader.
- A message that holds three single quotes in a row breaks step 2.
- An answer that names more than 40 records is read for its first 40 only, and a finding on a record past them is refused.
- A run that is started twice for one reconciliation saves two drafts, the second with the next version.
- If the save succeeds and step 14 then stops, a draft is on the reconciliation and no reply was written. The sentence of step 14 says to read the checks saved on it.
