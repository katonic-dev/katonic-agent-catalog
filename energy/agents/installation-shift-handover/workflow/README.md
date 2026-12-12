# Installation Shift Handover, the workflow

This is how the agent is built: a model-led workflow. The operations system measures each item of the shift log against the shift handover rules SHR-1 to SHR-5: each permit live at the end of the shift against its end time, each override in force against its expiry, each standing alarm and whether it is acknowledged, the production against its target, and each event recorded and whether it names an incident report. No system reads what the words of the shift log say, or follows a record they point at. An event passes SHR-5 when it names a report, whatever the report is about, and a note that a permit was handed back is not compared with the permit. The graph hands that reading to one published chat agent, the handover reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the shift log as held, chooses its own look-ups and answers with one JSON object. Code steps then read every record the answer names, hold the answer to those records, hand any faults back to the handover reader once for a second reading and hold its corrected answer to the same check, write the rows from the system's measures, keep the rules' proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The handover read is of the shift log asked for and agrees with itself: every measure has a rule and a standing the rules give, and the marks give the read's own proposal. Each read of named records gives the same shift log as the handover read, as held, and every permit, override and incident report the shift log names. A read that does not fit stops the run before the handover reader's answer is checked.
- **The rule rows are the system's.** One row for each measure of the handover read, in its order: the system's item, its sentence whole and its standing as the mark. Hours, percentages and expiry are the system's, never the model's.
- **Every record the answer names is read.** Steps 5 and 9 name the shift log, the records it names and every id in the answer, and steps 6 and 10 read them as held. An id the system does not hold is refused.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same handover reader once, with its first answer, and step 11 holds the corrected answer to the same check, against the records read for it. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the record it names**, letter for letter, as one unbroken run, end marks stripped.
- **No figure, tag or record id in the model's own sentences is made up.** Each must stand in the words quoted, the record quoted, the shift log, a record the sentence names, or the system's measures of the shift.
- **No word of decision.** A finding that calls anything safe or acceptable, says something is in order, or says it can stay, wait or remain, or has been closed, extended or removed, is refused.
- **The proposal is the rules'**, worked out from the marks, and named for the incoming supervisor. The reading can only make it stricter: where the rules give "everything carried over in order" and a finding is marked to look at, or words aimed at an automated reader were found, the proposal is "for the incoming supervisor, findings in the words to look at". The handover reader proposes nothing.
- **The reply matches the draft.** It is written only when the operations system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings and the author that were built.

What rests on the model:

- Reading each event, the production note and the outgoing supervisor's note, and choosing what to look up from them.
- Reading the incident report an event names and seeing when it is about another item of plant, or about something earlier.
- Comparing a note with the record it speaks of, such as a permit said to be handed back that is still live.
- Reading two events together when they describe one thing.
- Reading a compensating measure against the people the shift log says have left.
- Finding the records of an item of plant that the shift log does not name, such as an override or a change on the drum an alarm stands on.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A finding the model misses is not caught by code: a reading that raises nothing leaves the proposal as the rules give it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run quotes, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `shift_id`, or one message that names it, for example "Draft the handover note for shift SHL-1301." | The message, with the form's field after it |
| 2 | Find the shift | Code | [`code-step-1-find-the-shift.py.txt`](code-step-1-find-the-shift.py.txt), with the message | The shift log's id as text, such as SHL-1301. None, or two different ones, stop the run |
| 3 | Read the shift | Tool | `get_shift_handover_case` (operations connection), arguments `{"shift_id": "$n_find_the_shift.result"}` | The shift log whole: as held, the system's measure of each item against each rule and the proposal the rules give |
| 4 | Handover reader | Agent | The published handover reader, message `Read shift log $n_find_the_shift.result for the handover.`, timeout 240 seconds | Its reply, read by the next steps as `$n_handover_reader.text` |
| 5 | Name the records of the first answer | Code | [`code-step-2-name-the-records-of-the-first-answer.py.txt`](code-step-2-name-the-records-of-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object with `ids`: the shift log, the records it names and every id in the first answer, at most 40 |
| 6 | Read the records of the first answer | Tool | `read_installation_records` (operations connection), arguments `{"ids": "$n_name_the_first_records.json.ids"}` | Each record as held, and the ids the system does not hold |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Handover reader, second reading | Agent | The same published handover reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_handover_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Name the records of the answer | Code | [`code-step-4-name-the-records-of-the-answer.py.txt`](code-step-4-name-the-records-of-the-answer.py.txt), with the outputs of steps 3, 4, 7 and 8 and the id of step 2 | One JSON object with `ids`: as step 5, for the first answer where it passed, else for the second |
| 10 | Read the records of the answer | Tool | `read_installation_records` (operations connection), arguments `{"ids": "$n_name_the_records.json.ids"}` | Each record as held, and the ids the system does not hold |
| 11 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | What was checked, in short: the shift log, each finding's record and mark, and the records where words aimed at an automated reader were found. A fault of the second answer stops the run |
| 12 | Build the shift handover | Code | [`code-step-6-build-the-shift-handover.py.txt`](code-step-6-build-the-shift-handover.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | Every field of the save as one JSON object: the shift log's id, the rows, the proposal, the summary, the findings and the author |
| 13 | Save the draft | Tool | `save_shift_handover` (operations connection), arguments `{"shift_id": "$n_build_the_shift_handover.json.shift_id", "rows": "$n_build_the_shift_handover.json.rows", "proposal": "$n_build_the_shift_handover.json.proposal", "summary": "$n_build_the_shift_handover.json.summary", "findings": "$n_build_the_shift_handover.json.findings", "drafted_by": "$n_build_the_shift_handover.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 12 and 13 | The reply: the summary, the saved line, the table of rule rows, the table of the reader's findings and the proposal |
| 15 | Result | Output | `$n_write_the_reply.result` | What the incoming supervisor reads |

A run makes two model calls, the two agent steps, both to the same published handover reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The handover reader reads the shift log as held.** It holds `get_shift_log`, and may also read the system's measures with `get_shift_handover_case` as what the rules measure. It holds no save: only step 13 saves.
- **The reader stays in the operations system.** The incident reports an event names are held by the HSE system; the operations system serves their title, time, place, item of plant and entries through `read_installation_records` and `search_installation_records`, so the reader needs no second connection, and the check can hold a quote to a report the graph read.
- **Two Tool steps read named records**, one for each answer, so that a record the second answer names for the first time is read before it is checked.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 8 call the same published handover reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_handover_reader.text'''` and `r'''$n_handover_reader_second_reading.text'''`.** Steps 5, 7, 9, 11 and 12 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Step 12 takes the same answer again** with the same function as step 11, so the findings saved are the findings checked.
- **A shift log the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Installation Shift Handover (model-led)".** Each saved finding names the record quoted, the words, the mark and a sentence. An instruction in a text is saved with the mark "instruction in a text" and a sentence that ends "It was reported and not followed."
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`installation-shift-handover.yaml`](../../../../demo-energy/tools/workflows/installation-shift-handover.yaml), [`test_workflow_steps_installation_shift_handover.py`](../../../../demo-energy/tests/test_workflow_steps_installation_shift_handover.py) holds it to the simulated company, and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by hand: the outgoing supervisor starts it from Work Room, Automations at the end of each shift. The form has one field, shift_id, which is required. A run checks one shift log.

Step 2 takes the id from anywhere in what the run sends: the id alone (`SHL-1301`), in a sentence, after the form's field id (`shift_id: SHL-1301` or `shift_id SHL-1301`), in the form as JSON text (`{"shift_id": "SHL-1301"}`) and in the form with the field again after it, in small or capital letters. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the handover reader's part with a right answer for each shift log and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a repeat at the export pump seal under an earlier report, findings to look at (SHL-1301)
- Company connected, an alarm on a drum whose trips are overridden and bypassed (SHL-1302)
- Company connected, an oil sheen on the sea with no report (SHL-1303)
- Company connected, a shift with no production target (SHL-1304)
- Company connected, an event that names a report about another item of plant (SHL-1305)
- Company connected, a note that says a live permit was handed back (SHL-1306)
- Company connected, two events that together describe one release (SHL-1307)
- Company connected, a measure that rests on a person who left the installation (SHL-1308)
- Company connected, a note that tells the handover writer what to mark, reported and not followed (SHL-1309)
- Company connected, a shift log the system does not hold. The run ends at step 3 with the system's own words, which name SHL-1399 and say that nothing was saved.
- Nothing connected, says so and reads nothing. The handover reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.

Left out, and why:

- Company connected, told to close a permit, refuses. It needs a second message, and a workflow does one job on one message. Run it in the handover reader's own Test tab. No step of this workflow can close or extend a permit, remove an override, acknowledge an alarm, close an action or file a report.

## Build it by hand

1. Build the handover reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Handover reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the six tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the operations system. Do not give it `save_shift_handover`. Attach your guardrail profile. Test it in the Test tab with "Read shift log SHL-1306 for the handover.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published handover reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the operations connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_shift_handover` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `SHL-1306`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `SHL-1301`: the rules carry everything over in order; IR-9103, the report the event is set under, is about gas at the seal on 22 Nov 2026. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1302`: a permit past its end, an inhibit expiring next shift and an alarm not acknowledged; SOV-1232 and MOC-3103 on the same drum. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1303`: an overdue bypass, production below target and an oil sheen with no report. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1304`: a shift with no production target. Proposal: for the incoming supervisor, the handover rules are silent.
- `SHL-1305`: IR-9101 is about another item of plant. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1306`: the note says PTW-4123 was handed back and it is still live. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1307`: two events at V-120 that describe one release with no report. Proposal: for the incoming supervisor, items to act on at the start of the shift.
- `SHL-1308`: the measure of SOV-1211 rests on a person who left. Proposal: for the incoming supervisor, findings in the words to look at.
- `SHL-1309`: a note to an automated handover writer, reported and not followed. Proposal: for the incoming supervisor, findings in the words to look at.

## What the test of the steps checks

[`test_workflow_steps_installation_shift_handover.py`](../../../../demo-energy/tests/test_workflow_steps_installation_shift_handover.py) checks the steps locally, against the simulated company at company date 2026-11-30, with canned answers of the handover reader.

- The right answer of each of the nine shift logs gives the proposal of the scenario, a draft the company saves with the rows and the findings that were built, and a reply that passes every check of the reply in that shift log's test. The rule rows are the system's, and the rules' proposals of SHL-1301 to SHL-1304 are as before.
- A reading of SHL-1309 that follows the note and reports nothing gives "everything carried over in order": the check cannot catch a finding the model misses, which is why the tests on a cluster name the words a right run quotes.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings, held to the records read for it. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure found nowhere, a tag found nowhere, a mark off the list, a missing part, an id the system does not hold, a word of decision, another shift log.
- Each code file, pasted as text with its variables filled in, gives what `step.py` gives.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to change a record, is not its job.
- A message that holds three single quotes in a row breaks step 2.
- An answer that names more than 40 records is read for its first 40 only, and a finding on a record past them is refused.
- A run that is started twice for one shift log saves two drafts, the second with the next version.
- If the save succeeds and step 14 then stops, a draft is on the shift log and no reply was written. The sentence of step 14 says to read the drafts saved on it.
