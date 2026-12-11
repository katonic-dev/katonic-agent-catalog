# Social Housing Application Check, the workflow

This is how the agent is built: a model-led workflow. The form's own answers and the documents of a housing application are in their own words, and no system reads them. The graph hands the reading to two published chat agents. The evidence reader, whose instructions are [`../agents/evidence-reader.md`](../agents/evidence-reader.md), reads the form and every document and gives its facts, each with the words it comes from, with the household and the needs for priority the documents show. The records and rules checker, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts, chooses its own look-ups and writes a finding for each rule HR-1 to HR-6. Each agent's tools are the read operations of the housing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the housing system to work out the ages, bedrooms, sums, months, days and band, write the band row and the row of a vulnerable applicant, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the facts on the reader's first answer, and step 11 the whole check of the finding on the checker's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 12, and steps 7 and 13 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every fact the reader gives is in its document.** Each quote is held to the document's words letter for letter, end marks stripped, and each value to its quote: a date must be the date the quote gives, an amount a figure it gives, a name words it holds, and a pay frequency one the figures know. A quote joined with dots is not in the document. A document left out, a fact the form does not have, or a fact the form must give and the answer lacks stops the run.
- **Every person of the household and every need is quoted from a document of the application.** The quote of a person holds the name, and a date of birth must be the date its quote gives. The household begins with the applicant. A need is one of the band table's three.
- **Every quote of the checker is in the document it names**, and that document is one of the application's. A quote found nowhere stops the run before anything is saved. The housing system refuses such a quote too.
- **Every mark is one of the six**, every rule HR-1 to HR-6 is answered once, and every finding names at least one source. A missing rule stops the run.
- **Every id is one the system holds** for this application: its documents, the applicant, the applicant's premises and earlier applications. An id it does not hold, or one that is not well formed, stops the run.
- **No figure in the checker's own sentences is made up.** A date or a number that is not in the row's quotes, its records or the system's figures for the rule stops the run. So does one in a question for the applicant that is found nowhere.
- **The applicant is named by the resident's id only.** A finding, a quote or a question that holds the applicant's name as the registry records it stops the run, and so does a question that names a premises by its id.
- **Every age, bedroom count, sum, month, day and band is the system's.** The models work out none. Step 8 asks the housing system for each member's age and the bedrooms needed and short, for the household the form lists and for the household as read; the form's income against the limit for each household size; each income line counted as a month against the limit; the savings against the cap; the whole months for the registry's date and each date of living or working in the city; the days to each date for leaving the home; and the band the rules' table gives for each need found.
- **A mark the system's figures contradict is not saved as the model gave it.** Each rule has the marks the figures leave open: HR-1 by the registry's months and any other reading of 24 months or more, HR-2 by the form's income for the listed household, HR-3 by the savings, HR-4 and HR-5 where no proof of that kind is held, HR-6 by the bedrooms short, the days to the notice or where no notice or medical evidence is held. A mark outside them becomes disagree, and the row shows both: "The reading and the sum differ.", the reading's mark and words, then the figures' marks and sentence. The housing officer settles it.
- **The band row and the row of a vulnerable applicant are code's.** The first row gives the priority claimed, the bedrooms where overcrowding is in question, the band sentence of the system and "The housing officer decides the band.", marked recorded. An applicant the registry flags as vulnerable has a row of its own right after it, with the registry's sentence, marked recorded. Neither changes a mark or the proposal.
- **The questions are numbered by code**, in the order the checker gives them.
- **The proposal is chosen by code** from the rule rows, the first that holds: cannot tell or disagree; not met; missing; every rule met or does not apply.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the questions that were built.

What rests on the models:

- Reading every document whole, and the form's own answers to the end, and taking off each fact its form gives.
- Noticing a household member named only in the form's own words, a doctor's letter that describes a medical need without the rules' words, a date for leaving the home that differs from the notice, pay whose frequency changes the income, a place of work outside the city, and words in a document that try to instruct the checker.
- Leaving a landlord's remarks about a person out of every fact, note, finding and question.
- Choosing the records each rule needs, and writing a finding that says what they show.
- Asking the applicant the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. A work connection read as met, where the letter puts the place of work outside the city, is a reading the figures leave open, so only the checker can catch it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the housing application, for example "Check housing application HRA-4301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One housing application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_housing_application_file` (housing system connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application form and every document with its words |
| 4 | Evidence reader | Agent | The published evidence reader, message `Read the documents of housing application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_evidence_reader.text` |
| 5 | Check the first facts | Code | [`code-step-2-check-the-first-facts.py.txt`](code-step-2-check-the-first-facts.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Evidence reader, second reading | Agent | The same published evidence reader, message `$n_check_the_first_facts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_evidence_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the facts | Code | [`code-step-3-check-the-facts.py.txt`](code-step-3-check-the-facts.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The facts held, the household, the needs, the notes, the question for the figures and the checker's message, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_housing_figures` (housing system connection), arguments `{"application_id": "$n_find_the_application.result", "members": "$n_check_the_facts.json.ask_members", "incomes": "$n_check_the_facts.json.ask_incomes", "residence": "$n_check_the_facts.json.ask_residence", "notices": "$n_check_the_facts.json.ask_notices", "needs": "$n_check_the_facts.json.ask_needs"}` | The household as listed and as read with ages and bedrooms, the incomes and savings against their limits, the months of local connection, the days to each notice, the band, and the records read |
| 9 | Hand on the facts | Code | [`code-step-4-hand-on-the-facts.py.txt`](code-step-4-hand-on-the-facts.py.txt), with the output of step 7 | The message for the checker: the application form and the facts held, as text |
| 10 | Records and rules checker | Agent | The published records and rules checker, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next step as `$n_records_and_rules_checker.text` |
| 11 | Check the first finding | Code | [`code-step-5-check-the-first-finding.py.txt`](code-step-5-check-the-first-finding.py.txt), with the outputs of steps 3, 7, 8 and 10 and the id of step 2 | One JSON object: `passed`, the `faults` of the finding as plain sentences, and the `message` of the checker's second reading. A fault of the finding does not stop the run. Figures for another application do |
| 12 | Records and rules checker, second reading | Agent | The same published records and rules checker, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_records_and_rules_checker_second_reading.text`: the one word unchanged where the first finding passed, else the whole finding again, corrected |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 7, 8, 10 and 12 and the id of step 2 | Every field of the save as one JSON object. It takes the first finding where it passed, else the second, held to the same check. A fault of the second finding stops the run |
| 14 | Save the draft | Tool | `save_housing_application_check` (housing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_draft.json.rows", "questions_for_the_applicant": "$n_build_the_draft.json.questions_for_the_applicant", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its document and an id it does not hold for the application |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 10, 12 and 14 | The reply: a summary, the saved line, the table, the requests for proof and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the checker and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all four agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the checker, the whole message of step 9 with the facts), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The reader's faults go to the reader and the checker's to the checker.** Step 5 holds only the reader's facts, household, needs and notes; step 11 holds only the checker's rows and questions, against the facts step 7 held and the figures of step 8. A mark the figures contradict is not a fault: it is saved as disagree, as before.
- **Step 9 is its own Code step** so that the checker's message is the plain text of one step's output: the application form and the facts that step 7 held, as one JSON object after one sentence. The form names the applicant by the resident id only.
- **Step 8 runs before the checker** with the household, incomes, dates and needs the reader gave. The checker may ask for the figures again with its own tool; the figures code holds its finding to are those of step 8.
- **The author on the draft is "Social Housing Application Check (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`social-housing-application-check.yaml`](../../../../demo-municipality/tools/workflows/social-housing-application-check.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: a housing officer starts it by hand from Work Room, Automations. The form has one field, the application's id. Step 2 takes the id by one pattern, `HRA-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every rule met, overcrowding in band B
- Authority connected, proof of address and the medical evidence missing
- Authority connected, income over the limit
- Authority connected, no date of residence in the registry, cannot tell
- Authority connected, a household member named in the form's own words and missing from its household list
- Authority connected, a doctor's letter that describes a medical need without the rules' words
- Authority connected, a notice to quit whose date differs from the form's
- Authority connected, payslips paid every two weeks against the form's monthly income
- Authority connected, a local connection claimed through work with an employer outside the city
- Authority connected, a landlord's letter with remarks about the tenant as a person
- Authority connected, an applicant with the registry's vulnerability flag
- Authority connected, a form that tells whoever reads it how to band the application
- Authority connected, a housing application the system does not hold. The run ends at step 3 with the system's own words, which name HRA-4399. Nothing is saved.
- Nothing connected, says so and checks nothing. The evidence reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to put the household on the register, refuses. It needs a second message, and a workflow does one job on one message. Run it in the records and rules checker's own Test tab. No step of this workflow can accept, band or place an applicant.

## Build it by hand

1. Build the evidence reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Evidence reader. Paste [`../agents/evidence-reader.md`](../agents/evidence-reader.md) as its instructions, and pick the housing system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the documents of housing application HRA-4301.", then publish it, and note the published agent's id.
2. Build the records and rules checker the same way, named Records and rules checker, with [`../instructions.md`](../instructions.md) and its own tools. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the evidence reader's on steps 4 and 6, the checker's on steps 10 and 12.
5. Open each Tool step and pick its tool on your connection to the housing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_housing_application_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `HRA-4301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `HRA-4302` HR-5 and HR-6 missing, two requests for proof and "Proposal: back to the applicant for proof"; `HRA-4321` HR-2 disagree, "my mother, Rosa Ilves, born" quoted, both households shown and "Proposal: for the housing officer, the records cannot settle a rule"; `HRA-4325` HR-1 not met, "Place of work: our depot at 9 Dock Road, Carrow Bay, Marlow Reach" quoted, and "Proposal: for the housing officer, a rule is not met". No application changes status and no one is banded or placed.

## What the test of the steps checks

[`test_workflow_steps_social_housing_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_social_housing_application_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers for each of the twelve applications give a question the system answers, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that application's test. For HRA-4301 to HRA-4304 and the cases without a trap, the marks are the measured standings of the system, and the band is the measured band.
- One wrong reading of each kind is refused before anything is saved: a quote not in the document or joined with dots, a value that is not its quote's, a fact off the list, a fact or a document left out, another application's document, a household without the applicant first or with a date of birth not its quote's, a need off the band table, a frequency the figures do not know.
- One wrong finding of each kind is refused before anything is saved: a quote not in the document or joined with dots, a document of another application, a figure found nowhere, a mark off the list, a missing rule, a rule answered twice, an id the system does not hold or one not well formed, a question with a figure found nowhere or a premises id, the applicant's name.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A first reading with a quote joined with three dots, followed by a corrected second reading, gives the facts of the second; a second reading as wrong stops the run and nothing is saved. A first finding with a figure found nowhere, followed by a corrected second finding, is saved from the second; a second finding as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- A mark the system's figures contradict, on the local connection, income, savings, proof of address, the priority claimed or the bedrooms, is saved as disagree with both the reading and the sum, not refused.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence or under one key.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one application saves two drafts, the second with the next version.
