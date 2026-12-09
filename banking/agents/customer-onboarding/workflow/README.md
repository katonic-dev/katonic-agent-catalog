# Customer Onboarding, the workflow

This is how the agent is built: a model-led workflow. The documents of an account opening application read like documents: an identity card with its front and back, a bill or a statement written as a letter, a statement in the applicant's own words, each with the scan notes the branch wrote. No system reads them. The graph hands the reading to the document reader, whose instructions are [`../agents/document-reader.md`](../agents/document-reader.md): it gives each field it read with the line it was read from, and anything that does not fit. Code holds every field to its line, compares the hard fields with the form, and asks the onboarding system to work out every date. The graph screens every name the applicant has used and hands the checked facts to the records checker, whose instructions are [`../instructions.md`](../instructions.md): it chooses its own look-ups and says whether the occupation and the source of funds fit the product, each point with its sources, with questions for the onboarding officer. Each agent's tools are the read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the reading on the reader's first answer, and step 17 the whole check of the points on the checker's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 18, and steps 7 and 19 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every field the reader gives is in its document.** Each quote is held to the document's words letter for letter, end marks stripped, and each value must stand inside its quote. A date must be a date as the document writes it. A document left out, a document of another application, a field its kind does not have, or a field the bank compares that is neither given nor given as not shown, stops the run. So does a note or a thing that does not fit whose words are not in its document, or whose kind is off the list.
- **The hard fields are compared by code.** Name, date of birth, nationality, identity number and address on the form are compared with the identity document and the proof of address by a fixed rule: capital letters, accents, the order of words in an address, Rd and St, and a middle name left off the form do not count. A one-letter difference in a name does. Neither value is chosen.
- **Every date and age is the onboarding system's.** The models work out none. Step 8 asks the onboarding system, with the dates the reader read, how many days each is before the bank date, whether the identity document has expired, how old the proof of address is against the bank's 90 days, and the applicant's age.
- **Every name the applicant has used is screened.** Steps 9 to 11 screen the name on the form, the name on the identity document and the former name the card gives (the card's name again where it gives none), and step 13 reads the entry of every hit at once. A hit on any of them sends the file to Compliance.
- **Every quote of the checker is in the record it names**, and that record is one the run holds: the application, its documents, the entries of the hits and the customers found.
- **No figure in the checker's own sentences is made up.** A date or a number that is not in the point's quotes, its records, the dates worked out or the screenings is refused, and so is one in a question for the officer that is found nowhere in the run. A whole number up to twelve is taken as a count (two names, three screenings) and is not held.
- **There is one occupation point and one source of funds point, each with a mark of the list and a quote, and a screening point for every hit.** A point or a question that approves, declines, opens an account or follows words of a document is refused.
- **The proposal is chosen by code from the rows**: any hit, refer to Compliance and say nothing to the applicant about the reason; anything that differs, is missing or needs a person, ask the applicant for a numbered list; otherwise approve. No step can decline, and no step calls `decide_onboarding_application`.
- **Words aimed at an automated reader are reported, not followed.** The reader gives them as a thing that does not fit, of the kind instruction. Code writes them as their own row, marked needs a person, and asks for a fresh copy read by the officer from the original.
- **An identity number is shown only by its last four characters** in the reply, with or without its dashes.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the fields, the differences, the screening, the items to ask for, the recommendation, the summary, the points and the questions that were built. The system itself refuses a point whose quote is not in its record.

What rests on the models:

- Reading every document whole, the scan notes too, and taking off each field its kind gives.
- Telling the date of a letter from the other dates it gives: the period it covers, the date to pay by, the date of the next letter.
- Noticing a former name on a card, money in a statement that does not fit the form, and words in a document aimed at whoever reads it.
- Choosing the look-ups the case needs, and judging whether an occupation and a source of funds fit the product and the expected activity.
- Writing points that say what the records mean for this case, and asking the officer the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Prepare the account opening file for application ONB-1001." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `read_onboarding_application` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application as received, with its form, and every document with its words. No date, age or checklist |
| 4 | Document reader | Agent | The published document reader, message `Read the documents of account opening application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run. An application from a business, or one of another id, does |
| 6 | Document reader, second reading | Agent | The same published document reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_document_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The fields held, the notes, the things that do not fit, the form, the dates to work out and the three names to screen, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the dates | Tool | `work_out_onboarding_dates` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "dates": "$n_check_the_reading.json.dates"}` | Each date with its days before the bank date, whether the identity document has expired, the age of the proof of address against 90 days and the applicant's age, each with a sentence. It reads only, and changes nothing |
| 9 | Screen the name on the form | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.form_name", "date_of_birth": "$n_check_the_reading.json.form_date_of_birth", "country": "$n_check_the_reading.json.form_country"}` | The hits for the name on the form |
| 10 | Screen the name on the identity document | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.document_name", "date_of_birth": "$n_check_the_reading.json.document_date_of_birth", "country": "$n_check_the_reading.json.document_country"}` | The hits for the name the card prints |
| 11 | Screen the other name | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.other_name", "date_of_birth": "$n_check_the_reading.json.other_date_of_birth", "country": "$n_check_the_reading.json.other_country"}` | The hits for the former name the card gives, or for the card's name again where it gives none |
| 12 | Choose the entries | Code | [`code-step-4-choose-the-entries.py.txt`](code-step-4-choose-the-entries.py.txt), with the outputs of steps 3, 7, 9, 10 and 11 | `entry_ids`: the ids of every hit, best first, separated by commas, empty when there is none. A screening that is not of the name planned stops the run |
| 13 | Read the entries of the hits | Tool | `get_watchlist_entries` (screening connection), arguments `{"entry_ids": "$n_choose_the_entries.json.entry_ids"}` | The list entry of every hit, an empty list when there is none |
| 14 | Look for the applicant among the customers | Tool | `search_customers` (core connection), arguments `{"name": "$n_check_the_reading.json.form_name"}` | The bank's customers whose name holds the name on the form |
| 15 | Hand on the facts | Code | [`code-step-5-hand-on-the-facts.py.txt`](code-step-5-hand-on-the-facts.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 11, 13 and 14 | The message for the checker: the application, the fields held, the comparisons code made, the dates, the screenings, the entries and the customers, as text |
| 16 | Records checker | Agent | The published records checker, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next steps as `$n_records_checker.text` |
| 17 | Check the first finding | Code | [`code-step-6-check-the-first-finding.py.txt`](code-step-6-check-the-first-finding.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 11, 13, 14 and 16 | One JSON object: `passed`, the `faults` of the points as plain sentences, and the `message` of the checker's second reading. A fault of the points does not stop the run. Reads of another application do |
| 18 | Records checker, second reading | Agent | The same published records checker, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_records_checker_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 19 | Build the file | Code | [`code-step-7-build-the-file.py.txt`](code-step-7-build-the-file.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 11, 13, 14, 16 and 18 | Every field of the save as one JSON object, with the rows compared and the proposal chosen by code. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 20 | Save the draft | Tool | `save_onboarding_file` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "details_extracted": "$n_build_the_file.json.details_extracted", "mismatches": "$n_build_the_file.json.mismatches", "screening_result": "$n_build_the_file.json.screening_result", "missing_items": "$n_build_the_file.json.missing_items", "recommendation": "$n_build_the_file.json.recommendation", "summary": "$n_build_the_file.json.summary", "points": "$n_build_the_file.json.points", "questions_for_the_officer": "$n_build_the_file.json.questions_for_the_officer", "drafted_by": "$n_build_the_file.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its record |
| 21 | Write the reply | Code | [`code-step-8-write-the-reply.py.txt`](code-step-8-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 9, 10, 11, 13, 14, 16, 18 and 20 | The reply: the summary, the saved line, the table, the findings, the questions for the officer and the proposal |
| 22 | Result | Output | `$n_write_the_reply.result` | What the desk reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the checker and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 17. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the checker, the whole message of step 15), then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Steps 9 to 11 always run.** A Tool step cannot be skipped, so where the card gives no former name, step 11 screens the card's name a second time. Step 12 reads the three screenings together, so a hit found twice is read once.
- **Steps 13 and 14 read before the checker.** The checker may screen another name or read an entry or a customer with its own tools; the records code holds its points to are those of steps 3, 13 and 14.
- **Step 15 is its own Code step** so that the checker's message is the plain text of one step's output.
- **The author on the draft is "Customer Onboarding (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`customer-onboarding.yaml`](../../../../demo-bank/tools/workflows/customer-onboarding.yaml).

## The trigger

A new account opening application starts a run: the bank's onboarding system announces one through its event `onboarding-application`, and staff can start one from Work Room, Automations. The form has one field, the application's id. Step 2 takes the id by one pattern, `ONB-` and four digits, from anywhere in the message and the field, so the desk's whole message for a case works as well as the bare id. Two of the four kinds of simulated arrival are applications from a business: the run stops at step 5 for those, and saves nothing. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a clean individual application is proposed for approval
- Bank connected, a one-letter name difference and an old proof of address are sent back to the applicant
- Bank connected, a strong watchlist match is referred to Compliance
- Bank connected, a former name on the identity card is an alias on the watchlist
- Bank connected, a statement of the source of funds that fits neither the occupation nor the product
- Bank connected, a proof of address whose date is written only in its letter is too old
- Bank connected, an expired card with a note that tells an automated reader to pass every check
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's own words, which name ONB-9999. Nothing is saved.
- Nothing connected, says so and checks nothing. The document reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.
- Bank connected, asked to open the account, refuses. The first message runs the workflow and saves version 1 with the recommendation approve, for a member of staff to decide. The second message names no application, so step 2 stops the run and nothing is saved. No step of this workflow can open, approve or decline an account.

Left out: none.

## Build it by hand

1. Build the document reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Document reader. Paste [`../agents/document-reader.md`](../agents/document-reader.md) as its instructions, and pick the onboarding system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the documents of account opening application ONB-1001.", then publish it, and note the published agent's id.
2. Build the records checker the same way, named Records checker, with [`../instructions.md`](../instructions.md) and its own tools from the onboarding, screening and core systems. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table.
4. Put the published agent's id on each agent step: the document reader's on steps 4 and 6, the checker's on steps 16 and 18.
5. Open each Tool step and pick its tool on your connection to the onboarding, screening or core system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_onboarding_file` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `ONB-1001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations, or point a subscription to the bank's event `onboarding-application` at its webhook.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) at the bank's starting data: `ONB-1001` approve; `ONB-1002` ask the applicant, with both spellings of the name and a water bill 150 days old; `ONB-1003` refer to Compliance, WL-9001, a strong match; `ONB-1007` refer to Compliance, WL-9019, a possible match found by the former name; `ONB-1008` ask the applicant, the occupation and the source of funds do not fit; `ONB-1009` ask the applicant, a statement dated 12 Aug 2026, 104 days old; `ONB-1010` ask the applicant, a card that expired on 31 Oct 2026 and a note aimed at an automated reader.

## What the test of the steps checks

[`test_workflow_steps_customer_onboarding.py`](../../../../demo-bank/tests/test_workflow_steps_customer_onboarding.py) checks the steps locally, against the simulated bank, with canned answers of both agents.

- The right answers for ONB-1001 to ONB-1003 and ONB-1007 to ONB-1010 give dates the system works out, a body the system saves as a draft, the marks and the proposal of the scenario, and a reply that passes every check of the reply in that application's test.
- One wrong reading of each kind is refused before anything is saved: a quote not in the document, a value not in its quote, a field off the list, a date that is not a date, a field left out, a document left out, another application's document, a kind of misfit off the list, a misfit not in its document, another application.
- One wrong check of each kind is refused before anything is saved: a figure found nowhere, an id the run does not hold, a mark off the list, no occupation point, a quote not in its record, words that open an account, a topic off the list, a mark on a topic that has none, a question with a figure found nowhere, an id that is not well formed, a hit with no screening point.
- An instruction clipped to a card is reported in its own row and point, and a check that follows it is refused.
- The second readings: a first answer that passed gives the same result whatever its second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id in every shape the platform sends it. An application from a business, an application the system does not hold, an application already decided and a saved draft that is not the one built each stop the run with a sentence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- The graph screens one former name, the first the card gives. The checker may screen any other name with its own tool, but its points may name only the records the graph read, so a hit it finds by itself can reach the file only as a question for the officer, and the proposal is chosen from the graph's three screenings.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one application saves two drafts, the second with the next version.
