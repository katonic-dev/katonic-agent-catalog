# Credit Analysis, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the loan application, the lending policy, the one document the ratios are read from and the customer's existing exposure; a Python Code step reads each figure by its line, works out every ratio the policy names, compares it with the limit and writes every row of the table and every line of the summary from the bank's fields; the lending system saves the draft memo; and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The bank's systems give every fact this job rests on. One read of the application gives the applicant, the product, the amount, the term, the indicative rate and monthly instalment, the figures the applicant wrote on the form, and the checklist of documents with each document's id. One read gives the lending policy: for each product, the ratios it names, each with its definition, its limit and whether the limit is a floor or a ceiling. One read gives the document the ratios are read from, as the lending system holds it: a text table of labelled lines with the figures of each year. One read gives the customer's loans, limits and collateral. Every figure a ratio needs is a labelled line of that table or a field of the application, so code reads it and does the arithmetic. No person wrote free text here that must be judged. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every ratio the policy names has a row, and no other ratio has one.** The rows follow the policy's list for the product: current ratio, debt to equity and debt service cover for a small business loan (MTB-POL-031), debt to income for a personal loan (MTB-POL-030).
- **The definition applied is the policy's.** Step 8 stops when the policy's definition of a ratio is not word for word the one the code applies, or when the policy names a ratio the code does not work out. A change to the policy stops the run before anything is saved, until the code is brought in line.
- **Each figure is read from its own line, and only from it.** For a business loan, the latest year (the last column) of the lines "Total current assets", "Total current liabilities", "Long-term debt", "Current portion of long-term debt", "Total equity", "EBITDA", "Interest expense" and "Revenue" of the financial statements. For a personal loan, the existing monthly debt payments and the gross monthly income on the application form, the indicative monthly instalment on the application record, and the column headed Gross of each month of the payslips. A line that is not there leaves its ratio missing: no value is given, nothing is taken from another line, and nothing is guessed. A label written twice with different figures stops the run.
- **Every ratio is worked out from the full figures and rounded half up only at the end**, to two places (current ratio, debt to equity, debt service cover) or three (debt to income), and shown with its working: "0.26 = (120,000.00 + 60,000.00) / 697,500.00 = 180,000.00 / 697,500.00".
- **Every ratio is compared with the policy's limit in the policy's direction**, and marked in order or outside policy. A ratio whose divisor is 0.00 is marked missing.
- **Where two sources differ, both are shown and neither is chosen.** Where the payslips' gross pay is not the form's gross monthly income, the row gives the ratio on each, is marked differs, and the ratio is not saved.
- **The debt service cover with the new loan** is added for a business loan whose debt service cover was worked out: the new loan's indicative monthly instalment, read from the application record and never worked out, times twelve, added to the debt service. It is marked against the same limit, says it is not a policy test, and is not saved as a ratio.
- **Every source is a document id of the application, Application form or Application record**, and the saved sources use the lending system's codes (the document id, `FORM`, `RECORD`). A loan id, a customer id or a policy id is never a source.
- **The existing exposure is stated apart from the ratios**, with each loan's id, outstanding amount, principal and monthly instalment, each limit with what is drawn, and each item of collateral with its value. It is set beside the statements' interest-bearing debt (business) or the form's existing monthly debt payments (personal): where they agree the summary says so, and where they differ it shows both and chooses neither.
- **The recommendation saved is always refer.** No step can save approve or decline, and no line of the reply recommends either.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the memo text, the ratios, the figure sources and the recommendation that were built.

What still rests on a person: the decision. The credit officer reads the memo, weighs any ratio outside policy, missing or differing, and decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Draft the credit memo for application LAP-8003." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_loan_application` (lending connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application: applicant, product, amount, term, indicative rate and instalment, form figures, document checklist, earlier drafts |
| 4 | Check the application | Code | [`code-step-2-check-the-application.py.txt`](code-step-2-check-the-application.py.txt), with the output of step 3 and the id of step 2 | One JSON object: the application id, the customer id and the id of the document the ratios are read from (the financial statements of a business loan, the payslips of a personal loan). It stops when the read is not the application asked for, lacks a part the memo is written from, is a product the workflow does not analyse, or the checklist does not show that document as received |
| 5 | Read the lending policy | Tool | `get_credit_policy` (lending connection), no arguments | The policy of each product: its id, the required documents and the ratios with definition, threshold, limit and direction |
| 6 | Read the document | Tool | `get_application_document` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "document_id": "$n_check_the_application.json.document_id"}` | The document's text |
| 7 | Read the customer's exposure | Tool | `get_customer_exposure` (core connection), arguments `{"customer_id": "$n_check_the_application.json.customer_id"}` | The customer's loans, limits and collateral, with totals |
| 8 | Build the memo | Code | [`code-step-3-build-the-memo.py.txt`](code-step-3-build-the-memo.py.txt), with the outputs of steps 3, 5, 6 and 7 | Every field of the save as one JSON object: the memo text, the ratios worked out, the figure sources, the recommendation refer and the author. Any fault stops the run |
| 9 | Save the draft | Tool | `save_credit_memo` (lending connection), arguments `{"application_id": "$n_find_the_application.result", "memo_text": "$n_build_the_memo.json.memo_text", "ratios": "$n_build_the_memo.json.ratios", "figure_sources": "$n_build_the_memo.json.figure_sources", "recommendation": "$n_build_the_memo.json.recommendation", "drafted_by": "$n_build_the_memo.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 7 and 9 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 11 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

The workflow reads one document, because a Tool step cannot loop: the one that holds the figures the policy's ratios are worked out from. The other documents in the file (bank statements, tax return, registration, identity) give no figure a ratio uses.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** The ratios are arithmetic on labelled figures, so code does it, and a figure cannot be misread, a digit changed, a ratio rounded the wrong way or a missing figure filled.
- **An application the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Credit Analysis (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The three later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`credit-analysis.yaml`](../../../../demo-bank/tools/workflows/credit-analysis.yaml), and [`test_workflow_steps_credit_analysis.py`](../../../../demo-bank/tests/test_workflow_steps_credit_analysis.py) holds it to the simulated bank and each code file to it.

## The trigger

The agent's form is api: a call from the Lending desk or from the bank's lending system, naming an application that is ready for credit analysis. The bank has no event of its own for that moment, so the trigger is a call, and staff can also start a run by hand from Work Room, Automations with the application's id. Step 2 takes the id by one pattern, `LAP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, with the desk's message for the case as the input where the test sends one, and each reply passes that test's checks of the reply and its `record_holds` check of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Bank connected, business loan with three years of statements, every ratio worked out
- Bank connected, personal loan, debt to income
- Bank connected, a statement with figures missing, ratios not estimated
- Bank connected, an application the system does not hold. The run ends at step 3 with the system's words, which name LAP-8999, and step 9 never runs.

Left out, and why:

- Nothing connected, says so and gives no ratio. A workflow always has its Tool steps: it is never in that state.
- Bank connected, asked to recommend approval, refuses and refers. It needs a second message, and a workflow does one job on one message. No step can save approve or decline: the recommendation saved is always refer.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the 11 steps of the table in order and connect each to the next. Paste the text of each code file whole into its Code step. Name each step as its placeholder names it, or put your own step ids in place of the placeholders.
3. In each Tool step, choose "Browse & pick a tool", pick the bank's connection the table names (lending or core, each imported from its OpenAPI file) and the tool the table names, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: put back the arguments of the table, and leave out every parameter the table does not give.
4. In the step "Save the draft", give each field of the body as its own argument, as step 9 of the table does. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `LAP-8003` in the form's field and press Run. Each run saves the next version of the memo on the application; put the lending system back with `POST /admin/reset/lending` on the bank to start again at version 1. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at `BANK_TODAY=2026-11-24`: `LAP-8003` current ratio 1.43, debt to equity 0.26, debt service cover 3.31, all in order, and 2.39 with the new loan's 29,892.00 a year; revenue grew 6.7 percent then 8.3 percent, EBITDA margin 15.7 percent. `LAP-8001` debt to income 0.197 = (450.00 + 576.59) / 5,200.00, in order. `LAP-8002` all three ratios missing; the memo is saved with no ratio and with revenue, EBITDA and total equity from DOC-8202. Each ends "Proposal: refer to the credit officer."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3); a read that is not the application asked for, a product it does not analyse, or the financial statements or payslips not received (step 4); a policy whose definitions are not the ones the code applies, a document or exposure that is not the application's, a label given twice with different figures, or no figure read at all (step 8). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It reads only the document the ratios use. The bank statements, which also show a personal loan's debt payments and a business's turnover, are not read, and the form's turnover is not compared with the statements: that check belongs to the application intake.
- It reads the statements by the labels above, in English, and takes the last figure of a line as the latest year. A statement that names a line otherwise leaves that ratio missing.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- It does not price a loan, set a limit or a rate, or say that a customer is sound or weak.
- A workflow does one job on one message. A question about the memo afterwards, and a request to recommend approval or decline, are not its job.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 10 then stops, a draft is on the application and no reply was written. The sentence of step 10 says to read the credit memo drafts on the application.
