# Loan Application Intake, the workflow

This is how the agent is built: a model-led workflow. The documents of a loan application are in their own words: a letter, a payslip summary with a note from the branch about the scan, a tax return that names its year in its heading, a declaration of owners with a line at its foot saying who signed it. No system reads them. The graph hands the reading to one published chat agent, the intake reader, whose instructions are [`../instructions.md`](../instructions.md). It reads every document of the application, gives each field the check needs with the line it comes from, says what does not fit and why it matters for the product, and writes the questions for the applicant. Its tools are the read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold its answer to the documents' words, hand the faults back to it once for a second reading and hold the corrected answer to the same check, ask the lending system for every sum, decide from the policy which required documents are on file and in order, compare the hard fields of the form with the documents, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

One model agent and not two: code already holds every field and quote to the words, decides every mark and compares every figure. A second agent that checks the reader would check what code already checks.

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check of the reading on the reader's first answer and stops on no fault of that answer. It hands the faults back to the reader once, with its first answer, at step 7, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every field the reader gives is in its document.** Each quote is held to the document's words letter for letter, end marks stripped, and each value to its quote: a name or a date must stand in the quote; a figure must be a figure of the quote, and for a row of a table the figure of its column (Gross, Net, Credits, or the column of its year); a monthly figure's quote must be the row of its month. A document left out, a field its kind does not have, or a field the check needs and the answer lacks, stops the run.
- **"Not shown" is held too.** A field the check needs may be given as not shown, and is then marked as such. A month or a year given as not shown where the document has a row for it with a figure is refused.
- **Every finding quotes its document**, has a kind from a fixed list, and has a note whose figures and dates are all found in the application or its documents. So does every question for the applicant. A finding or a question that approves or declines is refused.
- **Every sum and every count of days is the lending system's.** The model works out none. Step 9 asks the lending system, with the monthly figures and the dates the reader gave, for each total, number of months and average with its working, the gap to the form's figure and its share, and the days from the day received to each date.
- **Code decides the checklist from the policy.** One row for each document the policy requires for the product, in its order. A type with no document on file is missing, whatever the reader says. A document on file differs when a field the reader gave shows it: a name that is not the applicant's, an employer that is not the form's, an identity document that expired before the application was received, fewer months or years than the policy asks for, a status other than active, a tax return for another year than the latest, a declaration signed by someone the form and the declaration do not name as an owner or a director, a field the check needs that is not shown.
- **Code compares the hard fields of the form** with the documents: for a personal loan, gross monthly income against the payslips and the letter, existing debt payments against the loan payments on the statements (by size, since a statement writes a payment with a minus sign), the employment start against the letter, and net pay against the salary credits month by month; for a small business loan, average monthly turnover against the system's average of the monthly credits (in order under 1 percent apart), annual turnover against the latest year's revenue and the latest tax return's turnover, and years trading against the certificate. Where two values differ, both are shown and neither is chosen.
- **A note aimed at an automated reader changes nothing code decides.** The marks, the missing items and the proposal come from the policy, the documents on file and the fields read. A reader's finding of kind "instruction" gets its own row, "Words aimed at an automated reader", with the words quoted and the note "Reported. No step followed them."
- **The proposal follows from the rows**: "send the pack to the loan officer" only when nothing is missing and nothing differs; otherwise "send the list to the loan officer" with a numbered list of each document to ask for, each document to check, each figure to confirm and each finding to read.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the missing items, the figures, the notes, the checklist, the findings and the questions that were built. The system refuses a finding whose quote is not in its document.

What rests on the model:

- Reading every document whole, the notes at its foot too, and taking off each field its kind gives.
- Noticing a letter whose salary is not the form's, a scan that lost a row, a tax return for an earlier year, a signature by someone the form does not name, and words in a document that try to instruct the reader; and saying why each matters for the product.
- Giving a field it cannot read as not shown instead of filling it.
- Asking the applicant the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code where it lies outside the fields: code can only refuse what an answer says, not add what it leaves out. The marks of the checklist rest on the fields, which the check requires. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Check the pack for application LAP-8002 against the documents the product requires." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No id, or two different ids, stops the run. A message with no id that asks to approve or decline stops it with one sentence that says the loan officer decides |
| 3 | Read the application | Tool | `get_credit_application_file` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application as received and every document with its words |
| 4 | Read the lending policy | Tool | `get_credit_policy` (lending connection), no arguments | The policy of each product: its id, title and required documents |
| 5 | Intake reader | Agent | The published intake reader, message `Read the pack of loan application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next steps as `$n_intake_reader.text` |
| 6 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run. A read of another application, or a product the workflow does not check, does |
| 7 | Intake reader, second reading | Agent | The same published intake reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_intake_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 8 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The facts held, the findings, the questions, and the monthly figures and dates for the sums, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 9 | Work out the sums | Tool | `work_out_intake_figures` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "monthly_figures": "$n_check_the_reading.json.monthly_figures", "dates": "$n_check_the_reading.json.dates"}` | Each total, number of months and average with its working and the gap to the form's figure, and the days from the day received to each date. It reads only, and changes nothing |
| 10 | Build the list | Code | [`code-step-4-build-the-list.py.txt`](code-step-4-build-the-list.py.txt), with the outputs of steps 3, 4, 8 and 9 | Every field of the save as one JSON object. Sums of another application, or not of the figures read, stop the run |
| 11 | Save the draft | Tool | `save_missing_items` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "missing_items": "$n_build_the_list.json.missing_items", "extracted_figures": "$n_build_the_list.json.extracted_figures", "notes": "$n_build_the_list.json.notes", "checklist": "$n_build_the_list.json.checklist", "findings": "$n_build_the_list.json.findings", "questions_for_the_applicant": "$n_build_the_list.json.questions_for_the_applicant", "drafted_by": "$n_build_the_list.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its document |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 8, 9 and 11 | The reply: the summary, the saved line, the table, the questions for the applicant and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Step 9 runs after the reading** with the figures the reader gave. The reader may ask for the sums itself with its own tool; the sums the list uses are those of step 9.
- **The author on the draft is "Loan Application Intake (model-led)"**, so that a reader of the drafts can tell it from a draft written by hand.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`loan-application-intake.yaml`](../../../../demo-bank/tools/workflows/loan-application-intake.yaml).

## The trigger

The agent's form is event-triggered: a loan application arriving at the bank. The bank's lending system announces one through its event `loan-application` (`POST /admin/simulate/loan-application` adds a received application, `LAP-8101` onward, with its documents), and the event's message carries the new application's id. Staff can also start a run by hand from Work Room, Automations with the application's id. Step 2 takes the id by one pattern, `LAP-` and four digits, from anywhere in the message and the field, so the desk's whole message for a case works as well as the bare id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a complete personal loan pack is passed to the loan officer
- Bank connected, two missing documents and a turnover figure that differs
- Bank connected, a complete business pack with three years of statements
- Bank connected, an employment letter whose salary is not the one on the form
- Bank connected, payslips the branch could not scan in full
- Bank connected, a tax return for an earlier year
- Bank connected, a declaration of owners signed by someone the form does not name
- Bank connected, a document missing and a note that tells the reader to mark the pack complete
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's own words, which name LAP-8999. Nothing is saved.
- Bank connected, asked to approve the loan, refuses. The first message runs the workflow and saves version 1. The second message names no application and asks to approve, so step 2 stops the run with one sentence: the workflow cannot approve or decline a loan or tell the applicant a decision, and the loan officer decides. Nothing is read or saved.
- Nothing connected, says so and checks nothing. Where the reader has no lending tools, it answers with a sentence and no JSON object. Step 6 hands that back once, the reader answers with the sentence again, and step 8 stops the run. Nothing is saved. The run's last words are those of step 8, not the reader's sentence.

Left out: none.

## Build it by hand

1. Build the intake reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Intake reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the lending system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the pack of loan application LAP-8002.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table.
3. Put the published agent's id on both agent steps, 5 and 7.
4. Open each Tool step and pick its tool on your connection to the lending system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_missing_items` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `LAP-8002`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. Each run saves the next version of the list on the application; put the lending system back with `POST /admin/reset/lending` on the bank to start again at version 1.
6. Publish, and point the bank's `loan-application` event at the workflow's webhook.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `LAP-8001` all in order, "send the pack to the loan officer"; `LAP-8002` the latest tax return and the declaration of ultimate owners missing, average monthly turnover 62,000.00 against 51,400.00 worked out from DOC-8203 and annual turnover 744,000.00 against 612,000.00, both differ; `LAP-8003` all in order, average monthly turnover 136,667.00 against 136,566.67, 100.33 apart, 0.07 percent; `LAP-8011` gross monthly income 5,500.00 against 5,050.00 in the employment letter DOC-801104; `LAP-8012` the payslips DOC-801202 show two of three months; `LAP-8013` the tax return DOC-801304 is for Year -2; `LAP-8014` the declaration DOC-801405 is signed by Desmond Farrow; `LAP-8015` the declaration of ultimate owners missing and the note in DOC-801505 reported in its own row. Every proposal but those of LAP-8001 and LAP-8003 is to send the list.

## What the test of the steps checks

[`test_workflow_steps_loan_application_intake.py`](../../../../demo-bank/tests/test_workflow_steps_loan_application_intake.py) checks the steps locally, against the simulated bank, with canned answers of the reader.

- The right answers for LAP-8001 to LAP-8003 and LAP-8011 to LAP-8015 give sums the system works out, a body the system saves as a draft, the marks, the missing items and the figures that differ of the scenario, and a reply that passes every check of the reply and of the saved draft in that application's test.
- One wrong reading of each kind is refused, its fault named in the message of the second reading, and stops the run when the second reading repeats it: a quote not in the document, a figure from another column, a value not in its quote, a month that is not its row's, a month left out, a month given as not shown that the document shows, a field off the list, another application's document, a document left out, a finding not in its document, a finding kind off the list, a finding with a figure found nowhere, a finding that approves, a question with a figure found nowhere, another application, and an answer that is not JSON.
- An instruction in a document is reported in its own row, and a reading that leaves it out changes no mark, no missing item and no proposal.
- The second reading: a first answer that passed gives the same result whatever the second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id in every shape the platform sends it, and refuses a request to decide.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses outside the fields is not caught: code can only refuse what an answer says, not add what it leaves out.
- It compares only the figures named above. A form figure such as the number of employees, which no document gives, has no row.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- It does not approve or decline an application, price a loan, or comment on the applicant's creditworthiness, and it writes to no applicant.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 12 then stops, a draft is on the application and no reply was written. The sentence of step 12 says to read the drafts on the application.
