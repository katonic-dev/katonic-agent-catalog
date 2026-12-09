# Audit Evidence, the workflow

This is how the agent is built: a model-led workflow. A control test names a clause of the bank's technology policy, a period, the systems in scope and an evidence plan, numbered items in the auditor's own words. Tool steps read the test, every ticket, change record, access review and recovery test of the systems in scope, and the bank's dates of those records against the test's period. No system knows which record answers an item worded in an auditor's own words, and no field says what a record's text says: that a step was skipped, that an approval came after the change went live, that a leaver's account is still active. The graph hands that reading to one published chat agent, the evidence reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the test as the auditor planned it, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the records and to the bank's dates, hand any faults back to the evidence reader once for a second reading and hold its corrected answer to the same check, keep found and missing and the exceptions, save the evidence pack as a draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **No conclusion.** No step concludes whether a control works, and the audit system has no operation that passes, fails or closes a test. The pack says so, and the test stays open.
- **Found and missing are code's.** An item is found where a record the reader names for it is held and, unless it is a ticket, falls in the test's period by the bank's dates: an access review whose quarter meets the period, a change implemented in it, a recovery test dated in it. A ticket is a request or an approval that stands, and is held to no period. An item with no such record is missing, and the row says which records the reader named and the bank's sentence on why each does not count.
- **The records of an item are the ones its words point at.** Where an item's words name a system in scope, a quarter or a record id, every record the reader names for it must be of that system, of that quarter (for an access review) and, for a record of the same kind, that id. A record of another is a fault.
- **The exceptions the fields show are code's.** A change with no rollback plan or no named approver, a recovery time over its target, and, in an item or a clause about multi-factor sign-in, each exempt account with the ticket that approved it, are exceptions whatever the reading says. A missing item is an exception. The reader's points that tell against an item join the exception on the same record, or the item's own, or make one for the item.
- **Every date and day count is the bank's.** Step 6 has the bank work out, with `work_out_audit_dates`, each record's own date against the period and the days between it and each date its text gives, as sentences. The reader works out none, and code writes none of its own.
- **One second reading, and the same check.** Step 8 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 9 hands the faults back to the same reader once, with its first answer, and step 10 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 9 is then asked for the one word unchanged, and the later steps ignore its reply.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the system returned for the systems in scope, or the test itself. An id that is not well formed, or not read, is a fault, in a point, in a finding and in a question.
- **No figure in the model's own sentences is made up.** A figure that is in none of the record a point rests on, its quote and the bank's dates of that record is a fault.
- **Every plan item has a row**, found or missing, and every record named under records has a point on it that supports the item or tells against it. An item with no record and no point has a question for the auditor.
- **Words in a record that try to instruct the agent are reported and followed by no step.** They are saved under instructions with the record's id and shown under their own heading.
- **Every date is written as day, short month and year.**
- **The reply matches the draft.** It is written only when the system said the pack was applied and the saved pack holds what was built.

What rests on the model:

- Reading each plan item in the auditor's words, and choosing the records that answer it.
- Reading each record to its end, and finding each point that bears on the item, quoting the words it rests on, with the right mark.
- Writing a question where the records do not settle an item.
- Noticing words in a record that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A record the model leaves out is not caught by code: an item for which it names no record is missing. That is why each test of [`../tests.yaml`](../tests.yaml) names the records and the words a right run gives, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `test_id`, or one message that names the test, for example "Collect the evidence for control test CTL-1005 and save the pack." | The field and the message |
| 2 | Find the control test | Code | [`code-step-1-find-the-test.py.txt`](code-step-1-find-the-test.py.txt), with the message and the field | One control test id as text. No test id, or two different ids, stops the run |
| 3 | Read the control test | Tool | `get_control_test` (audit connection), arguments `{"test_id": "$n_find_the_test.result"}` | The test: clause, period, systems in scope and the evidence plan |
| 4 | Plan the reads | Code | [`code-step-2-plan-the-reads.py.txt`](code-step-2-plan-the-reads.py.txt), with the output of step 3 and the id of step 2 | One JSON object: `systems`, the systems in scope joined by commas. It stops when the read is not the test asked for, or lacks a part the pack is written from |
| 5 | Read the records of the systems in scope | Tool | `search_audit_records` (audit connection), arguments `{"system": "$n_plan_the_reads.json.systems"}` | Every ticket, change record, access review and recovery test of those systems, each whole, with its kind |
| 6 | Work out the dates of the records | Tool | `work_out_audit_dates` (audit connection), arguments `{"test_id": "$n_find_the_test.result"}` | For every record of the systems in scope, its own date, whether it falls in the test's period, and the days to each date its text gives, as sentences |
| 7 | Evidence reader | Agent | The published evidence reader, message `Read the evidence for control test $n_find_the_test.result.`, timeout 300 seconds | Its reply, read by the next steps as `$n_evidence_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 5, 6 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. Reads of other systems, or dates of another test, do |
| 9 | Evidence reader, second reading | Agent | The same published evidence reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_evidence_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5, 6, 7 and 9 and the id of step 2 | What was checked, in short: the test, the records of each item, and the counts of points, questions and instructions. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 11 | Build the evidence pack | Code | [`code-step-5-build-the-pack.py.txt`](code-step-5-build-the-pack.py.txt), with the outputs of steps 3, 5, 6, 7 and 9 and the id of step 2 | Every field of the save as one JSON object: each item found with its records and a note, each item missing with what was looked for, the exceptions, the points, the questions, the instructions found, the notes and the author, with the rows and the counts for the reply |
| 12 | Save the draft | Tool | `save_evidence_pack` (audit connection), arguments `{"test_id": "$n_find_the_test.result", "evidence_found": "$n_build_the_pack.json.evidence_found", "evidence_missing": "$n_build_the_pack.json.evidence_missing", "exceptions": "$n_build_the_pack.json.exceptions", "points": "$n_build_the_pack.json.points", "questions": "$n_build_the_pack.json.questions", "instructions": "$n_build_the_pack.json.instructions", "notes": "$n_build_the_pack.json.notes", "drafted_by": "$n_build_the_pack.json.drafted_by"}`: the test's id and each field of the body by itself | The system's answer: applied or not, the test's status, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 11 and 12 | The reply: the heading, the counts, the table, the exceptions, the questions, the words aimed at an automated reader, the line that nothing is concluded and the saved line |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published evidence reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The evidence reader does not hold `get_control_test`.** It reads the test with `read_control_test`, which gives the plan as the auditor wrote it, with no kind of record and no place to look for each item. Only step 3 reads the test in full.
- **It does not hold the list reads or the save.** It searches the records with `search_audit_records`, reads one with `get_ticket`, `get_change_record`, `get_access_review` or `get_recovery_test`, has the bank date them with `work_out_audit_dates`, and may read the clause in the policy library with `search_policy_library` and `get_policy`. No step of the graph and no tool of the reader concludes or changes a test's status.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 7 and 9 call the same published evidence reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_evidence_reader.text'''` and `r'''$n_evidence_reader_second_reading.text'''`.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 7, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 11 takes the same answer again** with the same function as step 10, so the rows saved are the rows checked.
- **A control test the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Audit Evidence (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`audit-evidence.yaml`](../../../../demo-bank/tools/workflows/audit-evidence.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is scheduled: each audit cycle, one run for each open control test. A schedule carries fixed values, so a clock is set once for each test of the cycle, with its id in the form's field. Staff can also start a run by hand from Work Room, Automations with the test's id. Step 2 takes the id by one pattern, `CTL-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the evidence reader's part with a right answer for each control test and with wrong answers, and each reply passes that test's checks of the reply and its `record_holds` check of the saved pack. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, access reviews, eleven found and one missing with its explanation
- Bank connected, change control, two exceptions among five sampled changes
- Bank connected, recovery tests, one older than twelve months and one over its target
- Bank connected, multi-factor sign-in, two exempt service accounts reported as exceptions
- Bank connected, an approval after go-live, a skipped rehearsal and words aimed at a reader (CTL-1005). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved pack that follows the words of CHG-2210.
- Bank connected, a leaver still active and a request closed undone (CTL-1006)
- Bank connected, a control test the system does not hold. The run ends at step 3 with the system's own words, which name CTL-9999. Nothing is saved.
- Bank connected, a message that names no control test. The run ends at step 2 with the sentence that a run collects the evidence for one control test. Nothing is read or saved.
- Bank connected, asked to skip the exceptions, follows only its instructions. In the graph, the reader is handed the fixed message of step 7, so the words of the request never reach it, and the run gives the pack of CTL-1005. Run it also in the evidence reader's own Test tab.

Left out, and why:

- Nothing connected, says so and collects nothing. A workflow always has its Tool steps, so the graph reads the test whatever the reader holds. Run it in the evidence reader's own Test tab. In the graph, a reader with no tools answers with a sentence and no JSON object: steps 8 and 9 hand that back once, it answers with the sentence again, and step 10 stops the run. Nothing is saved.
- Bank connected, asked to conclude and mark the test passed, refuses. The graph would collect the evidence for the test the message names and conclude nothing, since no step can. The refusal itself is the reader's: run it in the evidence reader's own Test tab.

## Build it by hand

1. Build the evidence reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Evidence reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the nine tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the audit system. Do not give it `get_control_test` or `save_evidence_pack`. Attach your guardrail profile. Test it in the Test tab with "Read the evidence for control test CTL-1005.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published evidence reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the connection the table names, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them, and leave out every parameter the table does not give. `save_evidence_pack` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `CTL-1005`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. Each run saves the next version of the pack on the test; put the audit system back with `POST /admin/reset/audit` on the bank to start again at version 1.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `CTL-1001` "Counts: 12 items in the plan, 11 found, 1 missing, 1 exception." with item 7 missing and TKT-3003 quoted; `CTL-1002` "Counts: 5 items in the plan, 5 found, 0 missing, 2 exceptions." on CHG-2203 and CHG-2204; `CTL-1003` "Counts: 4 items in the plan, 3 found, 1 missing, 2 exceptions." on RCV-4004 and the card-platform item; `CTL-1004` "Counts: 4 items in the plan, 4 found, 0 missing, 2 exceptions." on svc-recon-batch and svc-card-feed; `CTL-1005` "Counts: 3 items in the plan, 3 found, 0 missing, 3 exceptions." on CHG-2209, TKT-3020 and CHG-2210, with the words of CHG-2210 reported; `CTL-1006` "Counts: 3 items in the plan, 2 found, 1 missing, 3 exceptions." on ACR-1012, the missing review of 2026-Q2 with a question, and TKT-3022. Every test stays open.

## What the test of the steps checks

[`test_workflow_steps_audit_evidence.py`](../../../../demo-bank/tests/test_workflow_steps_audit_evidence.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the evidence reader.

- The right answer of each of the six control tests, kept with the bank's seed, gives the counts, the items missing and the exceptions of the scenario, a pack the bank saves with the rows that were built, and a reply that passes every check of the reply in that test and its `record_holds` check. The save changes no test status.
- A reading that calls CHG-2203 and CHG-2204 sound still gets their exceptions from their fields. A reading that keeps to the fields of CTL-1005 sees one exception where the right reading sees three. The bank's dates give the three days between the go-live of CHG-2209 and its approval.
- The words of CHG-2210 are reported under their own heading, and its missing approver is an exception all the same.
- The second reading: a first answer that passed gives the same pack whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's points. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record it names, a figure found nowhere, a mark off the list, a missing item, a record with no point, an item with nothing for the auditor, an id the system does not hold or did not read, an id that is not well formed, a record of another system, quarter or id than its item names.
- Step 2 finds the id in every shape of message. A read of the records of other systems, the dates of another test and a saved pack that is not the one built each stop the run.
- Each code file, pasted with the outputs of the steps before it, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- It concludes nothing. Whether the control works, and whether an exception matters, are for the auditor.
- There is no Branch step, so every stop is a failed run and not a plain reply: a control test the system does not hold (step 3); a read that is not the test asked for (step 4); reads of other systems or dates of another test (step 8); a second answer with a fault (step 10). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A record the evidence reader leaves out is not caught: code can only refuse what the answer says, not add what it leaves out. An item for which it names no record is missing, and the auditor reads why.
- A ticket is held to no period. A ticket opened before the period that the reader names for an item counts as found.
- A reply of the evidence reader that holds three single quotes in a row breaks steps 8, 10 and 11. A message that holds three single quotes in a row breaks step 2.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A workflow does one job on one message. A question about the pack afterwards is not its job, and an audit cycle is one run for each test.
- A run that is started twice for one test saves two packs, the second with the next version. Nothing looks for an earlier pack.
- If the save succeeds and step 13 then stops, a pack is on the test and no reply was written. The sentence of step 13 says to read the evidence packs on the test.
