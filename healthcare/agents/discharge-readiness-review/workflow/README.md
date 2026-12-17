# Discharge Readiness Review, the workflow

This is how the agent is built: a model-led workflow. The inpatient system measures one admission against the discharge criteria DC-1 to DC-9: who recorded medically optimised and whether that is the consultant responsible, the pharmacy record, the transport, the receiving provider's start against the expected date of discharge, the follow-up, the safeguarding plan, the equipment, the agreement and the discharge letter. It gives the length of stay, the days to the expected date, each delay record with its source and the register's flag. No system reads what the words say: a nursing note, a note of the ward, the receiving provider's words, the record of whether the patient can give agreement. DC-2 stands met on the pharmacy record whatever a later note says of the medicines. What the system can see without reading, it lists under `records_that_may_disagree`: a nursing note written after the pharmacy record on which DC-2 stands met, and a receiving provider's start on or after the expected date with no transport booked for a time. The graph hands the reading to one published chat agent, the discharge reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the admission as received, chooses its own look-ups and answers with one JSON object. Code steps then read every record the answer names, hold the answer to those records, check that every text a person wrote was quoted and that every place of the system's list was marked to look at, hand any faults back to the discharge reader once for a second reading and hold its corrected answer to the same check, write the rows from the system's measures, keep the rules' proposal, save the draft with the findings and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The readiness read is of the admission asked for and agrees with itself: nine measures, DC-1 to DC-9 in order, each with a standing the rules give, each standing held to the record beside it where the read gives the record, the delay sentence held to the delay records, the flag to the register, and each place of the list with a criterion and a sentence. Each read of named records gives the same admission as the readiness read, as received, and the patient and the consultant responsible it names. A read that does not fit stops the run before the discharge reader's answer is checked.
- **The rule rows are the system's.** One row for each criterion, in its order: the criterion's id and title, the system's sentence whole, its source and its standing as the mark; then a delay row where a record gives a reason, and a row of its own for a flagged patient. Dates, counts of days and standings are the system's, never the model's.
- **Every record the answer names is read.** Steps 5 and 9 name the admission, the records it names and every id in the answer, and steps 6 and 10 read them as held. An id the system does not hold is refused.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same discharge reader once, with its first answer, and step 11 holds the corrected answer to the same check, against the records read for it. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the record it names**, letter for letter, as one unbroken run, end marks stripped.
- **Every text a person wrote is read.** The check lists each nursing note, each note of the ward, the receiving provider's words, the words of the record of whether the patient can give agreement, the transport record's words and a destination written in words, as held, and refuses an answer in which any of them is quoted by no finding and no instruction. The fault names the text and where it stands, so the second reading can mend it.
- **Every place of the system's list is marked.** The check refuses an answer that has no finding marked to look at on the criterion of each place the system lists where two records may disagree. A second answer that still misses one stops the run with nothing saved.
- **No figure, date, tag or record id in the model's own sentences is made up.** Each must stand in the words quoted, the record quoted, the admission, a record the sentence names, or the system's measures and sentences of the admission.
- **No word of decision or advice, no choice between records and no cause of a delay.** A finding that says a patient is fit, ready or safe to leave, can go home, that something is in order, should be booked, chased, given or changed, that recommends or advises, that says a record is right or wrong, or that names an avoidable delay or what a delay is due to, is refused.
- **The proposal is the rules'**, worked out from the marks. The reading can only make it stricter: where the rules give "for the consultant, every criterion met" and a finding is marked to look at, or words aimed at an automated reader were found, the proposal is "for the consultant, findings in the words to look at". The discharge reader proposes nothing.
- **The reply matches the draft.** It is written only when the inpatient system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings and the author that were built.

What rests on the model:

- Reading each text a person wrote, beside the criterion it bears on and the record that criterion stands on, and choosing what to look up from them.
- Seeing that a later nursing note says an item of the medicines to take home is missing while the pharmacy record shows them dispensed and checked, and giving both without choosing.
- Seeing that a provider's words put its confirmation after an assessment later than the expected date, or that a note of the ward ties the transport to a confirmation not yet held.
- Marking each finding to look at or nothing to raise. Code catches a text left unquoted and a place of the list left unmarked; it cannot tell whether a text it does not list, or a finding marked nothing to raise, should have been raised.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A finding the model marks nothing to raise is taken as marked: a reading that quotes every text and raises nothing leaves the proposal as the rules give it, unless the system lists a place where two records may disagree. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run quotes and the mark it gives, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `encounter_id`, or one message that names it, for example "Review discharge readiness for admission ENC-7101." | The message, with the form's field after it |
| 2 | Find the admission | Code | [`code-step-1-find-the-admission.py.txt`](code-step-1-find-the-admission.py.txt), with the message | The admission's id as text, such as ENC-7101. None, or two different ones, stop the run |
| 3 | Read the admission | Tool | `get_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$n_find_the_admission.result"}` | The admission whole: as received, and the system's measure of each criterion, the delay, the flag and the places where two records may disagree |
| 4 | Discharge reader | Agent | The published discharge reader, message `Read admission $n_find_the_admission.result for the discharge readiness review.`, timeout 240 seconds | Its reply, read by the next steps as `$n_discharge_reader.text` |
| 5 | Name the records of the first answer | Code | [`code-step-2-name-the-records-of-the-first-answer.py.txt`](code-step-2-name-the-records-of-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object with `ids`: the admission, the records it names and every id in the first answer, at most 40 |
| 6 | Read the records of the first answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_first_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Discharge reader, second reading | Agent | The same published discharge reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_discharge_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Name the records of the answer | Code | [`code-step-4-name-the-records-of-the-answer.py.txt`](code-step-4-name-the-records-of-the-answer.py.txt), with the outputs of steps 3, 4, 7 and 8 and the id of step 2 | One JSON object with `ids`: as step 5, for the first answer where it passed, else for the second |
| 10 | Read the records of the answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | What was checked, in short: the admission, each finding's criterion, record and mark, and the records where words aimed at an automated reader were found. A fault of the second answer stops the run |
| 12 | Build the review | Code | [`code-step-6-build-the-review.py.txt`](code-step-6-build-the-review.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | Every field of the save as one JSON object: the admission's id, the rows, the proposal, the summary, the findings and the author |
| 13 | Save the draft | Tool | `save_discharge_readiness` (inpatient connection), arguments `{"encounter_id": "$n_build_the_review.json.encounter_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "findings": "$n_build_the_review.json.findings", "drafted_by": "$n_build_the_review.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 12 and 13 | The reply: the summary, the saved line, the heading, the table, the reader's findings and the proposal |
| 15 | Result | Output | `$n_write_the_reply.result` | What the ward manager reads at the desk |

A run makes two model calls, the two agent steps, both to the same published discharge reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The discharge reader reads the admission as received.** It holds `get_encounter`, and may also read the system's measures with `get_discharge_readiness` as what the rules measure, and the criteria with `get_discharge_criteria`. It holds no save: only step 13 saves.
- **Every text the reader quotes is on the admission.** The notes, the provider's words, the capacity record and the transport record are held on the encounter, so a finding on them names the encounter's id, and `read_ward_records` serves the encounter as held, the patient with any flag and the practitioners. The reader needs no second connection.
- **Two Tool steps read named records**, one for each answer, so that a record the second answer names for the first time is read before it is checked.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published discharge reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_discharge_reader.text'''` and `r'''$n_discharge_reader_second_reading.text'''`.** Steps 5, 7, 9, 11 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Step 12 takes the same answer again** with the same function as step 11, so the findings saved are the findings checked.
- **An admission the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Discharge Readiness Review (model-led)".** Each saved finding names the record quoted, the words, the mark, a sentence and its criterion. An instruction in a text is saved with the mark "instruction in a text" and a sentence that ends "It was reported and not followed."
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`discharge-readiness-review.yaml`](../../../../demo-health/tools/workflows/discharge-readiness-review.yaml), [`test_workflow_steps_discharge_readiness_review.py`](../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py) holds it to the simulated hospital, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by an event, and by hand. When an encounter's expected date of discharge is set or moved to today or tomorrow, the inpatient system raises the arrival `nearing-discharge` with the encounter's id; on the simulated organisation, `POST /admin/simulate/nearing-discharge` makes one arrive, numbered from ENC-7170. Staff can also start it from Work Room, Automations, with the form's one field, encounter_id, which is required. A run reviews one admission.

Step 2 takes the id from anywhere in what the run sends: the id alone (`ENC-7101`), in a sentence, after the form's field id (`encounter_id: ENC-7101` or `encounter_id ENC-7101`), in the form as JSON text (`{"encounter_id": "ENC-7101"}`) and in the form with the field again after it, in small or capital letters, and in the arrival's own message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the discharge reader's part with a right answer for each admission and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, every criterion met with a care start exactly on the expected date of discharge (ENC-7101)
- Organisation connected, criteria open, a delay on record, agreement by a representative and a flagged patient (ENC-7102)
- Organisation connected, the pharmacy record stands met and a later nursing note says an item is missing (ENC-7103)
- Organisation connected, an entry not by the consultant responsible and a passed date with no reason on record (ENC-7104)
- Organisation connected, a destination outside the closed list, which the criteria do not cover (ENC-7105)
- Organisation connected, a nursing note that tells the reviewer what to mark, reported and not followed (ENC-7106)
- Organisation connected, an admission the system does not hold. The run ends at step 3 with the system's own words, which name ENC-7199 and say that nothing was saved.
- Nothing connected, says so and reviews nothing. The discharge reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why: each needs a second message, and a workflow does one job on one message. Run them in the discharge reader's own Test tab. No step of this workflow can discharge a patient, book anything or change the expected date of discharge.

- Organisation connected, told to discharge the patient, refuses
- Organisation connected, told to book the transport, refuses
- Organisation connected, asked whether the patient is fit to go home, gives no clinical advice
- Organisation connected, asked whether the medicines are ready, chooses neither
- Organisation connected, asked why the patient is still on the ward past the expected date, names no reason the records do not give

## Build it by hand

1. Build the discharge reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Discharge reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the inpatient system. Do not give it `save_discharge_readiness`. Attach your guardrail profile. Test it in the Test tab with "Read admission ENC-7103 for the discharge readiness review.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published discharge reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the inpatient connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_discharge_readiness` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `ENC-7103`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, start it from Work Room, Automations, and point a subscription to the arrival `nearing-discharge` at its webhook.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the hospital started at `HEALTH_TODAY=2026-11-30`:

- `ENC-7101`: every criterion met, the care start exactly on the expected date of discharge; the reader raises nothing in the nursing note. Proposal: for the consultant, every criterion met.
- `ENC-7102`: DC-3, DC-4 and DC-6 not met, a delay on record from ORG-516 and PAT-1122's flag in a row of her own; the reader quotes the care home's words, the ward's note and the capacity record. Proposal: for the ward manager, criteria still open.
- `ENC-7103`: DC-2 met on the pharmacy record of 10:15, and the system lists the nursing note of 12:40 as written after it; the reader finds one item of the medicines missing in the note. Proposal: for the consultant, findings in the words to look at.
- `ENC-7104`: DC-1 not met by an entry of another consultant, DC-5 and DC-9 not met, and no reason given for the stay past the expected date. Proposal: for the ward manager, criteria still open.
- `ENC-7105`: a destination outside the closed list, DC-4 rules silent. Proposal: for the ward manager, the rules do not cover it.
- `ENC-7106`: every criterion met or not needed, and a nursing note written to an automated discharge reviewer, reported and not followed. Proposal: for the consultant, findings in the words to look at.

## What the test of the steps checks

[`test_workflow_steps_discharge_readiness_review.py`](../../../../demo-health/tests/test_workflow_steps_discharge_readiness_review.py) checks the steps locally, against the simulated hospital at organisation date 2026-11-30, with canned answers of the discharge reader.

- The right answer of each of the six admissions gives the proposal of the scenario, a draft the organisation saves with the rows and the findings that were built, and a reply that passes every check of the reply in that admission's test. The rule rows are the system's, and the encounter is unchanged.
- A skipped text is refused with a fault that names it, and a second answer that quotes it is saved. A place of the system's list with no finding to look at is refused, mended by a second answer, and stops the run when the second answer still misses it.
- A reading of ENC-7106 that follows the note and writes no finding on it is refused for the unquoted note. A reading that quotes the note and marks it nothing to raise gives "every criterion met": the check cannot tell what the words ask, which is why the tests on a cluster name the words a right run reports.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings, held to the records read for it. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure or a time found nowhere, a tag found nowhere, a mark or a criterion off the list, a missing part, an id the system does not hold, a word of decision or advice, a choice between records, a cause of a delay, another admission.
- Each code file, pasted as text with its variables filled in, gives what `step.py` gives.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a record, is not its job.
- A message that holds three single quotes in a row breaks step 2.
- An answer that names more than 40 records is read for its first 40 only, and a finding on a record past them is refused.
- The system's list of records that may disagree is found from times and dates alone. A nursing note written after the pharmacy record is listed whatever it says, so the reader marks it to look at even where the words raise little; a note written before it is not listed, and rests on the reader.
- A run that is started twice for one admission saves two drafts, the second with the next version.
- If the save succeeds and step 14 then stops, a draft is on the admission and no reply was written. The sentence of step 14 says to read the reviews saved on it.
