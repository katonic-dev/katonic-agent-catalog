# Meridian Trust Bank (simulated)

Meridian Trust Bank is simulated, and so is every person, company, account and record in this service. Nothing here describes a real bank or a real customer.

This is one small service that plays the back-office systems of a bank, so that AI agents have something realistic to read from and act on. It holds twenty-three systems with simulated data. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real bank keeps separate systems. Next to them it serves the public website of a simulated regulator, which is not one of the bank's systems.

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

## The twenty-three systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| core | `/core` | customers, accounts, transactions, contacts, credit exposure, the sums of the fees on an account, a check of the passages a reply cites | 10 |
| cards | `/cards` | cards, card payments, blocks, replacements, disputes | 7 |
| screening | `/screening` | sanctions and politically-exposed-person alerts, the watchlist, several names screened at once | 10 |
| aml | `/aml` | transaction monitoring alerts and the investigations saved on them, rules, counterparties, cases, the sums of an alert's transactions | 10 |
| payments | `/payments` | payments, investigations, the repair queue, rules, bank directory | 18 |
| lending | `/lending` | loan applications, documents, credit policy, approved loans, the ratios of an application, the sums of an intake check, the file of an approved loan and the sums of a document check | 17 |
| fraud | `/fraud` | fraud cases on card payments and payments (in full, or as raised), the rules that raise them, the devices on a customer's profile, the figures of a case, decisions | 10 |
| recon | `/recon` | reconciliation breaks between the ledger and bank statements (in full, or as the run raised them), the ledger and statement entries (each readable and searchable), the sum of named entries against a break, matching rules, proposals, postings | 11 |
| news | `/news` | a simulated press archive from two simulated outlets, for adverse media screening | 4 |
| onboarding | `/onboarding` | account opening applications and their documents, each also as it reads, the dates of an application's documents, the shares along a company's ownership chain, the bank's requirements, periodic reviews of existing customers, each also as it reads with its account activity, and the figures of a review | 20 |
| complaints | `/complaints` | customer complaints, the complaints procedure, classifications, responses and redress | 11 |
| collections | `/collections` | transcripts of collections calls, the conduct rules, promises to pay, call reviews | 10 |
| audit | `/audit` | control tests of policy MTB-POL-033, tickets, change records, access reviews, recovery tests; the regulator's publications as published, the bank's policy library, regulatory digests; suppliers, supplier assessments against MTB-STD-041 and the documents each supplier sent | 25 |
| itops | `/itops` | incidents, monitoring metrics, dashboards, recent changes, runbooks | 11 |
| legacy | `/legacy` | an old core system, read only: tables with cryptic names, stored procedures, batch programs, copybooks and recorded job runs | 13 |
| funds | `/funds` | a pension scheme: funds and fact sheets, members, holdings, contribution batches, transfer forms | 14 |
| crm | `/crm` | relationship managers' meetings, what a client holds across the bank, earlier contact | 7 |
| finance | `/finance` | a finance warehouse (general ledger and management accounts for 24 months) that answers one read-only SQL query at a time | 4 |
| research | `/research` | simulated listed companies on a simulated exchange: filings, prices, consensus estimates, the ratios worked out from the filings; the central bank's rate decisions, their statements and press conferences, and the treasury's rate view and positions | 12 |
| deposits | `/deposits` | account servicing: the deposit products with their terms, an account's balances by type (booked, held, arranged overdraft, available), holds, standing orders with each payment made, direct debit mandates with each collection, refund claims, a statement for a month, the interest of a period, and a check of all of them against the booked entries | 18 |
| loans | `/loans` | loan servicing: the instalments of each loan, the repayments with their split into interest and principal, the arrears on any day, the arrears on record, the settlement figure, agreed arrangements, receipts no loan was found for, and a check of the arrears on record | 11 |
| processing | `/processing` | card processing: card authorisations and how each one cleared, the card scheme's chargeback rules, chargebacks with their time limits and the merchant's evidence, and a check of both | 11 |
| ledger | `/ledger` | the general ledger at the level of a posting: the chart of accounts, the posting rules, the journals a run posts each night from the entries of account servicing and loan servicing, the trial balance, the control accounts set against the customer balances, the loans and the receipts that wait for a loan, journals entered by a person as drafts, and a check of every batch against the entries behind it | 18 |

For each system `<path>`:

- `<path>/openapi.json` is its OpenAPI 3.0.3 document. Every operation has a snake_case `operationId` (verb first, unique across the whole service), a summary and a description written for a language model.
- `<path>/docs` is its docs page. It loads nothing from the internet.
- `<path>/mcp` is its MCP address over streamable HTTP. `<path>/sse` is the same tools over SSE. The tool names and descriptions are the `operationId`s and descriptions of the OpenAPI document, built from it, never kept twice.

The landing page `/` lists all of this with the counts of open items. `/health` and `/healthz` answer without a key.

Operations that only read are plain reads. Operations that write come in two kinds:

- A draft (a recommendation, a narrative, a reply, a proposal, missing items, a memo, document differences, a contact note) is stored with who wrote it (a free-text field, default `agent`), a time and a version number. Earlier versions are kept.
- A change (close an alert, release a repair, block a card, request a replacement, open a dispute, recall a payment) changes a status. Where the person who decides is listed (`decided_by`, `approved_by`) the call needs the name. A change is refused with 409 and a readable message when a precondition fails, for example the alert is already closed.

This is a simulator with its own state. A write really changes it, and the answer says `"applied": true`. There is deliberately no operation that files a report.

In all, 282 operations. Changes in the newer systems: `decide_fraud_case`, `post_break_resolution`, `decide_onboarding_application`, `complete_kyc_review`, `send_complaint_response`, `mark_call_reviewed` and `post_contribution_batch`. Drafts: the fraud case summary, the break proposal, the media screening summary, the onboarding file, the refreshed profile, the complaint classification, the complaint response, the call review, the evidence pack and the regulatory digest. The evidence pack gives no conclusion: the auditor concludes. The regulatory digest files nothing and changes no policy: the compliance officer decides. The monitoring system has a draft for the work on an alert before a person opens a case (`save_alert_investigation`): the findings with their evidence ids, the narrative and a recommendation. When a person opens a case from that alert, the latest narrative becomes the first narrative version of the case. The monitoring system works out the counts, totals and shares of an alert's transactions, of named transactions of its account or of a period of the account (`work_out_alert_sums`), and a saved investigation whose findings carry quotes and figures is checked before it is stored: every quote against its record letter for letter, every figure against those sums, every amount and percent of the narrative against the records. A media screening summary whose findings carry quotes and identifying details is checked the same way, against the articles and the subject's record, and an article is not taken as about the subject on the name alone. A draft saved without them is stored as before. A monitoring alert comes back with its risk score, its `priority` (high, medium or low) and, read in full, `priority_rule`: the bank's written rule that gives the priority from the score and says what each priority means for handling. Simulated alerts carry a priority by the same rule. The reconciliation system lets an agent read and search the ledger and statement entries behind a break (`get_ledger_entry`, `get_statement_entry`, `search_ledger_entries`, `search_statement_entries`), so it can show what it searched for. It also gives a break as the run raised it, with no candidate and no matcher's reason (`read_reconciliation_break`), and works out the sum of the entries a reader names against a break, with the difference left (`work_out_entry_sums`). The fraud system gives a case as it was raised, with no reason for flagging and no amount at risk (`read_fraud_case`), a customer's fraud cases with their notes and decisions (`list_customer_fraud_cases`) and the devices seen on the customer's profile (`list_customer_devices`), and works out the figures of named payments of a case: their total with its working, the time between them, the card's nearest other payments and the minutes between security events (`work_out_fraud_case_figures`). The collections system gives a call as it was recorded, with no arrears and no review (`read_collections_call`), the loan and its arrears at the call (`get_call_arrears`), every call to a customer with its transcript (`list_customer_calls`) and the promises to pay a customer made (`list_promises_to_pay`), and works out the figures a review turns on: the hours of the call, the sum of the instalments behind, the days to each earlier call and to the date due of each promise, and what open promises cover of the amount overdue (`work_out_call_figures`). The six newest systems add these drafts: an incident assessment, a post-incident review, legacy documentation, a converted program, a batch result, a meeting brief, finance commentary and a research report. The funds system gives a contribution batch with its covering note, or a transfer form as its scan was read, with nothing worked out by the scheme's rules and no member named for a form (`get_funds_case`), finds members by name, former name or date of birth (`list_scheme_members`), works out the checks of a batch or a form: the rules of each row, the employer in the register, a period already posted, the control total, the funds a form names and the days from signing to receipt (`get_funds_case_checks`), and saves the check of a batch or a form as a draft, in which a row can be held for a person and is then not posted (`save_funds_case_check`). The core system works out the fees on an account over a period, by kind and by month, with the refunds of fees and what was paid in each month from others and from the customer's own accounts (`work_out_account_fees`), and says whether the passages a reply means to cite are in the bank's product and policy documents or a customer's message letter for letter (`check_cited_passages`). A draft contact note that gives its citations, fee sums or record ids is refused when one of them does not hold. The research system works out a company's growth, margins, valuation measures and its consensus against the filings, using a restated figure in place of the one first published and giving no value where a measure has no meaning, such as a price to earnings on a loss (`work_out_research_ratios`). A research report that gives the line of its figures, or quotes, is refused when a figure differs from its source or a quote is not in its filing. The research system also holds the rate decisions of the simulated central bank: a decision with its statement and press conference (`get_rate_decision`), its statement lined up sentence by sentence with the one before (`get_statement_comparison`), the treasury file of the meeting with the rate view and the positions (`get_treasury_rate_file`), and the figures of a decision: the change in basis points, the days to the next meeting, the odds the futures prices on file imply and what the move does to each position (`work_out_decision_figures`). A decision brief is saved as a draft and trades nothing (`save_decision_brief`). The itops system searches change records by service, by the services a service depends on, by a time window and by words (`list_matching_changes`), works out the minutes from each change to an incident, the minutes between two times and the rise of a measure between two samples (`work_out_incident_figures`), and works out the durations of a closed incident across midnight (`work_out_review_durations`). An assessment or a review that carries its quotes, samples, lengths and durations is checked against the records before it is saved, and refused with 422 and a sentence naming each fault when one fails. 

Three things to know about the newest systems:

- `itops` and `legacy` change nothing. There is no operation that runs a runbook step or changes a service, and none that changes the old system. An incident assessment needs an open incident and a post-incident review needs a closed one, or the call is refused with 409.
- `funds` has one change, `post_contribution_batch`. It needs a saved result and `approved_by`, posts only the rows that passed, and is refused with 409 if the saved result passes a row that breaks a rule.
- `finance` runs ONE read-only SQL statement on an in-memory SQLite database that is built at start from the seed. Anything that is not a single SELECT (or a WITH query that ends in a SELECT) is refused with 400: no insert, update, delete, drop, attach, pragma, comment or second statement. Each query runs on a private copy of the database with `query_only` on and an authorizer that allows reads only. At most 200 rows come back, and a query that runs too long is stopped. The warehouse is created in memory and never written to disk.

The `legacy` estate is separate from the core system: its customers and account numbers are its own and are not the records of `core`. Besides its tables, procedures and programs it gives the copybooks the programs take in and the recorded job runs of each program, the records a program read and what it wrote. It checks quoted lines against its source letter for letter (`run_legacy_quote_check`) and runs a converted program against test cases and the recorded job runs (`run_conversion_tests`). Both only read. The run takes place in a restricted runner: a separate process, an allowed set of Python with no import and no file, a budget of steps for each case and a time limit. It is a check of behaviour in a simulated bank, not a place to run code for use. It runs one program at a time, and the setting `BANK_CODE_RUNNER=off` switches it off: set that where people you do not know can reach the service. The `crm` holdings are not stored: they are read from `core`, `lending` and `funds` on every call, so the totals agree with those systems.

The audit tests are tied to clauses 2.2, 3.1, 6.1 and 6.2 of `banking/policy-library/MTB-POL-033`. A reader of the records can read a control test as the auditor planned it, with no kind of record and no place to look for each item (`read_control_test`), search every record of the four kinds as it was written (`search_audit_records`), and have the bank work out the dates of records against the test's period, with the days between a record's own date and each date its text gives (`work_out_audit_dates`). The evidence pack also keeps a reader's points with the words they rest on, its questions for the auditor and any words in a record aimed at an automated reader, and refuses a quote that is not in its record. Complaint dates use working days (Monday to Friday). A complaint is returned with its linked records read from the other systems: a linked card names the customer who holds it (`customer_id`) and carries its block note, and a linked payment carries its timeline and the inbound status reports held for it (`status_reports`, for example the code ACSC and the date credited). The complaints procedure gives a rule for severity: what makes a complaint low, medium or high.

The news system also serves each article as a plain web page at `/news/pages/<article id>`. It needs no key, so a link in a summary can be opened. It is not in the OpenAPI document. The `page_url` in an article carries the address.

The scenarios and their right answers are in [SCENARIOS.md](SCENARIOS.md).

### Account servicing, loan servicing and card processing

These three systems hold what a bank's servicing and processing platforms hold next to the core records. Their records are their own: they read the customers, accounts, booked entries, loans, cards and card payments of the other systems and write to none of them, except that `allocate_loan_receipt` lowers the principal outstanding of a loan. [docs/real-bank-systems-research.md](docs/real-bank-systems-research.md) describes the systems a real bank runs, what is publicly documented about them, and how the simulator compares.

- `deposits` gives an account's balances by type (`get_account_balances`): booked, which is the balance of the core system; held, the total of the active holds; the arranged overdraft; and available, which is booked less held plus the overdraft. A hold (`list_account_holds`, `get_account_hold`) sets money aside and books nothing. A standing order (`list_standing_orders`, `get_standing_order`) is built from the rent payments the core system holds, and a direct debit collection (`list_direct_debit_mandates`, `get_direct_debit_mandate`, `list_direct_debit_collections`) from the payments to the creditor it holds, so each payment made names its booked entry. `get_account_statement` gives a month with the balance after each entry, and `work_out_account_interest` the interest of a period by the tiers of the product (`list_deposit_products`, `get_deposit_product`). Both are worked out from the balance now and the booked entries of the last 90 days. `check_account_servicing` sets all of this beside the booked entries and names each difference. A refund claim on a mandate is a draft that is refused with 422 when its amount is not the bank's own sum (`save_direct_debit_refund_claim`, `list_direct_debit_refund_claims`). The changes are `release_account_hold` (refused for a legal order), `cancel_standing_order` and `cancel_direct_debit_mandate`.
- `loans` gives each loan after it is drawn (`list_serviced_loans`, `get_loan_account`): the instalments of the last 90 days with their state, paid, late, deferred or due (`get_repayment_schedule`), the repayments with interest allocated first and principal after (`list_loan_repayments`), and the arrears on any day (`get_loan_arrears`), which agree with the arrears the collections system holds on each call. `work_out_loan_settlement` gives the cost of repaying in full with its working. The arrears on record are what the nightly run wrote; `check_loan_servicing` works them out again from the instalments, the repayments and the agreed arrangements, and looks through the receipts the run allocated to no loan (`list_loan_receipts`). An arrangement proposed for a customer who is behind is a draft (`save_arrangement_draft`, `list_arrangement_drafts`). The one change is `allocate_loan_receipt`, which pays the oldest late instalment, lowers the principal outstanding in the loan record and in the customer's exposure, and writes the arrears on record again.
- `processing` gives what happens behind a card payment: the authorisation a merchant asked for and whether it was cleared, reversed, declined or left to expire (`list_card_authorisations`, `get_card_authorisation`), and the chargeback the bank raises with the card scheme for a disputed payment (`list_chargebacks`, `get_chargeback`). The scheme rules CB-1 to CB-5 (`get_chargeback_rules`) set 120 days to raise a chargeback, 21 days for the merchant to answer and 14 days for the bank to answer a representment, and the bank works each date out. `get_chargeback` also sets the amount authorised beside the amount cleared and lists the credits from the merchant that reached the account. `check_card_processing` names an authorisation cleared twice, an expired authorisation whose hold is still active, and a time limit that has passed. An assessment of the merchant's evidence is a draft (`save_chargeback_assessment`, `list_chargeback_assessments`). The changes are `raise_chargeback` for an open dispute of the cards system, `decide_chargeback_response` and `close_unanswered_chargeback`.

An authorisation of `processing` names its hold in `deposits`, and a chargeback names its dispute in `cards` where there is one. The scheme and its rules are simulated and are no real card scheme's rules.

### General ledger

`ledger` is the bank's general ledger at the level of a posting. It stands behind the records of two product systems: every booked entry of the core system, which account servicing reads, and every event of a loan (a loan drawn, a repayment, a receipt no loan was found for) becomes debits and credits on the ledger's accounts by a written rule. It reads those records and changes none of them. Its own records are the journals and the drafts of journals.

- The chart has eleven accounts (`list_ledger_accounts`, `get_ledger_account`, `list_account_postings`). Two are control accounts: 2100 Customer deposits, which must equal the sum of the customer balances, and 1400 Loans to customers, which must equal the principal outstanding of the loans. 2300 Loan receipts in suspense must equal the receipts that wait for a loan, and 2200 Loan repayments in clearing must be nil at the close of a day. None of the four takes a journal entered by a person.
- A run posts one journal each night for each product system, day and currency (`list_journals`, `get_journal`), by the seventeen posting rules PR-01 to PR-17 (`get_posting_rules`). A batch is what the run takes in for one day (`list_interface_batches`, `get_interface_batch`), and its state is worked out from the records as they are now: `posted`, `not_posted`, `posted_twice` or `differs`. The ledger holds the 89 days up to the day before the bank date, which are the days the core system holds entries for, and each account has a balance brought forward from the day before the first.
- `get_trial_balance` gives every account with its balance brought forward, its debits, its credits and its balance, by currency, on any day held: the debit balances equal the credit balances. `get_control_report` sets each control, suspense and clearing account beside the records it stands for at the close of the last day posted, with the difference, the day it began and what explains it. `list_suspense_items` gives the receipts in suspense with their age against the limit of 7 days. `list_accounting_periods` gives the months: a month is closed on the 5th of the month after.
- `check_general_ledger` works every batch out again from the entries and names each difference: a batch no journal carries, a batch in the ledger twice, a journal that no longer agrees with the entries of its day, a journal entered by a person on a control account, a receipt in suspense past the limit, and a difference on a control account that none of these explains. Each finding says which accounts are too high or too low, and by how much.
- A journal entered by a person is a draft first (`save_journal_draft`, `list_journal_drafts`). It is refused with 422 and the figures when its debits and credits differ, when a line names an account that takes no journal by hand, or when its date is in a closed period. The changes are `post_journal_draft`, which needs a second person; `reverse_journal`, which posts the opposite journal dated the bank date and is refused with 409 for the only journal that carries a batch; and `post_interface_batch`, which posts a batch no journal carries and is refused with 409 when one does.

The ledger and the finance warehouse are two views at two scales. The warehouse (`finance`) holds monthly totals of a whole bank by cost centre, in millions. The ledger holds the postings behind the 39 accounts and 8 loans this simulator has records for, so its totals are those of the records and do not add up to the warehouse's figures. A question on the month's results goes to the warehouse, and a question on why a control account differs from the records goes to the ledger. The account codes 4100 Interest income on loans and 4200 Fee income mean the same in both. The ledger entries of the reconciliation system (`recon`) are the lines its run sets beside bank statements: they are that system's own records and are not journals of this ledger.

## The regulator's public website (simulated)

The "Meridia Financial Conduct Authority (simulated)" is not one of the bank's systems. It stands for a regulator's public website, so it needs no key and has no MCP address and no OpenAPI document. It starts with six publications dated over the last 60 days.

| Address | What it gives |
|---|---|
| `/regulator/feed.xml` | An RSS 2.0 feed, newest first: title, link, pubDate, guid, description. |
| `/regulator/publications.json` | The same list as JSON. |
| `/regulator/publications/<id>` | One publication as a web page, with the full text in numbered paragraphs. |

Publication ids look like `MFCA-2026-045`. They are written to be compared with the policy library in `banking/policy-library`; the right verdicts are in [SCENARIOS.md](SCENARIOS.md). `POST /admin/simulate/regulator-publication` adds one more. The audit system serves the same publications to an agent as published, with no summary and no label of whom a publication binds (`list_regulator_publications`), and the policy library word for word, by clause (`search_policy_library`, `get_policy`).

The audit system also holds the bank's suppliers and their assessments against the standard MTB-STD-041. A supplier assessment, `TPA-3001` to `TPA-3010`, names the supplier and the planned start of its service and lists the documents the supplier sent: its answers to the bank's questionnaire, an independent assurance report or a certificate, a business continuity test summary, a contract extract, an exit plan, a financial summary. Each is written as the real document would be, with its period, scope, opinion, clauses or expiry. The reads give the assessment as raised (`get_supplier_assessment`), the supplier with its tier (`get_supplier`), the list of documents (`list_supplier_evidence`, whole with `with_text=true`), one document with its words (`get_supplier_document`) and the requirements of MTB-STD-041 that apply to the tier, from the policy library (`get_supplier_requirements`). `work_out_supplier_dates` works out each date the documents record against the bank date and the planned start: days, whole months, within the last 12 months, expired, signed before the start. `save_supplier_assessment` saves a draft for the third-party risk officer. No operation approves, rejects or contacts a supplier. The right finding of each requirement is in [SCENARIOS.md](SCENARIOS.md).

## Regulator test feeds

Two simulated RSS 2.0 feeds stand in for the FCA news feed and the ECB press feed, so that a scheduled monitoring workflow (`banking/agents/regulatory-monitoring`) can be tested on demand: a first run, nothing new, a feed that gained a publication, a feed that cannot be read. They are not one of the bank's systems and not a regulator. They need no key and have no MCP address and no OpenAPI document. Each channel title says it is a test copy, and every item is simulated.

The `fca` feed has one element per line, like the live FCA feed. The `ecb` feed has all its items on one long line, like the live ECB feed. Each starts with eight items dated up to the bank date, newest first.

| Address | What it gives |
|---|---|
| `/feeds/<series>/fca.xml` and `/feeds/<series>/ecb.xml` | The two feeds of one series. A series is any token of 1 to 40 small letters, digits and hyphens. A new series starts at the starting items, so each tester or test round can have its own. |
| `/feeds/fca.xml` and `/feeds/ecb.xml` | The series `default`. |

These three admin calls need the key, like the other admin routes:

- `POST /admin/feeds/<series>/<feed>/publish` adds one simulated item at the top of that feed and answers with its title, date and link. Titles come from a fixed list, and each new item is dated one day after the one before, starting the day after the bank date.
- `POST /admin/feeds/<series>/<feed>/unreadable?on=true` makes that feed answer 503 with a short plain-text body. `on=false` brings back the same document.
- `GET /admin/feeds/<series>` gives, for each feed, the number of items, their titles, dates and links, and whether it is unreadable.

`POST /admin/reset/feeds` puts every series back. So does `POST /admin/reset`.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key, because `BANK_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/core/customers?name=Marrowick
curl -H "Authorization: Bearer <key>" http://localhost:8080/aml/alerts?status=open
```

For play on your own laptop only, `BANK_AUTH=off` turns the key check off. The landing page then shows a warning.

With Docker:

```
docker build -t meridian-demo-bank .
docker run --rm -p 8080:8080 -e BANK_API_KEY=choose-a-key meridian-demo-bank
```

Behind a prefix (the application gateway removes the prefix before the request arrives, links keep it):

```
cd demo-bank && pip install -r requirements.txt && uvicorn main:app --host 0.0.0.0 --port 8080 --root-path /apps/demo-bank
```

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file, `tests/test_agent_folders.py`, checks every agent folder in `../banking/agents` against the bank: each operation an agent names must exist in a system it lists, each operation that writes must be listed under the agent's `changes`, and each `tests.yaml` must be readable, with a known state and something expected for every test.

Behind a gateway, absolute addresses (landing page, news `page_url`, the regulator's feed) use the scheme in `X-Forwarded-Proto` when it is present, otherwise the request's own scheme.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages, the OpenAPI documents, the news article pages (`/news/pages/<id>`) the regulator's website (`/regulator/...`) and the regulator test feeds (`/feeds/...`). Each OpenAPI document declares the header key as its security scheme.

## Environment variables

| Variable | Meaning |
|---|---|
| `BANK_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `BANK_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `BANK_TODAY` | The bank date, `YYYY-MM-DD`. Default is today. Dates in the data are relative to it. With the same bank date the data is identical on every start. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-bank-state`. |
| `BANK_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `BANK_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address, never to one inside the cluster or on a private network; on a laptop it sends anywhere. A redirect is never followed. |
| `BANK_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the bank prints. Set it to `https` when the bank sits behind a gateway that ends the secure connection early, and the landing page shows `http://` addresses. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. It never writes inside its own folder, so a read-only root filesystem is fine. State lives in memory. Subscriptions added through the API live in memory only and are never written to the state file, because they hold a secret.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start.
- `POST /admin/reset/<system>` puts back only what that one system has changed since the start or the last full reset: the records its operations wrote and the items made to arrive for it. The rest of the bank stays as it is, so several people can test different agents against one bank without wiping each other's records. The answer lists what was put back.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET /admin/events` shows what was sent and the outcome.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (`screening-alert`, `payment-repair`, `payment-investigation`, `loan-application`, `fraud-case`, `reconciliation-break`, `regulator-publication`, `onboarding-application`, `kyc-review`, `complaint`, `collections-call`, `incident`, `contribution-batch`, `client-meeting`, `monitoring-alert`, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/<kind>` creates one new item from a pool of four templates per kind, rotating. The new kinds make a fraud case in the fraud system, a break in the recon system, a publication on the regulator's website, an application or a periodic review in the onboarding system, a complaint in the complaints system and a call in the collections system. The three newest kinds make an incident in the itops system, a contribution batch in the funds system and a client meeting for tomorrow in the crm system. The kind `monitoring-alert` makes an alert, with its transactions, in the aml system.

For each matching subscription the service POSTs `{"message": "...", "event_type": "...", "item_id": "...", "system": "...", "demo_data": true}` with the secret header and a 10 second timeout. A failed delivery never fails the caller. The outcome is recorded in the events log. The message is plain sentences that say what arrived, its id and which system holds it.

## Marking a run

- Every operation says what it does to the data. In each system's OpenAPI document an operation carries `x-effect`: `read`, `draft` or `change`. A `GET` reads. Any other operation says which it is in the last words of its summary: `(reads only)`, `(draft)` or `(change)`. The MCP tool list says the same in the protocol's hints: `readOnlyHint` is true for a read, a draft has `destructiveHint` false because it only adds a draft, and a change has `destructiveHint` true. So a client can hold a change for a person, and a tester can tell a run that only drafted from a run that changed a record.
- `GET /admin/changes` lists every record that differs from the starting data: for each record set, the records added, removed and changed, and for a changed record the fields that differ. `?values=true` adds what each field held and holds. Read it after a run to mark the run by the records and not by the reply, and to see that nothing else changed.

- An address can list fewer tools. Add `?effects=` with one or more of `read`, `draft` and `change` to a system's OpenAPI document or MCP address: `/<system>/openapi.json?effects=read,draft` and `/<system>/mcp?effects=read,draft` list only the operations that read or save a draft. Give a drafting agent that address and it has no change tool to call. Through MCP, a call to a tool the address does not list is refused. The key still opens every operation through the API, so this narrows what an agent is shown, not what the key allows.
- `GET /admin/calls` lists every operation called since the start or the last full reset, through the API or through MCP: the system, the operation, its effect, the door, the answer's status and what came of it (`answered`, `applied`, `not applied` or `refused`). A call the MCP door refused before the operation ran is listed with the reason. `?system=<system>` lists one system. So "was this tool called" is answered by the company, not by the agent's own log. The newest 5,000 calls are kept.
- `POST /admin/mark` sets a point to compare from. After it, `GET /admin/changes?since=mark` lists only what changed since the mark, and `GET /admin/calls?since=mark` only the calls made since. Set the mark after your own set-up, such as an arrival, so the changes show only what the agent did. A full reset clears the mark.
- An argument an operation does not have is refused, on both doors, and nothing is read, saved or changed: a query argument or a body field through the API (status 422), an argument through MCP. The answer names the argument the guess most likely meant and lists the arguments the operation takes. Dropped, a guessed name did harm without a word: an optional date sent under another name saved a draft with no date. An empty `arguments` object, which some platforms wrap around every call, is let through.

## Connecting an agent directly

Open `/connect` on the running service; the landing page links to it. Pick the systems and what the agent may do, and the page writes, with the service's own address filled in: a line that checks the address and the key, the servers as a `.mcp.json` project file for an MCP client, the plain facts for any other client, and the three calls that mark a run and show what the agent did. The key is never shown: the file and the lines carry `YOUR_KEY`. The page offers the read-and-draft address first, so an agent joined from it cannot change anything until the full address is picked.

Each tool definition is standard JSON Schema. The OpenAPI document is version 3.0, which writes "more than" its own way (`"exclusiveMinimum": true`), and a model provider refuses a tool list written like that. So the MCP tool list writes the same limit the standard way, and `tests/test_tool_definitions_are_standard.py` checks every tool.

## Connecting it to a platform

The same steps with screenshots: [docs/install-on-katonic.md](docs/install-on-katonic.md)

1. Deploy it. In App Studio, start a new app from this repository, branch `main`, with the main file `demo-bank/main.py`. The platform finds the framework by itself, installs `requirements.txt` from that folder and starts the service under the app's own address. Set the health check path to `/health`.
2. Choose the app's access. Every access level except Public puts a person's sign-in page in front of the app, and the platform's own services cannot pass it. So the app is set to Public, and the service's own key protects it: set `BANK_API_KEY` as a secret setting. On a cluster that the internet can reach, the service is then reachable from outside with that key.
3. Import a system as tools. In Control Room, Tools, Import OpenAPI, import from the URL of one system's document, for example `<the app's address>/cards/openapi.json`. Choose the API key sign-in with the header `X-API-Key`, and an access group. Each operation becomes a tool. Import one system at a time, so that an agent gets only the tools of the systems it needs.
4. Attach the tools to an agent in Studio and ask it something. A call to a tool reaches the service and comes back with `"demo_data": true`.

Registering a system's MCP address with the platform is not covered here: use the OpenAPI import. The service itself answers MCP requests correctly.

## Notes for people who build on it

- All names, places, bank codes, identifiers and country codes are simulated. Countries use codes that no real country has (`XM` is Meridia, the bank's home). The watchlist is the "Meridia Consolidated Demonstration List (simulated)".
- Account numbers are IBAN-shaped with correct check digits, except where a scenario needs a wrong one. Card numbers appear only masked.
- If the `fastapi-offline` package is not installed, the docs pages are switched off. The OpenAPI documents are still served.
