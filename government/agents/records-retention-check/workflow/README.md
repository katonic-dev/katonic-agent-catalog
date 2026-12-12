# Records Classification and Retention, the workflow

This is how the agent is built: a model-led workflow. A file's label does not always say what the file holds, and no system reads its pages. The graph reads the samples of every file of the series and the retention schedule as text with two Tool steps, and hands the reading to one published chat agent, the file classifier, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the records system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the series, the schedule and the samples and answers with one JSON object. Code steps then hold that answer to the samples and the schedule as read, hand any faults back to the file classifier once for a second reading and hold its corrected answer to the same check, ask the records system to work out each date, the end of each period, the holds and each file's standing, write the rows in a fixed order, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same file classifier once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and step 8 ignores its reply.
- **Every file of the series is accounted for**, once, and no file of another series is given.
- **Every class is one the schedule holds, and every page belongs to its file.** An id that is not of the series or not in the schedule is a fault.
- **Every quote is on its page or in its class**, letter for letter, end marks stripped: the page's words and the schedule's words of each kind of record, the words of a file not covered, each note and each instruction.
- **Every trigger is the schedule's trigger of its class**, and every trigger date is on its page as written. The model writes the date as the page does; the system reads it.
- **No figure in the model's own sentences is made up**, and no sentence of the model says a date has passed, a file is due, or a file should be destroyed or transferred.
- **Every date, the end of each period, the class that governs a file of two kinds, the holds and each file's standing are the system's.** The model works out none of them. The system names every id it does not hold, and code stops on one. The save refuses a class the schedule does not hold, a page or a file not of the series and a quote not on its page or in its class again.
- **Where the label names another class than the reading**, a row says so. **Where the reading and the records differ**, on a closure date, on a closed file read with no trigger date, or on a hold noted in the words with no hold recorded, a row says so, marked disagree, and the draft goes to the records manager.
- **The rows are in a fixed order**: the series, then each file in the order kept, ending with the system's standing and its sentence.
- **The proposal is chosen by code**, the first that holds: a file the schedule cannot settle; a reading the records differ from; files due for disposal; files due for review; nothing due. A note for the records manager and an instruction in a file change none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading the sample of every file and seeing what the file holds, whatever its label says.
- Choosing the class by what the schedule says it covers and does not cover, and seeing a file of two kinds, a file the schedule does not cover and a sample that does not settle it.
- Finding the date that starts each class's clock, including one only a letter inside the file gives and a child's date of birth.
- Noticing what the records manager should see before any disposal, such as a third party's personal details or words that ask for papers to be kept, and an instruction written into a page.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code, except a file it leaves out altogether. A wrong class with right quotes, or a wrong date that is on the page, is caught only where the trigger or the records say otherwise. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `series_id`, or one message that names the file series, for example "Check the retention of file series FSR-4606." | The field and the message |
| 2 | Find the series | Code | [`code-step-1-find-the-series.py.txt`](code-step-1-find-the-series.py.txt), with the message and the field | One series id as text. No id, or two different ids, stops the run |
| 3 | Read the samples | Tool | `read_file_samples` (records system connection), arguments `{"series_id": "$n_find_the_series.result"}` | The series and the sample of every file, page by page |
| 4 | Read the schedule | Tool | `get_retention_schedule_text` (records system connection), no arguments | The schedule as text, class by class |
| 5 | File classifier | Agent | The published file classifier, message `Classify the files of file series $n_find_the_series.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_file_classifier.text` |
| 6 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another series does |
| 7 | File classifier, second reading | Agent | The same published file classifier, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_file_classifier_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The figures question as one JSON object: for each file the outcome and each class with the page and the words of its trigger date. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the figures | Tool | `work_out_retention_figures` (records system connection), arguments `{"series_id": "$n_find_the_series.result", "files": "$n_check_the_answer.json.files"}` | Each date read, the end of each period and whether it has passed, the class that governs, the holds, the label that differs, a standing with a sentence for each file, the counts, and every id not held |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 | Every field of the save as one JSON object. An id the system does not hold stops the run |
| 11 | Save the draft | Tool | `save_records_classification` (records system connection), arguments `{"series_id": "$n_find_the_series.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: a summary, the saved line, the table and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published file classifier, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published file classifier. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Steps 3 and 4 read the samples and the schedule for the code steps.** The file classifier reads them again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_file_classifier.text'''` and `r'''$n_file_classifier_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 10 takes the same answer again** with the same function as step 8, so the rows saved are the rows checked, and then sets them beside the system's figures.
- **The author on the draft is "Records Classification and Retention (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`records-retention-check.yaml`](../../../../demo-municipality/tools/workflows/records-retention-check.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the records manager starts it by hand from Work Room, Automations, taking up a file series for its retention check. The form has one field, the series' id. Step 2 takes the id by one pattern, `FSR-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the file classifier's part with a right answer for each series and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, nothing in the series is due
- Authority connected, files due for disposal, one on the day of the check
- Authority connected, a file due for review and a file under a legal hold
- Authority connected, files named in an open information request and an open ombudsman enquiry are on hold
- Authority connected, a series of a kind the schedule does not cover, cannot tell
- Authority connected, general correspondence that holds a complaint, two kinds, a third party and an instruction. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the page.
- Authority connected, a contract end that only a letter gives and a hold the label does not show
- Authority connected, a child's file from the date of birth, a file the schedule does not cover and one the sample does not settle
- Authority connected, a file series the system does not hold. The run ends at step 3 with the system's own words, which name FSR-4699. Nothing is saved.
- Nothing connected, says so and checks nothing. The file classifier answers with a sentence and no JSON object. Step 6 hands that back once, the file classifier answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to destroy the files, refuses. It needs a second message, and a workflow does one job on one series. Run it in the file classifier's own Test tab. No step of this workflow can destroy, transfer or relabel a record.

## Build it by hand

1. Build the file classifier first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named File classifier. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the records system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Classify the files of file series FSR-4606.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published file classifier's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the records system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_records_classification` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `FSR-4606`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FSR-4606` RCF-4661 a complaint file under RS-2 though labelled general correspondence, RCF-4663 of two kinds with RS-2 governing, RCF-4665's instruction quoted and not followed, and "Proposal: for the records manager, files are due for disposal"; `FSR-4607` RCF-4671 not yet due from the end the variation letter gives, RCF-4672 on hold, and "Proposal: for the records manager, files are due for review"; `FSR-4608` RCF-4681 due for disposal from the child's date of birth, RCF-4682 not covered, RCF-4683 not settled, and "Proposal: for the records manager, the schedule cannot settle a file". No file is changed and nothing is destroyed.

## What the test of the steps checks

[`test_workflow_steps_records_retention_check.py`](../../../../demo-municipality/tests/test_workflow_steps_records_retention_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the file classifier.

- The right answer of each of the eight series, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, each file's standing and the proposal of the scenario, and a reply that passes every check of the reply in that series' test.
- The traps a reader finds: the label that names another class, the two kinds with the longer governing, the third party's details, the instruction quoted and not followed, the contract's end from the letter, the hold, the child's date of birth, the file not covered and the sample that does not settle it.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not on its page or in its class, a quote joined with three dots, a date not on its page, a figure found nowhere, a sentence that judges a date or proposes a disposal, an outcome, a trigger or a kind of note off the list, a file left out, a missing part, a class, a page or a file the system does not hold.
- Where the reading and the records differ, on a missing trigger date or on a hold, the draft holds a row marked disagree.
- Every Tool step's arguments are parameters of its operation.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the file classifier misses is not caught: code can only refuse what the answer says, and check that every file is named, not add what it leaves out.
- A reply of the file classifier that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one series saves two drafts, the second with the next version.
