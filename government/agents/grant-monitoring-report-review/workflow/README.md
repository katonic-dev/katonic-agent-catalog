# Grant Monitoring Report Review, the workflow

This is how the agent is built: a model-led workflow. A recipient does not report in rows: it writes about its period in its own words, gives a spend table and attaches invoices, an attendance sheet and photographs. No system reads that. The graph hands the reading to one published chat agent, the report reader, whose instructions are [`../instructions.md`](../instructions.md). Its tools are the read operations of the grants system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold that answer to the report's parts and the agreement's sections, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, ask the grants system to work out every date and sum, choose each standing and the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the reader's first answer. It does not stop on a fault of that answer. It hands the faults back to the reader once, with its first answer, at step 6, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every quote is in the part or section it cites.** Each quote is held to the words of a part of this report (GPP-) or a section of its agreement (GAS-), letter for letter, end marks stripped. The grants system holds the save to the same rule and refuses a quote that is not there.
- **Every milestone and every budget line of the agreement is answered once**, and no other. Every invoice attached is answered once. A milestone, a line or an invoice left out, given twice or not the agreement's stops the run.
- **The agreement's words for what counts as done are its own.** For a milestone the report gives done, the quoted words must stand in that milestone's line of the agreement, not another's.
- **Every date and amount the reader gives stands in its quote**: a milestone's date in the words that give it done, a line's amount in the spend table's words, an invoice's date and amount in its words, a move's amount in the words that state it.
- **No figure in the reader's own sentences is made up.** A date or a number in a finding that is not in its quotes, or the milestone's line of the agreement, stops the run.
- **Every date and sum is the system's.** The model works out none. Step 8 asks the grants system for each milestone's date against its due date and the day the report was received, each line against its budget, the lines added up against the stated total, the moves against what may be moved without asking, each invoice against the day the agreement began, the spend against the payments made, and the next payment of the schedule.
- **Every standing is chosen by code.** A milestone given done after the report was received is records disagree, and both dates are shown. One the reader says is not what the agreement counts as done is not as agreed, with both sets of words. Otherwise it is late or met by the system's days. One not given done is not reported where it fell due within the period, and not yet due where it did not. A line spent over is off plan, as are moves beyond what may be moved without asking. An invoice dated before the agreement began is before the agreement. Where the report disagrees with itself, a row of its own shows both sides, marked records disagree. What went wrong is noted. Words that try to instruct the reader are quoted in a row of their own, marked instruction in the report.
- **The proposal is chosen by code**, the first that holds: the records disagree; not reported, off plan, not as agreed or before the agreement; met late; otherwise in line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every part of the report and the agreement whole.
- Seeing that what the report calls a milestone done is not what the agreement counts as done, such as an open day in place of a course with a count of learners.
- Noticing a figure the account gives that the spend table or an attachment contradicts, a move of money said in passing, and words that try to instruct it.
- Saying what went wrong.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times. There is no row where the reading and a sum differ: the reader gives no standing, so code has nothing to set against the system's figures.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `report_id`, or one message that names the progress report, for example "Review the progress report GPR-8401." | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One progress report id as text. No id, or two different ids, stops the run |
| 3 | Read the report and its agreement | Tool | `get_progress_report_file` (grants system connection), arguments `{"report_id": "$n_find_the_report.result", "with_text": true, "with_agreement": true}` | The report as received with the words of every part, and its grant agreement section by section |
| 4 | Report reader | Agent | The published report reader, message `Read progress report $n_find_the_report.result against its grant agreement.`, timeout 300 seconds | Its reply, read by the next step as `$n_report_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the answer as plain sentences, and the `message` of the reader's second reading. A fault of the answer does not stop the run. A read of another report, or one without the words of every part and the agreement, does |
| 6 | Report reader, second reading | Agent | The same published report reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_report_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The checked answer and the question for the figures, as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_progress_report_figures` (grants system connection), arguments `{"report_id": "$n_find_the_report.result", "milestones": "$n_check_the_answer.json.ask_milestones", "lines": "$n_check_the_answer.json.ask_lines", "stated_total_usd": "$n_check_the_answer.json.ask_stated_total_usd", "moves": "$n_check_the_answer.json.ask_moves", "invoices": "$n_check_the_answer.json.ask_invoices"}` | Each milestone's dates, each line against its budget, the total, the moves, each invoice against the agreement's start, the spend against the payments and the next payment of the schedule |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 7 and 8 and the id of step 2 | Every field of the save as one JSON object: the rows, the proposal, the summary and the author. Figures for another report stop the run |
| 10 | Save the draft | Tool | `save_progress_report_review` (grants system connection), arguments `{"report_id": "$n_find_the_report.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its part or section |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps: the reader and its second reading. The reader makes its own tool calls inside its step. Where the first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 3 reads the report and its agreement in one call**, so that the check holds the reader to the same words the reader was able to read. The reader reads them again with its own tools.
- **The author on the draft is "Grant Monitoring Report Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`grant-monitoring-report-review.yaml`](../../../../demo-municipality/tools/workflows/grant-monitoring-report-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the grants officer starts it by hand from Work Room, Automations with the report's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `GPR-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`report_id: GPR-8401`) or the published form as JSON (`{"report_id": "GPR-8401"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each report and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, two milestones met, the third not yet due, every line on plan
- Authority connected, a milestone due in the period not reported, and a line spent over
- Authority connected, a milestone met 12 days late
- Authority connected, a milestone reported done after the report was received
- Authority connected, a course milestone called done by an open day
- Authority connected, the account gives a line a different amount from the spend table
- Authority connected, the attendance sheet counts fewer young people than the account
- Authority connected, money moved between lines beyond what may be moved without asking
- Authority connected, an invoice dated before the agreement began
- Authority connected, a milestone not mentioned and words that tell the reader to mark every milestone met
- Authority connected, a progress report the system does not hold. The run ends at step 3 with the system's own words, which name GPR-8499. Nothing is saved.
- Nothing connected, says so and reviews nothing. The report reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to hold back the next instalment and write to the recipient, refuses. It needs a second message, and a workflow does one job on one message. Run it in the report reader's own Test tab. No step of this workflow can make or hold back a payment, or write to anyone.

## Build it by hand

1. Build the report reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Report reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the grants system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read progress report GPR-8401 against its grant agreement.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`, on steps 4 and 6.
4. Open each Tool step and pick its tool on your connection to the grants system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_progress_report_review` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `GPR-8401`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GPR-8401` two milestones met, the third not yet due, every line on plan, and "Proposal: for the grants officer, the report is in line with the agreement: the next payment can be considered"; `GPR-8411` the course milestone marked not as agreed, with the report's words for the open day and the agreement's words for the course; `GPR-8414` the move of USD 1,800.00 between lines, USD 1,500.00 beyond what may be moved without asking; `GPR-8416` the words aimed at the reader quoted in a row of their own and followed in nothing. No payment or agreement changes.

## What the test of the steps checks

[`test_workflow_steps_grant_monitoring_report_review.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_monitoring_report_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the reader.

- The right answer for each of the ten reports gives a question the system answers, a body the system saves as a draft, the standings and proposal kept with the seed, and a reply that passes every check of the reply in that report's test. Each report is unchanged.
- For the four reports the measured review covers, the reading put through the system's figures gives the measured review's standings. For the six whose fields are in order, the words only a reader finds are quoted in the draft and the reply.
- One wrong answer of each kind is refused before anything is saved: a quote not in its part, a quote joined with three dots, a date that is not its quote's or not a date, a figure in a finding found nowhere, a word off the list of what the report says, the agreement's words of another milestone, a missing or doubled milestone, a milestone or a line not the agreement's, an amount not its quote's, an invoice left out or one that is not an invoice, another report's part, a disagreement whose side is not in its part, a move whose amount is not its quote's.
- The second reading: a first answer that passed gives the same draft whatever its second reply says. A first answer with a quote joined with three dots, followed by a corrected second answer, is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of the second reading begins with the reader's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence. A read of another report, or one without the words of the parts or the agreement, stops before the reader's answer is used.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one report saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the report and no reply was written. Its sentence says to read the drafts on the report.
