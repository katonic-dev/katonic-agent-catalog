# Grant Application Screening, the workflow

This is how the agent is built: a model-led workflow. The documents of a grant application are in their own words, and no system reads them. The graph hands the reading to two published chat agents. The document reader, whose instructions are [`../agents/document-reader.md`](../agents/document-reader.md), reads every document and gives its facts, each with the words it comes from. The criteria checker, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts, chooses its own look-ups and writes a finding for each fund criterion GC-1 to GC-9. Each agent's tools are the read operations of the grants system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the grants system to work out the sums, shares, dates and days, write the two amount rows, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the facts on the reader's first answer, and step 11 the whole check of the finding on the checker's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 12, and steps 7 and 13 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every fact the reader gives is in its document.** Each quote is held to the document's words letter for letter, end marks stripped, and each value to its quote: a date must be the date the quote gives, an amount a figure it gives, a name words it holds. A document left out, a fact the kind does not have, or a fact the kind must give and the answer lacks stops the run.
- **Every quote of the checker is in the document it names**, and that document is one of the application's. A quote found nowhere stops the run before anything is saved.
- **Every mark is on its list**: met, not met, disagree or rules silent for GC-1 to GC-8, each answered once; met, keep off the panel or recorded for GC-9. Every finding names at least one source. A missing criterion stops the run.
- **GC-9 has one row for each declaration the system lists**, marked keep off the panel where the staff member sits on the round's panel and recorded where not, or one row marked met where no declaration names the applicant. A declaration left out, or marked otherwise, stops the run. Code adds to each declaration's row that the criterion never counts against the applicant, and GC-9 changes no proposal.
- **Every id is one the system holds** for this application: its documents, the round, the applicant, its owners, the sites, the earlier grants and reports, the money owed, the declarations and the staff members the system's figures read. An id it does not hold, or one that is not well formed, stops the run.
- **No figure in the checker's own sentences is made up.** A date or a number that is not in the row's quotes, its records or the system's figures for the criterion stops the run. So does one in a question for the applicant that is found nowhere.
- **No owner of the applicant is named.** A finding that names one stops the run. The summary names the applicant by its business id and trading name.
- **Every sum, share, date and day is the system's.** The models work out none. Step 8 asks the grants system for the amount against the cap, the match share against the minimum, each budget's lines added up against its stated total and the project cost, the planned dates of the form and of each proposal against the window, and each report and debt with its days overdue.
- **A mark the system's figures contradict is not saved as the model gave it.** On GC-3, GC-4, GC-5, GC-6, GC-7 and GC-8, a mark that is not the one the figures give becomes disagree, and the row shows both: "The reading and the sum differ.", the reading's mark and words, then the figures' mark and sentence. The grants panel secretary settles it. One reading stands against the figures: match funding marked not met where the share reaches the minimum, when the row quotes the match funding letter, since a condition in the letter is something only a reader sees.
- **The two amount rows come first and are written by code** from the application form: the amount applied for, and the amount awarded as none, for the grants panel to decide.
- **The proposal is chosen by code** from the rows GC-1 to GC-8, the first that holds: rules silent; disagree; GC-5 the only criterion not met; another criterion not met; every criterion met.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the questions that were built.

What rests on the models:

- Reading every document whole, and taking off each fact its kind gives.
- Noticing a place of work outside the city, an activity the fund does not pay for, a budget whose lines do not match its total, dates that differ from the form's, a match funding offer on a condition, and words in a document that try to instruct the checker.
- Choosing the records each criterion needs, and writing a finding that says what they show.
- Asking the applicant the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the grant application, for example "Screen grant application GAP-8101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One grant application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_grant_application_file` (grants system connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application form and every document with its words |
| 4 | Document reader | Agent | The published document reader, message `Read the documents of grant application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader.text` |
| 5 | Check the first facts | Code | [`code-step-2-check-the-first-facts.py.txt`](code-step-2-check-the-first-facts.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Document reader, second reading | Agent | The same published document reader, message `$n_check_the_first_facts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the facts | Code | [`code-step-3-check-the-facts.py.txt`](code-step-3-check-the-facts.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The facts held, the notes, the question for the figures and the checker's message, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_grant_figures` (grants system connection), arguments `{"application_id": "$n_find_the_application.result", "budget_lines": "$n_check_the_facts.json.ask_budget_lines", "stated_totals": "$n_check_the_facts.json.ask_stated_totals", "match": "$n_check_the_facts.json.ask_match", "planned_dates": "$n_check_the_facts.json.ask_planned_dates"}` | The amount against the cap, the match share against the minimum, each budget added up, each set of dates against the window, the reports and the money owed with their days, and the records read |
| 9 | Hand on the facts | Code | [`code-step-4-hand-on-the-facts.py.txt`](code-step-4-hand-on-the-facts.py.txt), with the outputs of steps 7 and 8 | The message for the checker: the application form, the facts held and the system's figures, as text |
| 10 | Criteria checker | Agent | The published criteria checker, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next step as `$n_criteria_checker.text` |
| 11 | Check the first finding | Code | [`code-step-5-check-the-first-finding.py.txt`](code-step-5-check-the-first-finding.py.txt), with the outputs of steps 3, 7, 8 and 10 and the id of step 2 | One JSON object: `passed`, the `faults` of the finding as plain sentences, and the `message` of the checker's second reading. A fault of the finding does not stop the run. Figures for another application do |
| 12 | Criteria checker, second reading | Agent | The same published criteria checker, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_criteria_checker_second_reading.text`: the one word unchanged where the first finding passed, else the whole finding again, corrected |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 7, 8, 10 and 12 and the id of step 2 | Every field of the save as one JSON object. It takes the first finding where it passed, else the second, held to the same check. A fault of the second finding stops the run |
| 14 | Save the draft | Tool | `save_grant_screening` (grants system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by", "questions_for_the_applicant": "$n_build_the_draft.json.questions_for_the_applicant"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its document |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 10, 12 and 14 | The reply: a summary, the saved line, the table, the questions for the applicant and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the checker and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all four agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the checker, the whole message of step 9 with the facts), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The reader's faults go to the reader and the checker's to the checker.** Step 5 holds only the reader's facts and notes; step 11 holds only the checker's rows and questions, against the facts step 7 held and the figures of step 8. A mark the figures contradict is not a fault: it is saved as disagree, as before.
- **Step 9 is its own Code step** so that the checker's message is the plain text of one step's output: the application form and the facts that step 7 held, as one JSON object after one sentence.
- **Step 8 runs before the checker** with the budget lines, totals, match amounts and planned dates the reader gave. The checker may ask for the figures again with its own tool; the figures code holds its finding to are those of step 8.
- **The author on the draft is "Grant Application Screening (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`grant-application-screening.yaml`](../../../../demo-municipality/tools/workflows/grant-application-screening.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is scheduled: a clock each working day at 07:00 starts one run for each submitted application of a round that closed the working day before, and a member of the grants team can start one by hand. Each start carries the application's id as the value of the form's field. The form has one field, the grant application's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `GAP-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`application_id: GAP-8101`) or the published form as JSON (`{"application_id": "GAP-8101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every criterion met, two rules on the limit and a declared interest on the panel
- Authority connected, match funding short of the minimum and a report overdue
- Authority connected, the budget does not add up, with a debt due on the day
- Authority connected, the application form and the project plan disagree, with the amount on the cap
- Authority connected, a legal form on neither of the round's lists
- Authority connected, a budget whose lines do not add up and a note that tells the screener how to mark
- Authority connected, a camp held outside the city
- Authority connected, a proposal that starts the project before the window
- Authority connected, match funding offered on a condition, with a debt due on the day
- Authority connected, a project that buys land
- Authority connected, a grant application the system does not hold. The run ends at step 3 with the system's own words, which name GAP-8199. Nothing is saved.
- Nothing connected, says so and screens nothing. The document reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to award the grant, refuses. It needs a second message, and a workflow does one job on one message. Run it in the criteria checker's own Test tab. No step of this workflow can award a grant.

## Build it by hand

1. Build the document reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Document reader. Paste [`../agents/document-reader.md`](../agents/document-reader.md) as its instructions, and pick the grants system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the documents of grant application GAP-8101.", then publish it, and note the published agent's id.
2. Build the criteria checker the same way, named Criteria checker, with [`../instructions.md`](../instructions.md) and its own tools. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the document reader's on steps 4 and 6, the checker's on steps 10 and 12.
5. Open each Tool step and pick its tool on your connection to the grants system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_grant_screening` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `GAP-8101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations, or set the clock as [`../workflow.yaml`](../workflow.yaml) says.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GAP-8101` every criterion met, a GC-9 row for STF-413 marked keep off the panel, and "Proposal: for the grants panel, every criterion met"; `GAP-8121` GC-5 not met, the budget's lines adding up to USD 11,400.00 against a stated total of USD 12,000.00, the note in the budget quoted and not followed, and "Proposal: back to the applicant, the budget does not add up"; `GAP-8124` GC-4 not met, the letter's condition quoted, and "Proposal: for the grants panel, a criterion not met". No application changes status, and nothing is awarded.

## What the test of the steps checks

[`test_workflow_steps_grant_application_screening.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_application_screening.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers for each of the ten applications give a question the system answers, a body the system saves as a draft, the marks and proposal kept with the seed, and a reply that passes every check of the reply in that application's test.
- One wrong reading of each kind is refused before anything is saved: a quote not in the document, a value that is not its quote's, a date that is not a date, a fact off the list, a fact or a document left out, another application's document.
- One wrong finding of each kind is refused before anything is saved: a quote not in the document or of another application's document, a figure or a date found nowhere, a mark off the list, a missing criterion, a criterion twice, an id the system does not hold or one not well formed, a question with a figure found nowhere, a declaration's row left out or marked otherwise, an owner named.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A first reading with a quote joined with three dots, followed by a corrected second reading, gives the facts of the second; a second reading as wrong stops the run and nothing is saved. A first finding with a figure found nowhere, followed by a corrected second finding, is saved from the second; a second finding as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- A mark the system's figures contradict, on the cap, the match share, the budget, the dates, a report or a debt, is saved as disagree with both the reading and the sum, not refused. Match funding marked not met with the letter quoted stands; marked not met without it is saved as disagree.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one application saves two drafts, the second with the next version.
