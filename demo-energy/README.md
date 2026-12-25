# Varrowby Energy (simulated)

Varrowby Energy is simulated, and so is every person, permit, asset, change, well, partner, billing, cargo, contractor, incident, service station and record in this service. Nothing here describes a real company, a real field, a real regulator or a real person.

This is one small service that plays the systems of an oil, gas and energy company, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real company keeps separate systems.

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: simulated`.

The agents of [the energy pack](../energy/README.md) are built against these systems. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| operations | `/operations` | The people of the Tolland Alpha installation with their competencies; permits to work with their isolations, gas tests and work windows, and the control of work rules CW-1 to CW-6; changes with their reviews, approvals and documents, and the change procedure MC-1 to MC-6; the registers of overrides and inhibits on safety systems (SBR-1 to SBR-5); the shift logs with their alarms, production and events (SHR-1 to SHR-5); the decision rules AR-1 to AR-9 with who holds each authority | 27 |
| integrity | `/integrity` | The wells and equipment with their integrity programme, inspection and test records and deferrals, and the programme rules IP-1 to IP-4; the planned shutdowns with their work lists and the scope rules SS-1 to SS-4; the maintenance work orders on safety-critical elements with the weekly backlog reports (BKL-1 to BKL-4) and the deferral requests (MDR-1 to MDR-5); the annulus pressure surveys (ANP-1 to ANP-4); the inline inspection runs with their anomalies (PIA-1 to PIA-4); the equipment failures with their records and the failure mode library (EFC-1 to EFC-3); the decision rules AR-1 to AR-3 and AR-10 with who holds each authority | 36 |
| hydrocarbons | `/hydrocarbons` | The Tolland Deep partners; the closed monthly allocations with the fiscal meter and well tests (HA-1 to HA-4); the joint interest billings of the Harl North venture with the operating agreement and approved budgets (JV-1 to JV-4); the monthly flaring, venting and fuel records (ER-1 to ER-5); the cargo nominations with entitlements, the lifting schedule, vessels and the cargoes accepted (LN-1 to LN-5); the daily well production reports (DPV-1 to DPV-4) and well tests (WTV-1 to WTV-5); the monthly production losses with cause codes (PDR-1 to PDR-4); the well intervention screens (WIR-1 to WIR-4); the field licence and monthly returns (FPR-1 to FPR-4); the fiscal meter reviews with provings and calibrations (FMV-1 to FMV-5); the decision rules AR-1 to AR-3 and AR-11 to AR-14 with who holds each authority | 47 |
| hse | `/hse` | Contractors' prequalification submissions and the requirements PQ-1 to PQ-6; incidents with their report entries, statements, actions, notifications and saved notices to the regulator, and the investigation rules IS-1 to IS-5; the safety procedures SP-1 to SP-24; the release records with the process safety event rules PST-1 to PST-5; the methane leak detection surveys (MLR-1 to MLR-4); the produced water discharge records (PWD-1 to PWD-4); the decision rules AR-1 to AR-3 and AR-15 with who holds each authority | 26 |
| retail | `/retail` | The service stations; their weekly wet stock reconciliations with dips, deliveries and pump sales; the depot's dispatch notes; the wet stock rules WS-1 to WS-4; the tank stock positions with booked deliveries (FRP-1 to FRP-4); the price checks of each approved price file (PPR-1 to PPR-4); the decision rules AR-1 to AR-3 and AR-16 with who holds each authority | 18 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

## Things to know

- The company has a pinned date and no clock. Every date and time in the data is built from `ENERGY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums. Each check is one read, `get_<check>_case`, that gives the record as held and, under `added_by_the_company`, one measure per rule with a standing in the words of the marks, a sentence with every figure, a source, the facts, a headline and `proposal_the_rules_give`.
- A value exactly on a limit meets it, and the sentence says so: a certificate that expires on the day of the review, an allocation difference of exactly 1.00%, a billing line exactly equal to what is left of its budget, flaring exactly on the consent, statements exactly 15 minutes apart, a nomination exactly equal to the entitlement available, a tank exactly 0.5% of the week's sales.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and `list_<check>s` lists the drafts. A draft changes nothing else.
- Fourteen operations are changes, each made in the name of a member of staff given by id. An area authority authorises, closes or withdraws a permit (`authorise_permit`, `close_permit`), verifies an isolation (`verify_isolation`) and removes or renews an override (`decide_override`). The reviews and approvals of a change are recorded and the change is approved or rejected (`record_change_step`, `decide_change`). A maintenance deferral is granted or refused (`decide_deferral_request`), a cargo nomination accepted or rejected (`decide_nomination`), a billing approved for payment or queried (`decide_billing`), a well test accepted or rejected (`decide_well_test`), a production return filed (`file_production_return`), a notice sent to the regulator (`send_regulator_notice`), a fuel order placed (`place_fuel_order`) and a booked delivery reduced (`change_booked_delivery`). No agent of the pack is given one.
- A change is refused with 409, the reason and the rule, and nothing is changed, when the person does not hold the authority, the record is decided already, the saved draft it rests on does not agree with the rules, or a rule forbids it. Each system gives its decision rules and who holds each authority with `get_<system>_authority_rules`. [Changes made by named staff](SCENARIOS.md#changes-made-by-named-staff) lists every change with its rules and cases, and the work where a decision on one record changes the right answer for another.
- The company pays no bill, declares nothing safe, closes no investigation and completes no work order: it holds no operation for these.
- Arrivals: `permit-requested` (PTW-4170 onward), `change-raised` (MOC-3170 onward), `incident-reported` (IR-9170 onward), `release-reported` (IR-9180 onward), `nomination-received` (NOM-5570 onward), `billing-received` (JIB-5170 onward) and `well-test-recorded` (WTR-1270 onward), each from two rotating templates, through `POST /admin/simulate/<kind>`.
- The safety procedures are also written as documents in [`energy/library/procedures`](../energy/library/procedures/README.md) by `tools/make_procedure_documents.py`, and a test keeps them in step with the data.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

Tests: `pip install -r requirements-dev.txt` then `pytest`.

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
