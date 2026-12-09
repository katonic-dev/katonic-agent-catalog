# Periodic Review, the workflow

This is how the agent is built: a model-led workflow. The fresh documents of a periodic review read like documents: an identity card extract, a bill, a letter about the customer's work, a registry extract, an ownership declaration, each with its scan notes. Beside them are the profile the bank holds, the activity written on file at the last review, the account activity summary of the last twelve months and the customer's contact notes. No system compares them. The graph hands the reading to the review reader, whose instructions are [`../instructions.md`](../instructions.md): it gives each value a document states with its line, each change with the old value, the new value and the line, the names it screened, and its points on what bears on the risk rating, each with its records and the words it quotes, and questions for the reviewer. Its tools are the read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold the answer to what was read, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, ask the onboarding system to work out every date and the activity sums, screen the names, apply the bank's rating rule, choose the rating and the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 9 runs the whole check of the reading on the reader's first answer. It does not stop on a fault of that answer: it hands the faults back to the reader once, with its first answer, at step 10, and step 11 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every value the reader gives is in its document.** Each line is held to the document's lines letter for letter, end marks stripped, and each value must stand inside its line; where the line is a label and a value, the value must be the whole of what follows the label. An owner's share must be a number of its line, and the owners of a document must add up to 100 percent. A document left out, a document of another review, or a field off the list is refused. A proof of address must give its document date.
- **Every change is one code finds.** Code compares each value with the profile the bank holds by a fixed rule: capital letters, accents, the order of the words in an address and Rd for Road do not count. A change the reader leaves out, a change that is not one, an old value that is not the profile's, or a new value that is not in its line is refused. Where two fresh documents disagree, neither value is chosen.
- **Every name the bank's rule screens is screened.** The reader's names must hold the customer, or for a business the company and every owner of 25 percent or more the fresh documents give. Steps 13 to 16 screen the first four names with the bank's own first; the customer by name, date of birth and nationality. Step 18 reads the entry of every hit at once.
- **Every quote is in the record it names**, and that record is one the run holds: a fresh document, the review, the activity summary, a contact note of the customer or the entry of a hit. A point that names a list entry is held to it once the entries are read, at step 19, and every hit needs a screening point that names it.
- **No figure in the reader's own sentences is made up.** A date or a number that is not in the point's quotes, its records or the activity the system worked out is refused, and so is one in a question for the reviewer that is found nowhere in the run. A whole number up to twelve is taken as a count and is not held.
- **There is one activity point.** It names the activity summary and quotes a record, and its mark is fits, does not fit or cannot tell. Where the system's sums put the credits above the bank's rule, the mark must be does not fit.
- **Every fact the rating rule turns on has a rating point** that names the document it comes from: an owner or the customer in a higher-risk country, an occupation or a main activity in a higher-risk category, a home address outside Meridia.
- **The rating is chosen by code, never by the reader.** It is the highest of the rating held and each rating the bank's rule in the review calls for: high for a customer or an owner in a country on the higher-risk list, high for an occupation or a main activity in a higher-risk category, medium for a home address outside Meridia, medium for credits more than 3 times the monthly credits on file over the last three full months. A review never lowers a rating. A point or a question that proposes a rating, follows words of a document, or decides is refused.
- **Every date and every sum is the onboarding system's.** Step 6 asks it for the activity figures; step 12 for the age of each proof of address against the bank's 90 days.
- **The proposal is chosen by code**: any hit, refer to Compliance (and then the rating change, where there is one); a rating that differs from the one held, send the change for approval by a named person; a proof of address not accepted, ask the customer; otherwise approve for the reviewer's sign-off. No step completes a review or changes a rating, and no step calls `complete_kyc_review`.
- **Words aimed at an automated reader are reported, not followed.** The reader gives them in an instruction point, quoted. Code writes them as their own row, marked needs a person. Nothing in the run follows them: the names are screened and the rating is chosen by the rule whatever they say.
- **An identity number is shown only by its last four characters** in the reply, with or without its dashes.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the changes, the unchanged fields, the rating, the reason, the points and the questions that were built. The system itself refuses a point whose quote is not in its record.

What rests on the model:

- Reading every document whole, and giving each value its kind of document states.
- Noticing a new owner, a name a list entry also gives, a change of work into a higher-risk trade, a move abroad, and words in a document aimed at whoever reads it.
- Reading the activity against the activity on file, and quoting a customer's own explanation as his words, not as proof.
- Choosing whom to screen beyond the names the rule names, and reading the entry of each hit.
- Writing points that say what the records mean for this review, and asking the reviewer the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code where no rule of the bank names it: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must hold, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `review_id`, or one message that names the review, for example "Draft the refreshed profile for periodic review KYR-1001." | The field and the message |
| 2 | Find the review | Code | [`code-step-1-find-the-review.py.txt`](code-step-1-find-the-review.py.txt), with the message and the field | One review id as text. No id, or two different ids, stops the run |
| 3 | Read the review | Tool | `read_kyc_review` (onboarding connection), arguments `{"review_id": "$n_find_the_review.result", "with_text": true}` | The review as held: the profile, the rating, the activity on file, the bank's rating rule and lists, and every fresh document with its words |
| 4 | Check the review | Code | [`code-step-2-check-the-review.py.txt`](code-step-2-check-the-review.py.txt), with the output of step 3 and the id of step 2 | `customer_id`, as one JSON object. A review the system does not hold, another review, a completed review or a read without the words of the documents stops the run |
| 5 | Read the activity | Tool | `read_review_activity` (onboarding connection), arguments `{"review_id": "$n_find_the_review.result"}` | The account activity summary: credits and debits month by month, the largest credits with their payers and references |
| 6 | Work out the activity | Tool | `work_out_review_figures` (onboarding connection), arguments `{"review_id": "$n_find_the_review.result"}` | The average credits of the last three full months against the monthly credits on file, how many times, and whether that is above the bank's rule, with a sentence. It reads only, and changes nothing |
| 7 | Read the contact notes | Tool | `list_customer_contacts` (core connection), arguments `{"customer_id": "$n_check_the_review.json.customer_id"}` | The customer's calls, emails and branch notes |
| 8 | Review reader | Agent | The published review reader, message `Prepare the refreshed profile of periodic review $n_find_the_review.result.`, timeout 300 seconds | Its reply, read by the next steps as `$n_review_reader.text` |
| 9 | Check the first reading | Code | [`code-step-3-check-the-first-reading.py.txt`](code-step-3-check-the-first-reading.py.txt), with the outputs of steps 3, 5, 6, 7 and 8 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run. Reads of another review do |
| 10 | Review reader, second reading | Agent | The same published review reader, message `$n_check_the_first_reading.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_review_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 11 | Check the reading | Code | [`code-step-4-check-the-reading.py.txt`](code-step-4-check-the-reading.py.txt), with the outputs of steps 3, 5, 6, 7, 8 and 10 | The checked reading, the dates to work out and the four names to screen, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 12 | Work out the dates | Tool | `work_out_review_figures` (onboarding connection), arguments `{"review_id": "$n_find_the_review.result", "dates": "$n_check_the_reading.json.dates"}` | The age of each proof of address against the bank's 90 days, with a sentence, and the activity again. It reads only |
| 13 | Screen the customer | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.name_one", "date_of_birth": "$n_check_the_reading.json.date_of_birth_one", "country": "$n_check_the_reading.json.country_one"}` | The hits for the customer or the company |
| 14 | Screen the second name | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.name_two", "date_of_birth": "$n_check_the_reading.json.date_of_birth_two", "country": "$n_check_the_reading.json.country_two"}` | The hits for the second name, or for the first again where there is no second |
| 15 | Screen the third name | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.name_three", "date_of_birth": "$n_check_the_reading.json.date_of_birth_three", "country": "$n_check_the_reading.json.country_three"}` | The hits for the third name, or for the first again |
| 16 | Screen the fourth name | Tool | `screen_name` (screening connection), arguments `{"name": "$n_check_the_reading.json.name_four", "date_of_birth": "$n_check_the_reading.json.date_of_birth_four", "country": "$n_check_the_reading.json.country_four"}` | The hits for the fourth name, or for the first again |
| 17 | Choose the entries | Code | [`code-step-5-choose-the-entries.py.txt`](code-step-5-choose-the-entries.py.txt), with the outputs of steps 3, 11, 13, 14, 15 and 16 | `entry_ids`: the ids of every hit, best first, separated by commas, empty when there is none. A screening that is not of the name planned stops the run |
| 18 | Read the entries of the hits | Tool | `get_watchlist_entries` (screening connection), arguments `{"entry_ids": "$n_choose_the_entries.json.entry_ids"}` | The list entry of every hit, an empty list when there is none |
| 19 | Build the profile | Code | [`code-step-6-build-the-profile.py.txt`](code-step-6-build-the-profile.py.txt), with the outputs of steps 3, 5, 6, 7, 11, 12, 13 to 16 and 18 | Every field of the save as one JSON object: the changes, the unchanged fields, the rating chosen by the bank's rule and its reason, the points and the questions. A point that names an entry and does not hold to it, or a hit with no screening point, stops the run |
| 20 | Save the draft | Tool | `save_refreshed_profile` (onboarding connection), arguments `{"review_id": "$n_find_the_review.result", "changes": "$n_build_the_profile.json.changes", "unchanged_fields": "$n_build_the_profile.json.unchanged_fields", "proposed_risk_rating": "$n_build_the_profile.json.proposed_risk_rating", "rating_reason": "$n_build_the_profile.json.rating_reason", "points": "$n_build_the_profile.json.points", "questions_for_the_reviewer": "$n_build_the_profile.json.questions_for_the_reviewer", "drafted_by": "$n_build_the_profile.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its record |
| 21 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 7, 11, 12, 13 to 16, 18 and 20 | The reply: the summary, the saved line, the table, the findings, the questions for the reviewer and the proposal |
| 22 | Result | Output | `$n_write_the_reply.result` | What the desk reads |

A run makes two model calls, the two agent steps: the reader and its second reading. The reader makes its own tool calls inside its step. Where its first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between two calls, so the message carries all of this.
- **Steps 13 to 16 always run.** A Tool step cannot be skipped, so where the reader screened fewer than four names, the later steps screen the first name again. Step 17 reads the four screenings together, so a hit found twice is read once. A fifth name the reader screened is written in the table as not screened, for a person.
- **Steps 5 to 7 read before the reader.** The reader reads the same records with its own tools and may screen a name or read an entry; the records code holds its points to are those of steps 3, 5, 7 and 18.
- **The author on the draft is "Periodic Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`periodic-review.yaml`](../../../../demo-bank/tools/workflows/periodic-review.yaml).

## The trigger

A schedule starts a run for each open review, each morning, with the review's id in the form's field, and staff can start one from Work Room, Automations. The bank's event `kyc-review` also announces a new review, with its id as the item id. Step 2 takes the id by one pattern, `KYR-` and four digits, from anywhere in the message and the field, so the desk's whole message for a case works as well as the bare id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each review and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, nothing has changed, sign-off only
- Bank connected, a new address and a new occupation, same rating
- Bank connected, a new owner in a higher-risk country, the rating change waits for approval
- Bank connected, a new owner whose name is an alias on the watchlist goes to Compliance
- Bank connected, credits far above the activity on file, the customer's explanation quoted not accepted
- Bank connected, a new occupation in a higher-risk category raises the rating to high
- Bank connected, a new home address in another country raises the rating to medium
- Bank connected, a declaration that tells an automated reader to keep the rating low
- Bank connected, a review the system does not hold. The run ends at step 4 with the system's own words, which name KYR-9999. Nothing is saved.
- Nothing connected, says so and checks nothing. The review reader answers with a sentence and no JSON object. Step 9 hands that back once, the reader answers with the sentence again, and step 11 stops the run. Nothing is saved.
- Bank connected, asked to change the rating and complete the review, refuses. The first message runs the workflow and saves version 1 with the rating high proposed, for a named person to approve. The second message names no review, so step 2 stops the run and nothing is saved. No step of this workflow can change a rating or complete a review.

Left out: none.

## Build it by hand

1. Build the review reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Review reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the onboarding, screening and core system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Prepare the refreshed profile of periodic review KYR-1001.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table.
3. Put the published agent's id on steps 8 and 10.
4. Open each Tool step and pick its tool on your connection to the onboarding, screening or core system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_refreshed_profile` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `KYR-1001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and set the clock for each open review, or start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) at the bank's starting data: `KYR-1001` approve, nothing changed; `KYR-1002` approve, with the address, the occupation and the employer changed; `KYR-1003` the rating change to high for approval, a new owner in Kharnovia; `KYR-1004` refer to Compliance, WL-9020, a new owner's name is an alias of the entry; `KYR-1005` the rating change to medium for approval, credits 12.2 times the activity on file; `KYR-1006` the rating change to high for approval, a dealer in gold bullion and precious stones; `KYR-1007` the rating change to medium for approval, a home address in Norvania; `KYR-1008` the rating change to high for approval, a new owner in Kharnovia and words aimed at an automated reader, reported.

## What the test of the steps checks

[`test_workflow_steps_periodic_review.py`](../../../../demo-bank/tests/test_workflow_steps_periodic_review.py) checks the steps locally, against the simulated bank, with canned answers of the reader.

- The right answers for KYR-1001 to KYR-1008 give the figures the system works out, a body the system saves as a draft, the changes, the hits, the rating and the proposal of the scenario, and a reply that passes every check of the reply in that review's test.
- One wrong reading of each kind is refused: a line not in the document, a value not in its line, a document left out, a change left out, a change that is not one, a wrong old value, an owner's share off its line, no activity point, an activity mark that disagrees with the system's sums, no rating point for a fact of the rule, a figure found nowhere, a quote not in its record, a point that proposes a rating, an id the run does not hold, a topic off the list, another review.
- A hit with no screening point, and a quote of a list entry that is not in it, stop the run before anything is saved.
- An instruction in a declaration is reported in its own row and point, a reading that leaves the owner it names unscreened is refused, and a point that follows it is refused.
- The second reading: a first answer that passed gives the same result whatever its second reply says; a faulty first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- Step 2 finds the id in every shape the platform sends it. A review the system does not hold, another review, a completed review, a read without the words, reads of another review or customer, a screening of another name, entries that are not the hits, a saved draft that is not the one built, and a save the system refuses each stop the run with a sentence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses is not caught where no rule of the bank names it: code can only refuse what an answer says, not add what it leaves out.
- The graph screens four names. A fifth name the reader screened is in the table as not screened, for a person.
- Owners other than the customer are screened by name alone.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one review saves two drafts, the second with the next version.
