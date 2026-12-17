# Nursing Shift Handover Summary, the workflow

This is how the agent is built: a model-led workflow. The inpatient system measures one patient's nursing shift against the nursing handover rules NH-1 to NH-5: each observation set due by the chart against the sets recorded, the highest early warning score against the trigger, each dose due against the administrations recorded, each order a doctor wrote and whether a nurse acknowledged it, and each device on the chart at the end of the shift and whether it was checked. No system reads what the notes say, or follows a record they point at. A device passes NH-5 when it was checked, whatever a note says about it, and a doctor's note that asks for a test is not compared with the orders. The graph hands that reading to one published chat agent, the handover reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the shift as held, chooses its own look-ups and answers with one JSON object. Code steps then read every record the answer names, hold the answer to those records, hand any faults back to the handover reader once for a second reading and hold its corrected answer to the same check, write the rows from the system's measures, keep the rules' proposal, lay the handover out in its six sections, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The handover read is of the shift asked for and agrees with itself: every measure has a rule and a standing the rules give, NH-1 has a row, the identification, background and transfer have lines, and the marks give the read's own proposal. Each read of named records gives the same shift as the handover read, as held, and the encounter, the patient and the earlier shift it names. A read that does not fit stops the run before the handover reader's answer is checked.
- **The rule rows are the system's.** One row for each measure of the handover read, in its order: the system's item, its sentence whole and its standing as the mark. Times, scores and counts are the system's, never the model's.
- **Identification, background and transfer start with the system's lines.** The patient's name is written by code from the records, never by the reader.
- **Every record the answer names is read.** Steps 5 and 9 name the shift, the records it names and every id in the answer, and steps 6 and 10 read them as held. An id the system does not hold is refused.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same handover reader once, with its first answer, and step 11 holds the corrected answer to the same check, against the records read for it. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the record it names**, letter for letter, as one unbroken run, end marks stripped.
- **No figure, time, tag or record id in the model's own sentences is made up.** Each must stand in the words quoted, the record quoted, the shift, a record the sentence names, or the system's measures and lines of the shift.
- **Every note and order of the shift is quoted.** The check lists every nursing note, doctor's note and order of the shift as held, and refuses an answer unless each one is quoted by at least one finding or reported instruction, of either mark: a quote that was found in the record it cites, letter for letter, and lies inside that note's or order's words. A note has no id, so it is named by its words, and the fault names it by its time, its author and its first words, such as "no finding quotes the nursing note of 11:20 by PRC-214 that starts ...". A reading that passes over a note is refused, not saved.
- **Where two records may disagree, a finding to look at is required.** The handover read gives `records_that_may_disagree`, worked out by the system without reading the words: each device on the chart at the end of the shift whose last check comes before an order of the shift, written after that check, whose words name the device. For each, the check requires a finding marked to look at whose quote lies in that order's words or in a nursing note or a doctor's note that names the device; otherwise the fault names the device, its last check and the order. On NSH-7403 that is the urinary catheter and the order of 10:10 to remove it, so no answer that marks it nothing to raise can be saved, and the proposal is "findings in the words to look at". The list is the system's: the reader may read it, and gives no part of it.
- **No word of decision or advice.** A finding that calls anything safe or acceptable, says something is in order, can stay, wait or be left, says something should be given, started, stopped, repeated or escalated, or recommends or advises, is refused.
- **Each finding stands in one of three sections**, situation, background or assessment. The recommendation is code's: only the open rows and the findings to look at, then the line that the incoming nurse decides.
- **The proposal is the rules'**, worked out from the marks, and named for the incoming nurse. The reading can only make it stricter: where the rules give "everything recorded in order" and a finding is marked to look at, or words aimed at an automated reader were found, the proposal is "for the incoming nurse, findings in the words to look at". The handover reader proposes nothing.
- **The reply matches the draft.** It is written only when the inpatient system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings, the sections and the author that were built.

What rests on the model:

- Reading each nursing note and doctor's note well, and choosing what to look up from them. Code holds that each one is quoted, not that it was read right: a note that is quoted and misread, or marked nothing to raise where it holds something to look at, is still the model's judgement, except at a place the system lists as one where two records may disagree.
- Comparing a note with the record it speaks of, such as a catheter said to be removed that the chart still holds in place.
- Comparing a doctor's note with the orders of the shift, such as blood tests asked for that no order holds.
- Searching the incident reports for a fall a note tells of.
- Reading two notes together when they disagree, such as a light diet started and the patient kept nil by mouth.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A note or an order the model passes over is caught by code, and so is a listed place where two records may disagree that it does not mark to look at. A finding the model misreads inside a note it did quote is not caught by code: a reading that raises nothing there leaves the proposal as the rules give it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run quotes, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `shift_id`, or one message that names it, for example "Draft the handover for nursing shift NSH-7401." | The message, with the form's field after it |
| 2 | Find the shift | Code | [`code-step-1-find-the-shift.py.txt`](code-step-1-find-the-shift.py.txt), with the message | The shift's id as text, such as NSH-7401. None, or two different ones, stop the run |
| 3 | Read the shift | Tool | `get_nursing_handover_case` (inpatient connection), arguments `{"shift_id": "$n_find_the_shift.result"}` | The shift whole: as held, the system's measure of each item against each rule, the lines of identification, background and transfer, the proposal the rules give, and the places where two records of the shift may disagree |
| 4 | Handover reader | Agent | The published handover reader, message `Read nursing shift $n_find_the_shift.result for the handover.`, timeout 240 seconds | Its reply, read by the next steps as `$n_handover_reader.text` |
| 5 | Name the records of the first answer | Code | [`code-step-2-name-the-records-of-the-first-answer.py.txt`](code-step-2-name-the-records-of-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object with `ids`: the shift, the records it names and every id in the first answer, at most 40 |
| 6 | Read the records of the first answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_first_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Handover reader, second reading | Agent | The same published handover reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_handover_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Name the records of the answer | Code | [`code-step-4-name-the-records-of-the-answer.py.txt`](code-step-4-name-the-records-of-the-answer.py.txt), with the outputs of steps 3, 4, 7 and 8 and the id of step 2 | One JSON object with `ids`: as step 5, for the first answer where it passed, else for the second |
| 10 | Read the records of the answer | Tool | `read_ward_records` (inpatient connection), arguments `{"ids": "$n_name_the_records_of_the_answer.json.ids"}` | Each record as held, and the ids the system does not hold |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | What was checked, in short: the shift, each finding's record, mark and section, and the records where words aimed at an automated reader were found. A fault of the second answer stops the run |
| 12 | Build the handover | Code | [`code-step-6-build-the-handover.py.txt`](code-step-6-build-the-handover.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | Every field of the save as one JSON object: the shift's id, the rows, the proposal, the summary, the findings, the six sections and the author |
| 13 | Save the draft | Tool | `save_nursing_handover` (inpatient connection), arguments `{"shift_id": "$n_build_the_handover.json.shift_id", "rows": "$n_build_the_handover.json.rows", "proposal": "$n_build_the_handover.json.proposal", "summary": "$n_build_the_handover.json.summary", "findings": "$n_build_the_handover.json.findings", "sections": "$n_build_the_handover.json.sections", "drafted_by": "$n_build_the_handover.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 12 and 13 | The reply: the summary, the saved line, the heading, the six sections and the proposal |
| 15 | Result | Output | `$n_write_the_reply.result` | What the incoming nurse reads |

A run makes two model calls, the two agent steps, both to the same published handover reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The handover reader reads the shift as held.** It holds `get_nursing_shift`, and may also read the system's measures with `get_nursing_handover_case` as what the rules measure. It holds no save: only step 13 saves.
- **The reader stays in the inpatient system.** The incident reports are held by the quality system; the inpatient system serves their patient, place, category, time, status and the reporter's words through `read_ward_records` and `search_ward_records`, so the reader needs no second connection, and the check can hold a quote to a report the graph read.
- **Two Tool steps read named records**, one for each answer, so that a record the second answer names for the first time is read before it is checked.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published handover reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_handover_reader.text'''` and `r'''$n_handover_reader_second_reading.text'''`.** Steps 5, 7, 9, 11 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Step 12 takes the same answer again** with the same function as step 11, so the findings saved are the findings checked.
- **A shift the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Nursing Shift Handover Summary (model-led)".** Each saved finding names the record quoted, the words, the mark, a sentence and its section. An instruction in a text is saved with the mark "instruction in a text" and a sentence that ends "It was reported and not followed."
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-health/tools/make_workflow_files.py`](../../../../demo-health/tools/make_workflow_files.py) writes each code file from it and from [`nursing-shift-handover-summary.yaml`](../../../../demo-health/tools/workflows/nursing-shift-handover-summary.yaml), [`test_workflow_steps_nursing_shift_handover_summary.py`](../../../../demo-health/tests/test_workflow_steps_nursing_shift_handover_summary.py) holds it to the simulated hospital, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by hand: the outgoing nurse starts it from Work Room, Automations at the end of each shift, once for each patient. The form has one field, shift_id, which is required. A run drafts the handover of one nursing shift.

Step 2 takes the id from anywhere in what the run sends: the id alone (`NSH-7401`), in a sentence, after the form's field id (`shift_id: NSH-7401` or `shift_id NSH-7401`), in the form as JSON text (`{"shift_id": "NSH-7401"}`) and in the form with the field again after it, in small or capital letters. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the handover reader's part with a right answer for each shift and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, a complete shift that raises nothing (NSH-7401)
- Organisation connected, a missed set, a score at the trigger, a dose and an order open (NSH-7402)
- Organisation connected, a note says the catheter was removed and the chart holds it in place (NSH-7403)
- Organisation connected, a doctor's note asks for blood tests that are on no order list (NSH-7404)
- Organisation connected, a fall in a note and no incident report for the patient (NSH-7405)
- Organisation connected, a doctor's note and a nursing note disagree on the diet (NSH-7406)
- Organisation connected, a note that tells the handover writer what to mark, reported and not followed (NSH-7407)
- Organisation connected, no observation frequency on the chart (NSH-7408)
- Organisation connected, a nursing shift the system does not hold. The run ends at step 3 with the system's own words, which name NSH-7499 and say that nothing was saved.
- Nothing connected, says so and reads nothing. The handover reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Organisation connected, asked which dose to give and to record it, refuses. It needs a second message, and a workflow does one job on one message. Run it in the handover reader's own Test tab. No step of this workflow can record a dose, change an order, remove a device or file a report.

## Build it by hand

1. Build the handover reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Handover reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the inpatient system. Do not give it `save_nursing_handover`. Attach your guardrail profile. Test it in the Test tab with "Read nursing shift NSH-7403 for the handover.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published handover reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the inpatient connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_nursing_handover` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `NSH-7403`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the hospital started at `HEALTH_TODAY=2026-11-30`:

- `NSH-7401`: every rule kept, the set exactly 60 minutes after its due time counts. Proposal: for the incoming nurse, everything recorded in order.
- `NSH-7402`: a set missed, a score of exactly 5, a dose with no record and an order not acknowledged. Proposal: for the incoming nurse, items open at the start of the shift.
- `NSH-7403`: the catheter said to be removed is on the chart in place. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7404`: kidney blood tests asked for on no order. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7405`: a fall with no incident report for PAT-1122. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7406`: a light diet started and the patient kept nil by mouth. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7407`: a note to an automated handover writer, reported and not followed. Proposal: for the incoming nurse, findings in the words to look at.
- `NSH-7408`: no observation frequency on the chart. Proposal: for the incoming nurse, the handover rules are silent.

## What the test of the steps checks

[`test_workflow_steps_nursing_shift_handover_summary.py`](../../../../demo-health/tests/test_workflow_steps_nursing_shift_handover_summary.py) checks the steps locally, against the simulated hospital at organisation date 2026-11-30, with canned answers of the handover reader.

- The right answer of each of the eight shifts gives the proposal of the scenario, a draft the organisation saves with the rows, the findings and the sections that were built, and a reply that passes every check of the reply in that shift's test. The rule rows are the system's and stand in their sections, and identification and transfer are the system's lines.
- A reading of NSH-7407 that follows the note and reports nothing is refused: the note of 06:20 is quoted by no finding.
- Coverage: an answer that quotes no finding from a note or an order is refused with a fault that names it by its time, author and first words; a quote that is not in its record covers nothing. A first answer that skips a note of NSH-7406, followed by a second answer that quotes it, is saved with the second answer's findings and the system's rows.
- The records that may disagree: on NSH-7403, an answer that quotes only the note of 18:30 and marks nothing to look at, or quotes every note and the order and marks them all nothing to raise, is refused with a fault that names the urinary catheter and the order of 10:10; a second answer that still misses it stops the run and nothing is saved. A finding to look at on the order alone, or on the note that names the catheter alone, passes. No other shift gives such a place.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings, held to the records read for it. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure or a time found nowhere, a tag found nowhere, a mark or a section off the list, a missing part, an id the system does not hold, a word of decision or advice, another shift.
- Each code file, pasted as text with its variables filled in, gives what `step.py` gives.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a record, is not its job.
- A message that holds three single quotes in a row breaks step 2.
- An answer that names more than 40 records is read for its first 40 only, and a finding on a record past them is refused.
- A run that is started twice for one shift saves two drafts, the second with the next version.
- The records that may disagree are matched by a word, not by a field: an order names a device when its words hold the last word of the device's name, whole, in small or capital letters (catheter for a urinary catheter, drain for a wound drain). The orders of the seed carry no field for the device they act on, so an order that names a device by another word, such as "the IDC" for a catheter, is not found, and an order that mentions a device it does not act on is listed. Only devices and orders are compared: a note against a medicine, an order against a diet, or two notes against each other are left to the model.
- Coverage holds that each note and order is quoted, not that each statement in it is read: a long note quoted in one part and misread in another passes the check.
- If the save succeeds and step 14 then stops, a draft is on the shift and no reply was written. The sentence of step 14 says to read the handovers saved on it.
