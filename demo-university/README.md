# Corrowdale University (simulated)

Corrowdale University is simulated, and so is every student, member of staff, application, award, timetable, fee account, grant, concern and record in this service. Nothing here describes a real university, a real funder, a real student or a real person.

This is one small service that plays the systems of a university in Marlow Reach, a city of the simulated country Meridia, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the simulated health organisation](../demo-health/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

Licence: Apache-2.0.

The agents of [the education pack](../education/README.md) are built against these systems.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| records | `/records` | The register every system reads: four schools, seven programmes, twelve courses, the staff with their role and the twenty-six students; attendance by month with the attendance rules AR-1 to AR-5; the assessments with their deadlines and the extension requests with the extension rules EX-1 to EX-6; academic integrity cases with the procedure's steps AI-1 to AI-7; course evaluations with the evaluation policy CE-1 to CE-5, their responses and comments, and the comment themes ET-1 to ET-6; the graduation applications with the graduation requirements GRQ-1 to GRQ-4; the module registration requests with the registration rules MRR-1 to MRR-3; the exam boards with the readiness rules EBR-1 to EBR-4; the sponsored students' reporting reviews with the reporting rules SPD-1 to SPD-4; the interruption requests with the interruption rules ISR-1 to ISR-5; the annual monitoring reviews with the monitoring rules PMR-1 to PMR-6; the outcome reports with the outcome rules OTH-1 to OTH-5; the return checks with the validation rules DVR-1 to DVR-5; the advising appointments with the brief rules ADB-1 to ADB-5; the library index of research papers LIB-8101 to LIB-8210, each with its abstract where the library holds one and the papers it cites; and the decision rules RDR-1 to RDR-8 | 68 |
| admissions | `/admissions` | The entry requirements ER-1 to ER-7, the table of qualifications, each programme's entry figures, the intake's closing and start dates, and the applications with their results, documents and English test scores; the scholarship awards AWD-61 to AWD-63 with the criteria SC-1 to SC-7 and the scholarship applications; the transfer credit requests with the articulation table and the rules TCE-1 to TCE-6; the conditional offers with the condition rules OCR-1 to OCR-4; the applicant enquiries with the topics AET-1 to AET-4; the transcript uploads with the grade entry rules TGR-1 to TGR-3; and the decision rules ADR-1 to ADR-5 | 28 |
| timetabling | `/timetabling` | The rooms with their capacity, the student groups with their size, the timetabling rules TT-1 to TT-6 and each school's draft timetable for the spring term with its events; the workload model WM-1 to WM-4 and each team's draft workload allocation for the year; the draft exam timetables with the exam timetabling rules ECR-1 to ECR-4; the exam adjustments and adjustment lists with the exam adjustment rules EAR-1 to EAR-4; and the decision rules TDR-1 to TDR-7 | 20 |
| finance | `/finance` | The fee schedule and the fee rules FE-1 to FE-6; each student's fee account for the year with the charges, credits, awards notified, payments posted, bank lines and balance, and the entries that make up the balance; the research grants with the grant rules GB-1 to GB-6, their budgets by heading and the transactions charged; the finance enquiries with the topics FET-1 to FET-4; the grant proposals with the staff rates and the costing rules RPR-1 to RPR-4; the withdrawals with the withdrawal fee rules WFR-1 to WFR-3; and the decision rules FDR-1 to FDR-6 | 27 |
| welfare | `/welfare` | The safeguarding procedure SP-1 to SP-6 and each safeguarding concern as recorded, without the account; the student handbook's twenty numbered sections HB-1 to HB-20 | 6 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

[SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The university has a pinned date and no clock. Every date and time in the data is built from `UNI_TODAY`, and so are the month, the term and the academic year of a record; the student handbook and the entry years of the outcome reports read the same on any date. The right answers are written for `2026-11-30`.
- The system does the sums: ages, percentages, hours, days, working days, amounts and differences are returned as figures, each with a sentence where a rule turns on it.
- Each agent reads one whole case in one read. What the system worked out sits under `added_by_the_university`: the facts the reply opens with, and one measure for each rule or item with a standing in the words of the agent's marks, a sentence and a source.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else.
- What a person decides is a change, made in the name of a member of staff given by staff id: an extension, a module registration, a report to the immigration authority and a changed mark; a conditional offer and transfer credit; the move of a timetable event, the publication of a timetable and the booking of an exam; a payment, a credit and a reversal on a fee account, a reply to a finance enquiry and the settlement of a withdrawal. The register gives the person's role, and the decision rules of the system (RDR, ADR, TDR and FDR) say who decides and what stops a change. A refusal by a rule gives the reason and ends by saying that nothing was done; a missing field or an id the system does not hold answers in the general form, with `applied` false. A refusal of either kind changes nothing.
- No agent of the pack holds a change: an agent saves a draft at most, and the member of staff decides. No operation admits an applicant, awards a scholarship, penalises a student, assesses a safeguarding concern or pays money out.
- The register (schools, programmes, courses, staff, students) is fixed: every other system reads it and none changes it.

### Student records

- The register (schools, programmes, courses, staff, students) is fixed: every other system reads it and none changes it. An age is in whole years on the university date, and a birthday on that date gives the new age.
- `get_student` gives one student with the age, the programme and the personal tutor by name; `list_students`, `list_staff`, `get_staff_member` and `list_programmes` read the rest of the register.
- `get_attendance_review` gives one month (YYYY-MM) whole with each student measured. 80.0% is not below 80% (clear) and 60.0% is not below 60% (the first threshold only); exactly a quarter of the registers missing can still be told. A part-time student is not monitored.
- `get_extension_review` gives one extension request whole with each rule measured. A request made on the deadline day is in time and exactly 7 days keeps to the most; grounds the rules do not list are rules silent.
- `decide_extension_request`, `decide_module_registration`, `record_sponsor_report` and `decide_mark_change` change the records, once each, in the name of a member of staff given by staff id; the role comes from the register and the rules RDR-1 to RDR-8 say what stops each. The first two name the saved draft they follow by its version, and a draft whose marks do not agree with the records is refused. A registration takes a place on the module, so the next request is measured against it. No agent holds any of the four.
- Arrival: `extension-evidence-received`, the medical note for EXR-5403, then a letter for EXR-5405, then further copies in turn.
- `get_integrity_case_file` gives one academic integrity case whole with each step measured. A referral on the 10th working day and a response on the last day are in time; a response period still running is outstanding. The case holds an allegation, never a finding.
- `get_course_evaluation_review` gives one module evaluation whole with each rule of the policy measured, the themes and the comments that may be summarised. Exactly 5 responses are reported and a rate of exactly 20% is reported as it stands; a comment that names a person is not shown and goes to the quality officer by id.
- `get_citing_works` gives one paper of the library index with every work the index records as citing it, each with its abstract as the library holds it, null where it holds none. `search_library_index` lists entries without their abstracts. The index is the library's own and nothing reads the web. `work_out_citation_counts` counts the citing works by year and by the groups a reader gives; a work without an abstract can only be counted as not read.

### Admissions

- `get_application_check` gives one application whole with each entry requirement measured under `added_by_the_university`; `get_application` is the plain read.
- A value exactly on a limit meets it: a subject result on the minimum, an English score on the minimum, an application received on the closing date, a birthday on the start date, an average mark on the award's minimum, a household income on the threshold.
- `get_scholarship_assessment` gives one scholarship application whole with each criterion measured; the student's programme, mode and fee status come from the register.
- A qualification the table of qualifications does not list is rules silent: no points are worked out for it. A part-time student is rules silent for a full-time award.
- Every save is a draft with earlier versions kept, and changes nothing else. Nothing makes an offer, rejects an application or writes to an applicant.
- Two operations are changes, made once on a record in the name of a member of staff the register holds and given to no agent: `award_transfer_credit` by the registrar and `decide_conditional_offer` by the admissions officer. Each names the saved draft it follows by its version, and a draft whose marks do not agree with the records is refused. The rules ADR-1 to ADR-5 say what stops each.
- Arrivals: `application-received` (APP-5170 onwards) from two rotating templates; and `offer-results-received`, the results OFC-6503 waits for, then the confirmed result of OFC-6505, then new conditional offers with their results (OFC-6570 onwards).

### Timetabling and workload

- `get_timetable_clash_review` gives one draft timetable whole with each rule measured; every clash sentence names its events, and the source lists them.
- An event that starts as another ends does not clash with it, and a group exactly a room's capacity fits.
- An event without a room or a member of staff is left out of the clash checks and named under TT-5. A kind of event other than a lecture, a seminar or a laboratory class is rules silent.
- `get_workload_allocation_review` gives one draft workload allocation whole with each member measured. Exactly 90% and exactly 110% are within the range and exactly 20% research keeps to the model; a visiting fellow's contract is rules silent and hours to be confirmed cannot be told.
- Every save is a draft with earlier versions kept: it moves no event, books no room, publishes no timetable and moves no hours.
- `move_timetable_event`, `publish_timetable` and `change_exam_booking` change the records in the name of a member of staff given by staff id; the role comes from the register and the rules TDR-1 to TDR-7 say what stops each. A publication names the saved clash review it follows by its version, and one whose marks do not agree with the records is refused. A published timetable is not changed, and another timetable of the term that shares a room, a member of staff or a student group with it at an overlapping time is not published. No agent holds any of the three.
- `change_exam_booking` looks at the rooms and the student groups of every exam timetable. Where the room does not provide an approved adjustment the exams officer says how it is met another way; `get_exam_adjustment_review` still reads it not provided and ends its sentence with those words.

### Finance

- `get_fee_account_review` gives one fee account whole with each rule measured; every amount is written out in its sentence as USD with two decimal places.
- Where the account and the register disagree on the fee status, the standing is records disagree and the system does not say which is right. A change of mode partway through the year is rules silent.
- Every save is a draft with earlier versions kept, and changes nothing else.
- Five operations are changes, made in the name of a member of staff the register holds and given to no agent: `post_bank_payment`, `credit_notified_award`, `reverse_account_entry`, `send_finance_enquiry_reply` and `settle_withdrawal`. No amount is sent with any of them: the system works it out. Nothing pays money out.
- `list_fee_account_entries` gives the entries on a fee account, which add up to the balance shown. An entry is never deleted: a reversal writes an opposite one.
- Arrival: `bank-payment-received` (BNK-90101 onwards), a bank line that is not posted, on FEE-5701 and FEE-5705 in turn.
- `get_grant_budget_review` gives one research grant whole with each rule measured. Exactly 10% over a heading is within the funder's tolerance; a cost of a category the terms say nothing of is rules silent, and one with no category cannot be told.

### Student support

- `get_safeguarding_concern_review` gives one concern with each step of the procedure measured from the times and the parts of the form. Exactly 24 hours is in time. No read gives out the account, and nothing judges a risk.
- `search_student_handbook` matches any word of three letters or more and returns each matching section whole, and says so when no word sent can be searched for; `get_handbook_section` reads one by its id. HB-9 and HB-10 give different periods to appeal, on purpose.
- Every save is a draft with earlier versions kept: nothing assesses a risk, contacts anyone or changes a concern.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `UNI_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/records/students/STU-24001
curl -H "Authorization: Bearer <key>" http://localhost:8080/records/programmes
```

For play on your own laptop only, `UNI_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id is on it. `tests/test_agent_folders.py` checks every agent folder in `../education/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `UNI_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `UNI_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `UNI_TODAY` | The university date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-university-state`. |
| `UNI_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `UNI_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `UNI_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/application-received` makes one new item arrive in the admissions system and tells every subscriber: `{"message": "...", "event_type": "application-received", "item_id": "...", "system": "admissions", "demo_data": true}`.
- `POST /admin/simulate/bank-payment-received` makes one new item arrive in the finance system and tells every subscriber: `{"message": "...", "event_type": "bank-payment-received", "item_id": "...", "system": "finance", "demo_data": true}`.
- `POST /admin/simulate/extension-evidence-received` makes one new item arrive in the records system and tells every subscriber: `{"message": "...", "event_type": "extension-evidence-received", "item_id": "...", "system": "records", "demo_data": true}`.
- `POST /admin/simulate/offer-results-received` makes one new item arrive in the admissions system and tells every subscriber: `{"message": "...", "event_type": "offer-results-received", "item_id": "...", "system": "admissions", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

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

The steps are the same as for the simulated bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-university/main.py` and the settings `UNI_API_KEY` and `UNI_TODAY`. [The build guide](../education/BUILD-ON-A-CLUSTER.md) says how the agents are then built and tested.
