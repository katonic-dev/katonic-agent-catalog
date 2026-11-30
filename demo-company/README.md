# Tarnwell Group (invented)

Tarnwell Group is invented, and so is every employee, candidate, vendor, customer, invoice, journal and record in this service. Nothing here describes a real company, bank, tax authority or person.

This is one small service that plays the systems of a company's finance and HR departments, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the invented utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: invented`.

Licence: Apache-2.0.

**Status: work in progress.** The systems are built group by group, with the [finance and HR packs](../finance/README.md): each system's row below appears once its group is built. The design is [finance/spec](../finance/spec/00-company-and-rules.md).

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed register both packs read: the three entities, 15 departments with 30 cost centres, the grades G1 to G7, 60 employees (EMP-3001 to EMP-3060) with their positions, entity, grade, manager, start date and the approval limits each holds, 40 vendors (VEN-501 to VEN-540) with country, email domain, terms and the non-PO list, 20 customers (CUS-601 to CUS-620), the invented banks and countries, and the approval matrix AL-1 to AL-9 | 8 |
| payables | `/payables` | Purchase orders, goods receipts, vendor invoices and credit notes with delivery notes and AP-1 to AP-9; vendor bank details (last four digits only) and bank change requests with callbacks and VB-1 to VB-9; expense claims with receipts, company card lines and the expense policy EX-1 to EX-8; payment runs with the treasury's cash records and RN-1 to RN-7 | 24 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

Where a public standard has words for the records, the systems use them: the words of double-entry bookkeeping and the open e-invoicing vocabularies for finance, and the words of the HR Open Standards for people. The company is not an implementation of any of them and claims no conformance.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `COMPANY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- The register (entities, cost centres, departments, positions, employees, vendors, customers, the approval matrix) is fixed: every other system reads it and none changes it.

### Registry

- The register is fixed: no operation writes. Later groups add employees by appending rows to `EMPLOYEE_ROWS` (or a list of their own added to `EMPLOYEE_PARTS`) in `seed_registry.py`, each with a written start date that the service moves with the company date; vendors from VEN-550 go in `VENDOR_PARTS` the same way.
- The limits an employee holds are worked out from the grade (AL-1 to AL-5), the position (AL-6 POS-2001, AL-7 POS-2002, AL-8 POS-2060) and the department (AL-9: grade G5 or above in DEP-11, the finance controller, the chief financial officer). A new employee row needs no limits of its own.
- `approver_limit(d, employee_id, kind, on)` gives the highest limit an employee holds for a kind of approval (purchase orders, expense claims, requisitions, offers, payments, manual journals) on a date, and `covers(limit, amount)` whether it covers an amount; an amount equal to the limit is within it, and an employee holds nothing before the start date. `get_approval_matrix` gives the same through the service.
- The head of each department is the manager of its two cost centres (`manager_id`), the person who approves an invoice with no purchase order within their limit.

### Payables

- Four reads give a whole case each: `get_invoice_match`, `get_bank_change_check`, `get_expense_claim_review` and `get_payment_run_review` (by date: 2026-12-01, 1 Dec 2026 or PR-2026-12-01; empty, today or a hyphen is the company date, and the answer names the date read). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_invoice_match`, `save_bank_change_check`, `save_expense_claim_review`, `save_payment_run_review`). There is no change operation: nothing approves, posts, pays, changes a bank detail or releases a run.
- Account numbers are held in full and every read gives only `account_ending`, the last four digits.
- An invoice with the same vendor invoice number as the one read is left out of the quantity already invoiced on the PO line and named under AP-5, so a duplicate entry does not also show as an over-invoiced quantity.
- Working days (VB-4) leave out Saturdays, Sundays and the holidays of Meridia and run forward from the company date.
- A date filter on a list (invoice date, date received, date submitted) is left out for every date; today or a hyphen is the company date.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `COMPANY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/payables/invoices/INV-7301
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/employees/EMP-3001
```

For play on your own laptop only, `COMPANY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../finance/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `COMPANY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `COMPANY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `COMPANY_TODAY` | The company date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-company-state`. |
| `COMPANY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `COMPANY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `COMPANY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/bank-change-request` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "bank-change-request", "item_id": "...", "system": "payables", "demo_data": true}`.
- `POST /admin/simulate/expense-claim` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "expense-claim", "item_id": "...", "system": "payables", "demo_data": true}`.
- `POST /admin/simulate/vendor-invoice` makes one new item arrive in the payables system and tells every subscriber: `{"message": "...", "event_type": "vendor-invoice", "item_id": "...", "system": "payables", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the invented bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-company/main.py` and the settings `COMPANY_API_KEY` and `COMPANY_TODAY`. [The build plan](../finance/BUILD-PLAN.md) says how the agents are then built and tested.
