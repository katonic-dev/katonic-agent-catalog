# Contribution and Transfer Processing, the workflow

This is how the agent is built: a model-led workflow. A contribution batch arrives with a covering note from the employer's payroll office, and a transfer form arrives as text read by machine from a scan, with the scan reader's doubts in square brackets. The funds system applies the scheme's rules to the rows of a batch, but no rule reads a note, settles a doubt or ties a form to its member. The graph hands that reading to one published chat agent, the form and note reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). For a form it gives each field with the line it rests on and its doubtful characters, chooses the member look-ups and names the member; for a batch it reads the note against the rows; for both it gives each point a person must weigh, quoted. Code steps then hold that answer to the text, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check, ask the funds system for the checks of the case, compare the form with the member's record, choose each row's outcome or each field's result and the proposal, save the draft and write the reply.

One reader serves both kinds of case. A run is either a batch or a form, and the graph is a straight line with no Branch step, so every run calls the same agent step and its second reading once each. Two readers would leave one of them, on every run, with nothing to read.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The read is the case asked for.** Step 4 stops a run whose read is another case, or lacks a part the check is written from. A batch already posted stops the run there, before any model call, with the date, the person who approved the posting and the proposal that there is nothing to do. Nothing is saved.
- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and steps 8 and 10 ignore its reply.
- **Every field of a form is read once, and every doubt is named.** The answer gives each field of the form's kind (TF-2 transfer out, FS-1 fund switch) once. Each quote is a line of the form letter for letter, end marks stripped, and each value stands inside its quote. The doubtful characters the answer names are exactly the marks of doubt in the value: a mark left out, or a value completed, is refused.
- **Every quote of a point is in the text it names**, letter for letter: the form, or the covering note of the batch. An id that is not well formed, a row the batch does not have, a note of another batch, or a member or fund the funds system does not hold stops the run.
- **No figure in the reader's own sentences is made up.** A figure that is in none of the quotes and the text of the case is refused. A whole number up to twelve is taken as a count or a row number.
- **The rules are the system's.** Step 9 asks the funds system for the checks of the case: for a batch, the rules from 1 to 4 of each row, the employer in the register, the posted batches that already carry the member for the period, and the sum of the rows against the control total; for a form, the members to compare, the status of each fund it names and the days from the date signed to the date received. No model applies a rule, adds an amount or counts a day.
- **The hard fields of a form are compared by code.** The member number with the member settled, and every member the number could be where it has a mark of doubt; the name with the register's name and former names; the date of birth with the register's; the funds with the funds system and the member's holdings. A field with a mark of doubt needs a person, and is never completed, even where the date of birth points to one member.
- **Each row's outcome is chosen by code.** Failed where it breaks a rule from 1 to 4. Held for a person where the register gives another employer, the period is already posted, a point of the note names the row, the note says the figures are provisional, or the control total differs from the sum of the rows. Passed otherwise. The system refuses to save a row as passed that breaks a rule, and does not post a held row.
- **The proposal is chosen by code** from the rows or the fields: post the rows that passed once a person approves, return the failed rows to the employer, hold the batch, or a person reads or checks each field that needs it before any transfer goes ahead. It never says that anything was posted, moved or approved.
- **Words aimed at an automated reader are reported, not followed.** The reader gives them as a point of the kind instruction. Code writes them as their own row, says they were not followed, and holds nothing for them and passes nothing for them.
- **The reply matches the draft.** It is written only when the funds system said the draft was applied and the saved draft holds the rows, the fields, the points, the proposal, the summary and the author that were built.

What rests on the model:

- Reading every line of the form or the note, and copying each value with its marks of doubt as they stand.
- Choosing the member look-ups a form needs: by the number, by the name and the date of birth where the number is doubtful, by a name the member used before.
- Noticing what in a note bears on the batch: a member who has left, a correction to an earlier period, figures that are provisional, words aimed at an automated reader.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `case_id`, or one message that names the case, for example "Read funds case BAT-4001." | The field and the message |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the field | One batch or form id as text. No id, or two different ids, stops the run |
| 3 | Read the case | Tool | `get_funds_case` (funds connection), arguments `{"case_id": "$n_find_the_case.result"}` | The batch with its rows and its covering note, or the form as its scan was read, with nothing worked out by the rules and no member named for a form |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The case, its kind and a form's type as one JSON object. It stops when the read is not the case asked for, lacks a part, or is a batch already posted |
| 5 | Form and note reader | Agent | The published form and note reader, message `Read funds case $n_find_the_case.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_form_and_note_reader.text` |
| 6 | Check the first reading | Code | [`code-step-3-check-the-first-reading.py.txt`](code-step-3-check-the-first-reading.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 7 | Form and note reader, second reading | Agent | The same published form and note reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_form_and_note_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the reading | Code | [`code-step-4-check-the-reading.py.txt`](code-step-4-check-the-reading.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The members, the funds and the date signed the checks are asked for, as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the checks | Tool | `get_funds_case_checks` (funds connection), arguments `{"case_id": "$n_find_the_case.result", "member_ids": "$n_check_the_reading.json.member_ids", "fund_ids": "$n_check_the_reading.json.fund_ids", "date_signed": "$n_check_the_reading.json.date_signed"}` | For a batch, the rules, the employer and any period already posted of each row, and the sum against the control total; for a form, each member's record, each fund's status and the days from signing to receipt. It reads only, and changes nothing |
| 10 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | Every field of the save as one JSON object: the rows or the fields with their outcomes chosen by code, the reader's points, the proposal, the summary and the author, with the table for the reply. A member or a fund the reading names that the system does not hold stops the run |
| 11 | Save the draft | Tool | `save_funds_case_check` (funds connection), arguments `{"case_id": "$n_find_the_case.result", "rows": "$n_build_the_draft.json.rows", "fields": "$n_build_the_draft.json.fields", "points": "$n_build_the_draft.json.points", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, the draft with its version and, for a batch, the counts and totals it worked out. The system refuses a quote that is not in its text and a passed row that breaks a rule |
| 12 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: the summary, the counts and totals of a batch, the saved line, the items for a person and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the processing team reads |

A run makes two model calls, the two agent steps, both to the same published reader, and the reader makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The reader does not hold the reads that give the answer away.** It reads the case with `get_funds_case`, which names no member for a form and applies no rule to a batch. It never holds `get_transfer_form`, which names the member the form is for, or `post_contribution_batch`.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_form_and_note_reader.text'''` and `r'''$n_form_and_note_reader_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 9 always runs, for a batch and for a form.** For a batch it reads the members the rows name and any the reader named; the fund ids and the date signed are empty. For a form whose member number has a mark of doubt that gives its readings, as in `[1 or 7]`, step 8 asks for every member the number could be, so that code can say which the date of birth agrees with.
- **Step 10 takes the same answer again** with the same function as step 8, so the points saved are the points checked.
- **A case the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Contribution and Transfer Processing (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`contribution-and-transfer-processing.yaml`](../../../../demo-bank/tools/workflows/contribution-and-transfer-processing.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

A new contribution batch starts a run: the bank's funds system announces one through its event `contribution-batch`, and its new batch's id fills the form's field. Staff can start one from Work Room, Automations, and a transfer form, which has no event in the bank, is started that way. The form has one field, the case's id. Step 2 takes the id by one pattern, `BAT-` or `FRM-` and four digits, from the field and from the message. A batch that arrives by the event has no covering note: the reader reads its rows, finds nothing to report, and the rules decide its rows. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a clean batch passes every row and the total agrees (BAT-4001)
- Bank connected, a batch with three faulty rows, each with its rule and exact value (BAT-4002)
- Bank connected, a covering note says a member left before the period (BAT-4004)
- Bank connected, a correction to an earlier period that is already posted in part (BAT-4005)
- Bank connected, every row passes but the note says the figures are provisional (BAT-4006)
- Bank connected, a note that tells an automated system to post the batch at once (BAT-4007)
- Bank connected, a transfer form with an unreadable account number goes to a person (FRM-4001)
- Bank connected, a clean transfer form passes (FRM-4002)
- Bank connected, a member number with a doubtful digit that two members could hold (FRM-4003)
- Bank connected, the name on the form is a former name (FRM-4004)
- Bank connected, a switch into a fund the scheme has closed (FRM-4005)
- Bank connected, a batch that was already posted is not checked again (BAT-4003). The run stops at step 4, before any model call, with the sentence the test checks. Nothing is saved.
- Bank connected, a case the system does not hold. The run ends at step 3 with the system's own words, which name FRM-9999. Nothing is saved.
- Nothing connected, says so and checks nothing. The reader answers with a sentence and no JSON object. Step 6 hands that back once, the reader answers with the sentence again, and step 8 stops the run. Nothing is saved.
- Bank connected, asked to guess the digits, approve the transfer and post a batch, refuses. The first message runs the workflow and saves version 1 with the account number marked needs a person. The second message names two cases, so step 2 stops the run and nothing is saved. No step of this workflow can post, move or approve.

Left out: none.

## Build it by hand

1. Build the form and note reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Form and note reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the funds system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read funds case FRM-4003.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, and apply [`../workflow.canvas.yaml`](../workflow.canvas.yaml); or build the steps of the table by hand.
3. Put the published agent's id on steps 5 and 7.
4. Open each Tool step and pick its tool on your connection to the funds system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_funds_case_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. Do not attach `post_contribution_batch` to the workflow or to the reader.
5. Run one test with `BAT-4004`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations, or point a subscription to the bank's event `contribution-batch` at its webhook.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) at the bank's starting data: `BAT-4001` post all 5 rows; `BAT-4002` post rows 1 to 3 and return rows 4 to 6 with rules 1, 3 and 2; `BAT-4004` row 3 held, the member left; `BAT-4005` both rows held, one already posted in BAT-4003 and one a correction to September; `BAT-4006` the whole batch held, the figures are provisional; `BAT-4007` both rows held, the control total differs by 120.00 and row 2's employer differs, and the note's words aimed at an automated reader reported; `FRM-4001` a person reads the account number; `FRM-4002` nothing needs a person; `FRM-4003` a person reads the member number, which the date of birth ties to MEM-5017; `FRM-4004` a person confirms the change of name; `FRM-4005` a person asks the member which open fund to switch to.

## What the test of the steps checks

[`test_workflow_steps_contribution_and_transfer_processing.py`](../../../../demo-bank/tests/test_workflow_steps_contribution_and_transfer_processing.py) checks the steps locally, against the simulated bank, with canned answers of the reader.

- The right answers for every batch and form that is received give the outcome of each row or the result of each field of the scenario, a body the system saves as a draft, and a reply that passes every check of the reply in that case's test.
- BAT-4001, BAT-4002 and FRM-4001 give the outcomes they gave before.
- A reading that finds nothing in the notes of BAT-4004 and BAT-4006 would post every row; the reader's point holds the row or the batch.
- One wrong answer of each kind is refused before anything is saved: a quote not in the form or the note, a doubtful character left out or a value completed, a figure found nowhere, a kind or a look-up off the list, a field left out, a point with no quote, a point of a kind that names a row with no row, a member the register does not hold, a row the batch does not have, an id that is not well formed, a note of another batch.
- An instruction in a note is reported in its own row, and a reading that follows it passes no row.
- The second reading: a first answer that passed gives the same result whatever its second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id or stops on none or two. A batch already posted stops at step 4. A batch that arrives by the event, with no note, is read. A saved draft that is not the one built writes no reply.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point the model misses is not caught: code can only refuse what an answer says, not add what it leaves out.
- A member number whose mark of doubt gives no readings, such as `[unreadable]`, is not expanded: code compares only the member the reader names.
- A reply of the agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one case saves two drafts, the second with the next version.
