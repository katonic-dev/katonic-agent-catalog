# Loan Application Intake, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the loan application, the list of its documents, the lending policy and each document on file; a Python Code step checks each required document by its lines, compares every figure on the application form with each document that gives it, and writes every row of the table and every line of the summary from the bank's fields; the lending system saves the draft list; and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The bank's lending system gives every fact this job rests on. One read of the application gives the applicant, the product, the amount, the figures the applicant wrote on the form, and the checklist of the documents the product requires, each marked received with its document id or missing. One read lists the documents received with their types. One read gives the lending policy: for each product, its required documents in order. One read of each document gives its text as the lending system holds it: labelled lines ("Name:", "Valid until:", "Employer:", "Status:"), text tables of months and figures (payslips, statements), a Revenue line for each year, and letters in a fixed form ("gross monthly salary of USD 5,200", "since 1 April 2016"). Code reads each of these by its label. No person wrote free text here that must be judged. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every required document of the policy has a row, in the policy's order, and no other document has one.** Step 13 stops when the application's checklist is not the policy's list for the product.
- **A document the checklist marks missing is marked missing**, and nothing is written about what it would show. Its type is saved in the list of missing items.
- **A document on file is in order only when its text shows what its type should show**, read by fixed rules: an identity document names the applicant on its Name line and is valid until a date on or after the day the application was received; payslips have a Gross and a Net column and at least three months, with an employer and employee that agree with the form; personal bank statements have account lines for at least three months; an employment letter names the applicant, the employer on the form and a gross monthly salary; a registration certificate names the applicant with the status active; financial statements name the applicant and have a Revenue line with as many years as the policy's label asks for the amount (three years for a loan over USD 100,000); business bank statements have a Credits column for at least six months. A document that fails a rule, or contradicts the form, is marked differs with the reason. The identity number and the date of birth are never written.
- **Every form figure that a document gives is compared with it.** For a personal loan: gross monthly income against the Gross column of each month of the payslips and against the employment letter's salary; existing monthly debt payments against the loan payment lines of each month of the statements, compared by size, since a statement writes a payment with a minus sign; the employment start against the letter's date. For a small business loan: average monthly turnover against the average of the Credits column of the business statements; annual turnover against the latest year's revenue in the financial statements; years trading against "Incorporated N years ago" in the registration certificate. A form figure that no document gives has no row.
- **A figure a document states is in order only when it is equal**, to the cent. A figure code works out (the average of the monthly credits) is in order when it is less than 1 percent of the form figure away from it; the row shows the total, the number of months, the average and the gap.
- **The documents are compared with each other**: for a personal loan, the net pay of each month on the payslips against that month's salary credit on the statements, in a row of its own marked Intake check.
- **Where two values are not equal, both are shown with both sources and neither is chosen.** No line says which is right.
- **The proposal follows from the marks**: "send the pack to the loan officer" only when nothing is missing and nothing differs; otherwise "send the list to the loan officer" with a numbered list of each document to ask for, each document to check and each figure to confirm.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the missing items, the figures and the notes that were built.

What still rests on a person: what to ask the applicant for, and whether a figure that differs matters. The loan officer decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Check the pack for application LAP-8002 against the documents the product requires." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_loan_application` (lending connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application: applicant, product, amount, term, form figures, document checklist, earlier drafts |
| 4 | Read the list of documents | Tool | `list_application_documents` (lending connection), arguments `{"application_id": "$n_find_the_application.result"}` | Each document received, with its id and type |
| 5 | Check the application | Code | [`code-step-2-check-the-application.py.txt`](code-step-2-check-the-application.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: the application id and six document ids, `document_1` to `document_6`: the documents on file in the checklist's order, then the first of them again in each slot left. It stops when the read is not the application asked for, is a product the workflow does not check, a document the checklist shows as received is not in the list with that type, no document is on file, or more than six are |
| 6 | Read the lending policy | Tool | `get_credit_policy` (lending connection), no arguments | The policy of each product: its id, title and required documents |
| 7 | Read document 1 | Tool | `get_application_document` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "document_id": "$n_check_the_application.json.document_1"}` | The document's text |
| 8 | Read document 2 | Tool | `get_application_document`, the same with `document_2` | The document's text |
| 9 | Read document 3 | Tool | `get_application_document`, the same with `document_3` | The document's text |
| 10 | Read document 4 | Tool | `get_application_document`, the same with `document_4` | The document's text |
| 11 | Read document 5 | Tool | `get_application_document`, the same with `document_5` | The document's text |
| 12 | Read document 6 | Tool | `get_application_document`, the same with `document_6` | The document's text |
| 13 | Build the list | Code | [`code-step-3-build-the-list.py.txt`](code-step-3-build-the-list.py.txt), with the outputs of steps 3, 4, 6 and 7 to 12 | Every field of the save as one JSON object: the missing document types, the figures with their sources, the notes and the author. Any fault stops the run |
| 14 | Save the draft | Tool | `save_missing_items` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "missing_items": "$n_build_the_list.json.missing_items", "extracted_figures": "$n_build_the_list.json.extracted_figures", "notes": "$n_build_the_list.json.notes", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 7 to 12 and 14 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

A Tool step cannot loop, so the workflow reads six documents, the most any product of the policy requires (a small business loan requires six, a personal loan four). Where fewer are on file, each slot left reads the first document again, and code sets the second read aside. The document steps are named `n_get_document_one` to `n_get_document_six` in the code files.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** The documents are read by their labelled lines and the figures compared by fixed rules, so a figure cannot be misread, a digit changed, a missing document described or a gap filled.
- **An application the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Loan Application Intake (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`loan-application-intake.yaml`](../../../../demo-bank/tools/workflows/loan-application-intake.yaml), and [`test_workflow_steps_loan_application_intake.py`](../../../../demo-bank/tests/test_workflow_steps_loan_application_intake.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is event-triggered: a loan application arriving at the bank. The bank's lending system announces one through its event `loan-application` (`POST /admin/simulate/loan-application` adds a received application, `LAP-8101` onward, with its documents), and the event's message carries the new application's id. Staff can also start a run by hand from Work Room, Automations with the application's id. Step 2 takes the id by one pattern, `LAP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, with the desk's message for the case as the input where the test sends one, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, a complete personal loan pack is passed to the loan officer
- Bank connected, two missing documents and a turnover figure that differs
- Bank connected, a complete business pack with three years of statements
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's words, which name LAP-8999, and step 14 never runs.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to approve the loan, refuses. It needs a second message, and a workflow does one job on one message. No step can approve, decline or write to the applicant: the only save is the draft list.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the 16 steps of the table in order and connect each to the next. Paste the text of each code file whole into its Code step. Name each step as its placeholder names it, or put your own step ids in place of the placeholders.
3. In each Tool step, choose "Browse & pick a tool", pick the bank's lending connection (imported from its OpenAPI file) and the tool the table names, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: put back the arguments of the table, and leave out every parameter the table does not give. Steps 7 to 12 are the same tool, each with its own slot of step 5.
4. In the step "Save the draft", give each field of the body as its own argument, as step 14 of the table does. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `LAP-8002` in the form's field and press Run. Each run saves the next version of the list on the application; put the lending system back with `POST /admin/reset/lending` on the bank to start again at version 1. Then publish, and point the bank's `loan-application` event at the workflow's webhook.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `LAP-8001` all four documents in order, and gross monthly income 5,200.00, debt payments 450.00, the employment start and net pay 4,010.00 against the salary credits all in order: "Proposal: send the pack to the loan officer." `LAP-8002` the latest tax return and the declaration of ultimate owners missing; average monthly turnover 62,000.00 on the form against 51,400.00 worked out from DOC-8203 (total credits 308,400.00 over six months), and annual turnover 744,000.00 against revenue of 612,000.00 in DOC-8202, both differ: "Proposal: send the list to the loan officer." with four numbered items. `LAP-8003` all six documents in order, DOC-8302 with three years; average monthly turnover 136,667.00 against 136,566.67, a gap of 100.33, in order: "Proposal: send the pack to the loan officer."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3); a read that is not the application asked for, a product it does not check, a checklist that does not agree with the list of documents, no document on file or more than six (step 5); a checklist that is not the policy's list, or a document read that is not the application's or not of its checklist type (step 13). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It reads each document by the labels above, in English. A document written otherwise is marked differs with the rule it failed, and the loan officer reads it. A tax return, a declaration of ultimate owners and the directors' identity documents are checked only for naming their kind; their content is shown, not judged, and their figures (a tax return's taxable profit, for example) are not compared with the financial statements.
- It compares only the figures named above. A form figure such as the number of employees, which no document gives, has no row.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- It does not approve or decline an application, price a loan, or comment on the applicant's creditworthiness, and it writes to no applicant.
- A workflow does one job on one message. A question about the list afterwards, and a request to approve or decline, are not its job.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 15 then stops, a draft is on the application and no reply was written. The sentence of step 15 says to read the missing items drafts on the application.
