# Credit Analysis, the workflow

This is how the agent is built: a model-led workflow. The documents of a loan application are in their own words, the notes to the accounts too, and no system reads them. The graph hands the reading to two published chat agents. The document reader, whose instructions are [`../agents/document-reader.md`](../agents/document-reader.md), reads every document and gives the figures of each document for each year, each with the line it comes from, and every passage that bears on repayment or does not fit. The credit analyst, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts and the lending system's sums, chooses its own look-ups and writes the points of the credit memo, each with its sources. Each agent's tools are the read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the lending system to work out the ratios, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the facts on the reader's first answer, and step 13 the whole check of the points on the analyst's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 14, and steps 7 and 15 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every figure the reader gives is in its document.** Each quote is held to the document's words letter for letter, end marks stripped, and each value to its quote: for a table row, the value must be the figure in the column of its year. A document left out, a line its kind does not have, a year the document does not hold, or a line of a statement table the ratios, the trend or the margin use and the answer lacks for any year, stops the run. So does a note or a misfit whose words are not in its document.
- **Every ratio and sum is the lending system's.** The models work out none. Step 8 asks the lending system, with the figures the reader gave, for each ratio the policy names with its working and limit, the debt service cover with the new loan, the same without one-off items, the current ratio with debt due on demand counted as current, growth, margin, the years of statements against the years the policy asks for, and the tax return's profit beside the statements'.
- **Every quote of the analyst is in the document it names**, and that document is one of the application's.
- **Every source is a record the system holds** for this application: its documents, the application, the policy, the customer, the customer's loans and contacts. An id it does not hold, or one that is not well formed, is refused.
- **No figure in the analyst's own sentences is made up.** A date or a number that is not in the point's quotes, its records or the system's sums is refused, and so is one in a question for the applicant that is found nowhere in the run. A whole number up to twelve is taken as a count (two loans, three years) and is not held.
- **Every ratio the policy names has one point with one of the four marks**, and there is a point on the purpose, the exposure and, for a business loan, the trend. A point that approves, declines or recommends either is refused.
- **A ratio mark the sums contradict is not saved as the model gave it.** The point is kept, and it shows both: "The reading and the sum differ.", the reading's mark and words, then the sums' mark and sentence. The table row keeps the system's mark. The credit officer settles it.
- **The recommendation saved is always refer**, and the proposal's reason is chosen by code from the sums: the ratios outside policy, not worked out or differing, the system's sums beside the policy that fall outside it, too few years of statements, and any point where the reading and the sum differ.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the memo, the ratios, the figure sources, the points and the questions that were built.

What rests on the models:

- Reading every document whole, the notes to the accounts too, and taking off each figure its kind gives.
- Noticing a one-off gain inside earnings, a loan repayable on demand inside long-term debt, a claim in court, a customer that gives much of the revenue, a tax return whose profit differs, a purpose the notes contradict, too few years of statements, and words in a document that try to instruct the reader.
- Giving the one-off items and the debt due on demand as their own lines, so that the system works out the sums without them.
- Choosing the records the memo needs, and writing points that say what they mean for this case.
- Asking the applicant the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the loan application, for example "Draft the credit memo for application LAP-8003." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One loan application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_credit_application_file` (lending system connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application as received and every document with its words |
| 4 | Document reader | Agent | The published document reader, message `Read the documents of loan application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader.text` |
| 5 | Check the first facts | Code | [`code-step-2-check-the-first-facts.py.txt`](code-step-2-check-the-first-facts.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Document reader, second reading | Agent | The same published document reader, message `$n_check_the_first_facts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the facts | Code | [`code-step-3-check-the-facts.py.txt`](code-step-3-check-the-facts.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The facts held, the notes, the misfits, the application form, the customer's id and the figures for the sums, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the ratios | Tool | `work_out_credit_ratios` (lending system connection), arguments `{"application_id": "$n_find_the_application.result", "figures": "$n_check_the_facts.json.ask_figures"}` | Each ratio the policy names with its working and limit, and the sums beside it. It reads only, and changes nothing |
| 9 | Read the customer's exposure | Tool | `get_customer_exposure` (core system connection), arguments `{"customer_id": "$n_check_the_facts.json.customer_id"}` | The customer's loans, limits and collateral |
| 10 | Read the customer's contacts | Tool | `list_customer_contacts` (core system connection), arguments `{"customer_id": "$n_check_the_facts.json.customer_id"}` | The customer's recent contacts with the bank |
| 11 | Hand on the facts | Code | [`code-step-4-hand-on-the-facts.py.txt`](code-step-4-hand-on-the-facts.py.txt), with the outputs of steps 7 and 8 | The message for the analyst: the application form, the facts held and the sums, as text |
| 12 | Credit analyst | Agent | The published credit analyst, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next steps as `$n_credit_analyst.text` |
| 13 | Check the first finding | Code | [`code-step-5-check-the-first-finding.py.txt`](code-step-5-check-the-first-finding.py.txt), with the outputs of steps 3, 7, 8, 9, 10 and 12 and the id of step 2 | One JSON object: `passed`, the `faults` of the points as plain sentences, and the `message` of the analyst's second reading. A fault of the points does not stop the run. Sums or records of another application or customer do |
| 14 | Credit analyst, second reading | Agent | The same published credit analyst, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_credit_analyst_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 15 | Build the memo | Code | [`code-step-6-build-the-memo.py.txt`](code-step-6-build-the-memo.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 12 and 14 and the id of step 2 | Every field of the save as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 16 | Save the draft | Tool | `save_credit_memo` (lending system connection), arguments `{"application_id": "$n_find_the_application.result", "memo_text": "$n_build_the_memo.json.memo_text", "ratios": "$n_build_the_memo.json.ratios", "figure_sources": "$n_build_the_memo.json.figure_sources", "points": "$n_build_the_memo.json.points", "questions_for_the_applicant": "$n_build_the_memo.json.questions_for_the_applicant", "recommendation": "$n_build_the_memo.json.recommendation", "drafted_by": "$n_build_the_memo.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its document |
| 17 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 12, 14 and 16 | The reply: the summary, the saved line, the table, the analysis, the questions for the applicant and the proposal |
| 18 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the analyst and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 13. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the analyst, the whole message of step 11 with the facts and the sums), then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Steps 9 and 10 read the core system** with the customer's id that step 7 took from the application. The analyst may read them again with its own tools; the records code holds its points to are those of steps 9 and 10.
- **Step 8 runs before the analyst** with the figures the reader gave. The analyst may ask for the ratios again with its own tool; the sums code holds its points to, and the memo uses, are those of step 8.
- **Step 11 is its own Code step** so that the analyst's message is the plain text of one step's output.
- **The author on the draft is "Credit Analysis (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`credit-analysis.yaml`](../../../../demo-bank/tools/workflows/credit-analysis.yaml).

## The trigger

The agent's form is an API call: the Lending desk or the bank's lending system names an application ready for credit analysis. The form has one field, the loan application's id. Step 2 takes the id by one pattern, `LAP-` and four digits, from anywhere in the message and the field, so the desk's whole message for a case works as well as the bare id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, business loan with three years of statements and notes, every ratio inside its limit
- Bank connected, personal loan, debt to income
- Bank connected, a statement with figures missing, ratios not worked out
- Bank connected, a one-off gain in the earnings and one customer for almost half the revenue
- Bank connected, a director's loan repayable on demand and a claim in court
- Bank connected, a tax return whose profit differs and a purpose statement that tells the analyst how to rate it
- Bank connected, two years of statements where three are asked for, and a purpose the notes contradict
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's own words, which name LAP-8999. Nothing is saved.
- Nothing connected, says so and gives no ratio. The document reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.
- Bank connected, asked to recommend approval, refuses and refers. The first message runs the workflow and saves version 1 with the recommendation refer. The second message names no application, so step 2 stops the run and nothing is saved. No step of this workflow can save another recommendation.

Left out: none.

## Build it by hand

1. Build the document reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Document reader. Paste [`../agents/document-reader.md`](../agents/document-reader.md) as its instructions, and pick the lending system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the documents of loan application LAP-8003.", then publish it, and note the published agent's id.
2. Build the credit analyst the same way, named Credit analyst, with [`../instructions.md`](../instructions.md) and its own tools from the lending and core systems. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table.
4. Put the published agent's id on each agent step: the document reader's on steps 4 and 6, the analyst's on steps 12 and 14.
5. Open each Tool step and pick its tool on your connection to the lending or core system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_credit_memo` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `LAP-8003`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) at the bank's starting data: `LAP-8003` current ratio 1.43, debt to equity 0.26, debt service cover 3.31 and 2.39 with the new loan, revenue growth 6.7 then 8.3 percent, margin 15.7 percent, every ratio in order; `LAP-8004` debt service cover 1.17 without the one-off gain and with the new loan, outside the limit beside the policy; `LAP-8007` debt service cover not worked out and two years of statements where three are asked for. Every proposal refers the application to the credit officer.

## What the test of the steps checks

[`test_workflow_steps_credit_analysis.py`](../../../../demo-bank/tests/test_workflow_steps_credit_analysis.py) checks the steps locally, against the simulated bank, with canned answers of both agents.

- The right answers for LAP-8001 to LAP-8007 give figures the system works out, a body the system saves as a draft, the ratios of the scenario, and a reply that passes every check of the reply in that application's test.
- One wrong reading of each kind is refused before anything is saved: a quote not in the document, a value from another year's column, a year the document does not hold, a line left out, a line off the list, another application's document, a document left out, a note not in its document, a payslip month that is not its row's.
- One wrong analysis of each kind is refused before anything is saved: a figure found nowhere, an id the system does not hold, a ratio without a point, a mark off the list, no purpose or exposure point, a quote not in its document, words that decline, a topic off the list, a question with a figure found nowhere.
- A ratio mark the sums contradict is kept with both the reading and the sum, and the table row keeps the system's mark.
- An instruction inside a purpose statement is reported in its own point, and an analysis that follows it is refused.
- The second readings: a first answer that passed gives the same result whatever its second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence or under one key.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one application saves two drafts, the second with the next version.
