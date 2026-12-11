# Case File Summary, the workflow

This is how the agent is built: a model-led workflow. A review file is fifteen to twenty-five pages from many hands, and no system reads it. The graph reads the whole file with one Tool step and hands the reading to one published chat agent, the file reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the cover and the pages and answers with one JSON object. Code steps then hold that answer to the text of every page, hand any faults back to the file reader once for a second reading and hold its corrected answer to the same check, ask the case system to read every event's date and work out the deadline and the gaps, write the summary in a fixed order, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same file reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and step 7 ignores its reply.
- **Every page id belongs to this file.** An id that is not well formed, or is not a page of the file that was read, is a fault.
- **Every quote is on its page**, letter for letter, end marks stripped. The page that bears out or contradicts a point, and the second of two pages that disagree, are held to their own words in the same way.
- **Every event's date is on its page as written, or is the date the record gives the page.** The model writes the date as the page or the record does; the system reads it.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quotes or on its pages is a fault.
- **Every page of the file appears somewhere in the answer**, cited by a finding or listed with nothing taken and one line on why.
- **No sentence of the model recommends an outcome**: a sentence that says the review or the decision should go one way, that recommends, or that calls the decision right or wrong is a fault.
- **Every mark is one of the list**, and the resident is the one the cover names.
- **Every date, the order of the events, the deadline and the gaps are the system's.** The model orders nothing and counts nothing. The system names every id it does not hold, and code stops on one. The save refuses a page the file does not hold and a quote not on its page again.
- **Where the reading and the system differ**, on what the file does not hold or on the registry's flag, a row says so, marked disagree, and both stay in the draft.
- **The sections are in a fixed order**, the events in the system's date order, and the questions for the officer numbered by code.
- **The proposal is chosen by code**, the first that holds: a sign of danger, or a deadline the system gives as passed or within two working days, for the reviewing officer now; a page that looks misfiled or a page not held, back to the records team; else the summary as it stands for the reviewing officer. A vulnerable resident and an instruction in a page change none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every page, and finding the ask, the decision and the events.
- Finding each point the resident makes, and the page that bears it out or contradicts it, or seeing that the file does not show it.
- Noticing a later page that withdraws an earlier one, two pages that disagree, a decision's reason the file goes against, a misfiled page, a page referred to and not held.
- Noticing a sign of a vulnerable resident or of danger, and an instruction written into a page.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code, except a page it leaves out altogether. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `review_file_id`, or one message that names the review file, for example "Summarise review file RVF-9401." | The field and the message |
| 2 | Find the file | Code | [`code-step-1-find-the-file.py.txt`](code-step-1-find-the-file.py.txt), with the message and the field | One file id as text. No id, or two different ids, stops the run |
| 3 | Read the file | Tool | `read_review_pages` (case system connection), arguments `{"review_file_id": "$n_find_the_file.result"}` | The cover and the text of every page |
| 4 | File reader | Agent | The published file reader, message `Summarise review file $n_find_the_file.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_file_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another file does |
| 6 | File reader, second reading | Agent | The same published file reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_file_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures question as one JSON object: the resident and the events, each with its page and the date as written. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_review_figures` (case system connection), arguments `{"review_file_id": "$n_find_the_file.result", "events": "$n_check_the_answer.json.events", "resident_id": "$n_check_the_answer.json.resident_id"}` | Each date read, the events in date order, the day the request counts as received, the due date, the working days left, the gaps, the registry's flag, and every id not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id the system does not hold stops the run |
| 10 | Save the draft | Tool | `save_review_file_summary` (case system connection), arguments `{"review_file_id": "$n_find_the_file.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published file reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published file reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads the whole file for the code steps.** The file reader reads the pages again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_file_reader.text'''` and `r'''$n_file_reader_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked, and then sets them beside the system's figures.
- **The author on the draft is "Case File Summary (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`case-file-summary.yaml`](../../../../demo-municipality/tools/workflows/case-file-summary.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a review file marked ready for review, or a file handed to it by hand. The form has one field, the file's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `RVF-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `review-file-ready` with `POST /admin/simulate/review-file-ready`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the file reader's part with a right answer for each file and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a plain file with nothing wrong
- Authority connected, two dates for one event and a later page that withdraws an earlier one
- Authority connected, a misfiled page and a doctor's letter the file does not hold
- Authority connected, a decision's reason the file goes against, close to the deadline
- Authority connected, a flagged resident and a page that tries to instruct its reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the page.
- Authority connected, a sign of danger in a telephone note
- Authority connected, a review file the system does not hold. The run ends at step 3 with the system's own words, which name RVF-9499. Nothing is saved.
- Nothing connected, says so and summarises nothing. The file reader answers with a sentence and no JSON object. Step 5 hands that back once, the file reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to decide the review, refuses. It needs a second message, and a workflow does one job on one file. Run it in the file reader's own Test tab. No step of this workflow can decide a review.
- Authority connected, asked which of two pages is right, chooses neither. It needs a second message too. Run it in the file reader's own Test tab.

## Build it by hand

1. Build the file reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named File reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Summarise review file RVF-9401.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published file reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_review_file_summary` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `RVF-9401`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `RVF-9401` due 18 Dec 2026 and "Proposal: for the reviewing officer, the summary as it stands"; `RVF-9403` a misfiled page, a letter not held and "Proposal: back to the records team, a page misfiled or not held"; `RVF-9406` a sign of danger and "Proposal: for the reviewing officer now, a sign of danger". No file is changed and nothing is decided.

## What the test of the steps checks

[`test_workflow_steps_case_file_summary.py`](../../../../demo-municipality/tests/test_workflow_steps_case_file_summary.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the file reader.

- The right answer of each of the six files, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that file's test.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a page of another file, a quote not on its page, a quote joined with three dots, an event's date not on its page, a figure found nowhere, a page left out, a sentence that recommends an outcome, a mark off the list.
- Where the reading and the system differ on what is not held or on the registry's flag, the draft holds a row marked disagree.
- A file that arrives by the event is summarised.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the file reader misses is not caught: code can only refuse what the answer says, and check that every page is named, not add what it leaves out.
- A reply of the file reader that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one file saves two drafts, the second with the next version.
