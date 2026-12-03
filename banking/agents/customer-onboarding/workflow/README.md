# Customer Onboarding, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the application and its two documents from the bank's onboarding system, screen the name on the form and the name on the identity document with the screening service and read the entry of every hit, a Python Code step compares each field of the form with the documents by a fixed rule and writes every row of the file, every line of the summary and the proposal from the fields the bank's systems give, the onboarding system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The onboarding system gives, in one read of the application, the form as the applicant typed it, the checklist of the documents the bank requires for an individual with the id of each one received, the bank's rule on the age of a proof of address and the bank's date (`read_on`). Each document is read as the text the branch scanner extracted: one line for each printed field (`Surname and given names: Odalys Merrowby`, `Date of expiry: 2034-04-16`, `Supply address: ...`), with the document's date and its age in days at the bank's date. The screening service gives each hit with its score, and the list gives each hit's entry. Every value the file compares is one of those fields, and no free text has to be judged. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is written once, in the order the instructions set**: the identity document, the proof of address, full name, date of birth, nationality, identity number, address, and the screening of the applicant as the last row.
- **Every mark follows from the values by a fixed rule**, the same on every run:
  - the identity document agrees when its date of expiry is not before the bank's date, differs when it is, and is missing when the checklist marks it not received or the extract gives no date of expiry;
  - the proof of address agrees when its age in days, as the system gives it, is within the days of the bank's rule (90), differs when it is older, and is missing when not received or undated;
  - a field agrees when the form and every document that prints it say the same, and differs when one does not. Capital letters, accents, the order of words in an address, Rd for Road, St for Street and a middle name left off the form are not differences. A one-letter difference in a name is. The full name is compared with the identity document and the proof of address, the address with the proof of address, the date of birth, nationality and identity number with the identity document;
  - the screening agrees when neither screening finds a hit and needs a person on any hit.
- **A hit is judged from the entry's own values**: a strong match only when the score is 90 or more, the entry's date of birth and nationality (its code or its name) are the applicant's, and the entry's identity number, where it has one, is the applicant's own. Any other hit is a possible match.
- **The proposal follows a fixed order.** Refer to compliance on any hit, naming the entry and saying that the branch is not to open the account and that nothing is to be said to the applicant about the reason. Otherwise ask the applicant, with a numbered list of each item that differs or is missing: for a field, which value is right and a document that shows it; for a document, one that meets the bank's requirement. Otherwise approve. Nothing proposes a decline.
- **Neither value is chosen.** A field that differs shows the form's value and each document's value, and the saved draft holds a mismatch for each document that differs.
- **An identity number is shown only by its last four characters** in the reply. The saved draft holds it in full, as the document prints it.
- **Every date is written as day, short month and year**, and every id is one the systems returned.
- **The reply matches the draft.** It is written only when the onboarding system said the draft was applied, and the saved draft holds the details, the mismatches, the screening result, the missing items, the recommendation, the summary and the author that were built.

What still rests on a person: everything the file leads to. The onboarding officer approves, declines or asks the applicant, and decides an application in the onboarding system under their own name. Compliance decides a strong or a possible match. Code does not judge whether a document is genuine: it reads what the scanner printed, and the officer saw the original.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Prepare the account opening file for application ONB-1001." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_onboarding_application` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application: the form, the documents received, the checklist, the bank's rules and the bank's date |
| 4 | Plan the reads | Code | [`code-step-2-plan-the-reads.py.txt`](code-step-2-plan-the-reads.py.txt), with the output of step 3 and the id of step 2 | The ids of the identity document and of the proof of address as one JSON object. It stops when the read is not the application asked for, lacks a part the file is written from, is an application from a business, or holds neither document |
| 5 | Read the identity document | Tool | `get_onboarding_document` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "document_id": "$n_plan_the_reads.json.identity_document_id"}` | The document's text, its date and its age in days |
| 6 | Read the proof of address | Tool | `get_onboarding_document` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "document_id": "$n_plan_the_reads.json.proof_of_address_id"}` | The document's text, its date and its age in days |
| 7 | Plan the screening | Code | [`code-step-3-plan-the-screening.py.txt`](code-step-3-plan-the-screening.py.txt), with the outputs of steps 3, 5 and 6 | The name, date of birth and nationality on the form, and those on the identity document, as one JSON object. It stops when a document read is not the one the checklist names |
| 8 | Screen the name on the form | Tool | `screen_name` (screening connection), arguments `{"name": "$n_plan_the_screening.json.form_name", "date_of_birth": "$n_plan_the_screening.json.form_date_of_birth", "country": "$n_plan_the_screening.json.form_country"}` | The hits, each with its entry id, score and the service's word on the date of birth and the nationality |
| 9 | Screen the name on the identity document | Tool | `screen_name` (screening connection), arguments `{"name": "$n_plan_the_screening.json.document_name", "date_of_birth": "$n_plan_the_screening.json.document_date_of_birth", "country": "$n_plan_the_screening.json.document_country"}` | The hits of the document's name |
| 10 | Choose the entries | Code | [`code-step-4-choose-the-entries.py.txt`](code-step-4-choose-the-entries.py.txt), with the outputs of steps 3, 5, 6, 8 and 9 | The ids of every hit, best first, separated by commas, as one JSON object: empty when neither screening finds a hit. It stops when a screening is not of the values step 7 gave |
| 11 | Read the entries of the hits | Tool | `get_watchlist_entries` (screening connection), arguments `{"entry_ids": "$n_choose_the_entries.json.entry_ids"}` | Each entry in full, in the order given. An empty list for no hit |
| 12 | Build the file | Code | [`code-step-5-build-the-file.py.txt`](code-step-5-build-the-file.py.txt), with the outputs of steps 3, 5, 6, 8, 9 and 11 | Every field of the save as one JSON object: the details read, the mismatches, the screening result, the missing items, the recommendation, the summary and the author. It stops when the entries read are not the entries of the hits |
| 13 | Save the draft | Tool | `save_onboarding_file` (onboarding connection), arguments `{"application_id": "$n_find_the_application.result", "details_extracted": "$n_build_the_file.json.details_extracted", "mismatches": "$n_build_the_file.json.mismatches", "screening_result": "$n_build_the_file.json.screening_result", "missing_items": "$n_build_the_file.json.missing_items", "recommendation": "$n_build_the_file.json.recommendation", "summary": "$n_build_the_file.json.summary", "drafted_by": "$n_build_the_file.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, the application's status, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 8, 9, 11 and 13 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 15 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Each document prints its fields on lines of their own, each mark is a rule over two values, so code applies it, and a row cannot be left out, written twice or given a value a record does not hold. The scanner's line "the expiry date is in the future" is printed on every card, an expired one included: code reads the date of expiry itself and compares it with the bank's date.
- **The two documents are read on every run.** A Tool step cannot run only sometimes, so where one required document is not received, its step reads the other document again, and step 12 marks the missing one missing and asks for it.
- **Both names are screened on every run**, the name on the form and the name on the identity document, each with its own date of birth and nationality, as the instructions ask for each name. Where the two are the same, step 9 is the same read again. A screening is only a read and stores nothing.
- **The entries of every hit are read in one step**, with `get_watchlist_entries`, which takes the hits' ids at once and gives an empty list for none. A step that read one entry by its id could not run for a screening with no hit, the usual case.
- **An application the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **An application already approved or declined ends the run at step 13**: the file is built and the save is tried once, the onboarding system refuses it with its own words, and nothing is saved.
- **The author on the draft is "Customer Onboarding (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`. Two Tool steps call `get_onboarding_document` and two call `screen_name`, each with its own arguments: their ids say what each reads.
- The later code files that take a Tool step's output begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`customer-onboarding.yaml`](../../../../demo-bank/tools/workflows/customer-onboarding.yaml), and [`test_workflow_steps_customer_onboarding.py`](../../../../demo-bank/tests/test_workflow_steps_customer_onboarding.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is event-triggered: an account opening application arriving at the bank. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `ONB-` and four digits, from the field and from the message, and nothing else: the document ids the desk's account names (`OND-1001-01`) do not fit it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the bank raises the event `onboarding-application` with `POST /admin/simulate/onboarding-application`, and its new application's id fills the form's field. Two of its four kinds of arrival are applications from a business, which this workflow does not prepare: the run stops at step 4.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a clean individual application is proposed for approval (ONB-1001)
- Bank connected, a one-letter name difference and an old proof of address are sent back to the applicant (ONB-1002)
- Bank connected, a strong watchlist match is referred to Compliance (ONB-1003)
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's own words and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to open the account, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can open or decide an account: `decide_onboarding_application` is not one of its tools. A message that asks only for that names no application, and step 2 stops the run.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Customer Onboarding and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Tool, Code, Tool, Tool, Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the bank's onboarding connection (imported from its OpenAPI file) and `get_onboarding_application`, and check that its arguments read `{"application_id": "$n_find_the_application.result"}` with your own step id.
5. Run one test with an application id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-plan-the-reads.py.txt`](code-step-2-plan-the-reads.py.txt), with your own ids in place of the `n_` names.
7. Click the second and third Tool steps, pick `get_onboarding_document` on the onboarding connection for each, with the arguments of steps 5 and 6 of the table.
8. Click the third Code step and paste [`code-step-3-plan-the-screening.py.txt`](code-step-3-plan-the-screening.py.txt), with your own ids.
9. Click the fourth and fifth Tool steps, pick `screen_name` on the bank's screening connection for each, with the arguments of steps 8 and 9 of the table.
10. Click the fourth Code step and paste [`code-step-4-choose-the-entries.py.txt`](code-step-4-choose-the-entries.py.txt). Click the sixth Tool step, pick `get_watchlist_entries` on the screening connection, with `{"entry_ids": "$n_choose_the_entries.json.entry_ids"}`.
11. Click the fifth Code step and paste [`code-step-5-build-the-file.py.txt`](code-step-5-build-the-file.py.txt). Click the seventh Tool step, pick `save_onboarding_file` on the onboarding connection, and put the arguments of step 13 of the table, one field per argument. Picking the tool leaves only `application_id`, and a run with that alone is refused by the bank. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
12. Click the last Code step and paste [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with your own ids in place of the `n_` names.
13. Set the Output step to the result of the last Code step.
14. On the Test tab, type `ONB-1001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: put the onboarding system back with `POST /admin/reset/onboarding` on the bank before each test run. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `ONB-1001` every row agrees, the bill 26 days old, the card valid until 16 Apr 2034, and "Proposal: approve"; `ONB-1002` the full name differs (Isadora Fenimore on the form, Isadora Fennimore on OND-1002-01 and OND-1002-02), the water bill 150 days old, and "Proposal: ask the applicant for" those two items; `ONB-1003` every field agrees, the screening needs a person (WL-9001, score 100, date of birth, nationality and identity number matching) and "Proposal: refer to compliance, entry WL-9001". `ONB-9999` ends at step 3 with the system's 404 and nothing is saved.

## What the test of the steps checks

The test of the steps checks them locally, with no model, against the simulated bank at `BANK_TODAY=2026-11-24`.

- The three applications `ONB-1001` to `ONB-1003`, each sent as the desk's whole message, give a body the bank saves as draft version 1, and a reply that passes every check of the reply and the `record_holds` check in that application's test in [`../tests.yaml`](../tests.yaml), with the recommendation of the right answer. The draft the application holds afterwards is the body that was built, and the application stays received.
- The rows are in the order the instructions set, every mark is one of the four, and no cell holds a vertical bar. The marks of each case are the right answers of the scenarios.
- The one-letter name difference gives a mismatch for each document and both values, the strong match is judged from the entry, the identity number is shown only by its ending, and a hit whose entry has another date of birth is a possible match.
- An application that arrives by the bank's event, in each of its four forms, is read from the event's message: the complete pack is approved, the expired card is asked for, and the two applications from a business stop at step 4.
- A required document not received is marked missing, its fields are not checked, and the proposal asks for it.
- With ONB-1001 approved first, the save is refused with the system's words and nothing is saved.
- A message with no application id or with two, a read of another application than the one asked for, a document, a screening or an entry read that is not the one planned, each stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- The rules of what counts as a difference: a one-letter name difference, a date or a number differs; capital letters, accents, a middle name left off, Rd for Road and the order of words in an address do not.
- The first step reads the id in every shape: the bare id, a sentence, `application_id: ONB-1002`, `application_id ONB-1002`, the form as JSON, the message with the form's field, and the desk's whole message of each case.
- Each code file holds the functions of `step.py` unchanged, and the six were run as text with their variables filled in from the bank's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for, an application from a business or one with no document (step 4), reads that do not agree (steps 7, 10 and 12), an application already decided (step 13). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to open, decline or tell the applicant anything, are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- Only the two documents the bank requires for an individual are read. Any other document on the application is not.
- A save the system refuses is not corrected and tried again: the run ends at the refusal.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 14 then stops, a draft is on the application and no reply was written. The sentence of step 14 says to read the files on the application.
