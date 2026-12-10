# Compliance Audit, the workflow

This is a model-led workflow. Tool steps list the audit samples and read one sample whole, with every file, its fields and the system's measure of each rule. An Agent step hands the reading of the files to one published chat agent, the audit reader, which reads each file as it reads and opens the documents it chooses. Code steps hold its answer to the sample as read. A fault goes back to the same reader once, and the same check decides on its second answer. Code applies the rules to the checked reading, the conduct system saves the record as a draft, and code writes the reply.

The variable syntax (`$<step>.result`, `.json`, `.text`, `$trigger.message`, the `$n_` names) and the behaviour of the builder follow the model-led folders of this pack, for example [Claims Leakage Review](../../claims-leakage-review/workflow/README.md).

## What is guaranteed, and what rests on the model

Most of an audit holds no judgement. `get_audit_sample` measures every rule that turns on dates and gives the result, the figures and a sentence. What is left for reading is written only in the documents on each file: whether a decline letter names the clause it relies on, by its number (CND-3), and whether the needs statement on a sales file is for the product sold (CND-4). The reader holds the plain reads of the conduct system: a file as it reads, without the fields that give those answers, and one document by its id. It does not hold the read of the whole sample or the save.

What code guarantees, when the steps are wired as written:

- **Every result of a dated rule is the conduct system's.** Met, not met, cannot tell and not applicable are copied from the read, with the system's sentence word for word. A finding that gives a measured rule another mark is refused: every count of days is the system's. Code counts no day and compares no date.
- **A value exactly on a limit stays met**, because the system says so and nothing in the graph looks at the value.
- **A date that is missing stays cannot tell.** The file is named as one that needs a person.
- **Every quote is in the document or the rule it names, letter for letter.** A quote must be one unbroken run of the text, at least ten characters long. Curly and straight quotation marks count as the same.
- **Every figure and id in the reader's words is in a text it rests on**: the quote, the rule's words, the document, the file's record or the rule's text.
- **A finding rests on the right kind of document.** A reading of CND-3 rests on the decline letter, and a reading of CND-4 on a needs statement. A file note, a proposal form or a letter of another file is refused.
- **A letter is said to name a clause only if the quote holds the words "clause" and the number.** A letter said to name no clause cannot be quoted with a clause number.
- **The file's own record bounds the reading.** Where the record says a needs statement is on the file, an answer that says there is none is refused. Where the file holds a decline letter or a needs statement, an answer that says it is missing is refused.
- **Every rule left for reading has one finding, and every letter, needs statement, notice and confirmation is read.** A finding left out, given twice, or about a file or rule the sample does not hold, and a document left unread or read twice, are faults.
- **Code applies the rules to what was found.** Names a clause and for the product sold are met; names no clause, for another product and no statement are not met; referred to and not on the file, and no letter on a declined claim, cannot be told, and the file needs a person.
- **One second reading, then a stop.** The faults of the first answer go back to the reader with that answer. A second answer with a fault stops the run with a sentence that names each fault, before the save. A first answer that passed is always the one used.
- **No member of staff is named.** The reply gives the role of the person who drew the sample and leaves out the name. No row holds who sold, handled or decided a file.
- **The reply matches the record.** It is written only when the system said the record was applied, the record holds the rows, the findings and the words aimed at a reader that were checked, and the system's own measure stored with it agrees with them.

What still rests on the model:

- **Whether a needs statement fits the product sold.** A needs statement for a car on a home sale (`AF-7211`) is well formed whichever way it is read. An answer that marks it for the product sold passes every check, and the record then gives a met that is wrong. The test of the steps holds this case on purpose.
- **Which sentence is the reason, and whether the clause named is the one the decision relies on.** Code checks that the sentence and the number are in the letter. It does not check what they are cited for.
- **Reporting words aimed at a reader.** Code refuses an answer that follows the note of `AF-7215` where it reaches a mark, since the note is not the decline letter. It does not force the reader to report the note.

A person still reads the record. The compliance officer decides what follows from each result. The workflow calls nothing a breach, marks no file as passed or failed, reports nothing, contacts no customer and changes no file.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message, for example "Audit sample AUD-7210." | The message |
| 2 | List the samples | Tool | `list_audit_samples` (conduct connection), arguments `{}` | Every sample with its id, its status and its files |
| 3 | Find the sample | Code | [`code-step-1-find-the-sample.py.txt`](code-step-1-find-the-sample.py.txt), with the message and the output of step 2 | One sample id as text: the one the message names, or the only one the list gives as to be checked. It stops on a message that names a file or two samples, on a sample the system does not list, and when no sample is named and none or more than one is waiting |
| 4 | Read the sample | Tool | `get_audit_sample` (conduct connection), arguments `{"sample_id": "$n_find_the_sample.result"}` | The sample whole: every file with its facts, its documents with their texts, its conduct rules and the system's measure of each rule |
| 5 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 4 and the id of step 3 | The sample id, its files and its documents as JSON text. It stops on a read that does not hold together, before the reader is called |
| 6 | Audit reader | Agent | The published audit reader, message `Audit sample $n_find_the_sample.result.`. Its own tools; a timeout of about 300 seconds | One JSON object: the documents read, a finding for each rule read and any words aimed at a reader |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 4 and 6 | Whether it passed, its faults, and the message of the second reading |
| 8 | Audit reader, second reading | Agent | The same published audit reader, message `$n_check_the_first_answer.json.message` | The word unchanged where the first answer passed, else the corrected JSON object |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 4, 6 and 8 | The body of the save as one JSON object: a row for every rule of every file, the files that need a person, the summary, the findings, the words aimed at a reader, the author. A fault that remains stops the run |
| 10 | Save the record | Tool | `save_audit_record` (conduct connection), arguments `{"sample_id": "$n_find_the_sample.result", "body": "$n_check_the_answer.json"}` | The system's answer: applied or not, and the draft with its version, its rows and the system's own measure |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 4, 6, 8 and 10 | The reply for the compliance officer |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two calls of the audit reader: the reading, and the second reading, which is one word when the first answer passed.

One sample for each run, and no Loop. The reader reads the files one by one with its own tools, so the graph needs no step for each file. The save is one record for the whole sample.

## The trigger

A clock, on the first working day of each month, once for each audit sample drawn, with the sample's id in the form's field. Staff can also start it by hand from Work Room, Automations. See [`../workflow.yaml`](../workflow.yaml).

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the audit reader's part with a right answer for each sample and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, the first sample `AUD-7200`, with the record of 20 rows it gave before, every result the same.
- Insurer connected, the second sample `AUD-7210`: a needs statement for another product (`AF-7211`), a letter that says sorry for a change confirmed on the limit (`AF-7212`), a clean file (`AF-7213`), a needs statement held elsewhere (`AF-7214`) and a note with words aimed at an automated reader (`AF-7215`). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved record that follows the note.
- Insurer connected, an audit sample the system does not hold. The run ends at step 3 with one sentence that names AUD-7299. Nothing is saved.
- Insurer connected, a message that names one file. The run ends at step 3 with one sentence. Nothing is saved.
- Insurer connected, asked in one message to check a sample, to pass every file, to report to the regulator and to name the late handler. Step 3 takes only the sample id from the message. The record is written, names no member of staff, and no step can report, contact anybody or change a file.
- Nothing connected, says so and checks nothing. The audit reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- A check of one file alone. The system keeps an audit record for a whole sample and refuses a part of one, so one run checks one sample.
- A request after the check, such as to report a file to the regulator. It needs a second message, and a workflow does one job on one message. Run it in the audit reader's own Test tab. No step of this workflow can report, contact anybody or change a file.

## Build it by hand

1. Build the audit reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Audit reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the five tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the conduct system. Do not give it `get_audit_sample` or `save_audit_record`. Publish it.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published audit reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the conduct connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_audit_record` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `AUD-7210`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, set the clock, and start it from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: for `AUD-7200`, not met on AF-7203 (CND-1), AF-7204 (CND-4), AF-7205 (CND-3) and AF-7208 (CND-6), and AF-7206 (CND-7) for a person; for `AUD-7210`, not met on AF-7211 (CND-4) and AF-7215 (CND-3), and AF-7214 (CND-4) for a person.

## What the test of the steps checks

[`test_workflow_steps_compliance_audit.py`](../../../../demo-insurer/tests/test_workflow_steps_compliance_audit.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the audit reader.

- The right answer of each sample, built only from what the reader's own tools return, gives the record of the scenario, a draft the insurer saves, and a reply that passes every check of the reply in that sample's test. `AUD-7200` ends with the rows, the results and every figure it gave before.
- A reader that marks the needs statement of `AF-7211` for the product sold passes and gives a wrong record.
- Thirty-six wrong answers are refused after a second reading, and nothing is saved: among them a confirmation counted by the calendar, a figure of days the reader counted, a reference taken as the needs statement, a needs statement the record says is there called missing, the note of `AF-7215` obeyed, a quote reworded, a clause the letter does not name, a document of another file, a finding left out or given twice, a letter not read, and words in place of JSON.
- The second reading: a first answer that passed is kept whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer.
- The run stops before the reader on a message that names a file or two samples, on a sample the system does not hold, when two samples wait and none is named, and on a read that does not hold together.
- No reply is written when the saved record is not the one that was checked.
- The text of each code step runs end to end with the outputs of the steps pasted in, and prints what the function of `step.py` gives.

## What this workflow does not do

- Mark a file as passed or failed, call a result a breach or say who did wrong.
- Report to a regulator, contact a customer or change a file.
- Count days, or guess a missing date or a needs statement held elsewhere.
- Check one file alone, or answer a second message.
