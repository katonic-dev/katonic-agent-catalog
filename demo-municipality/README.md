# Port Ilvane Municipality (invented)

Port Ilvane Municipality is invented, and so is every resident, business, premises, application, licence, inspection, request, grant, tender and record in this service. Nothing here describes a real authority, a real law or a real person.

This is one small service that plays the systems of a city authority, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the invented utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: invented`.

Licence: Apache-2.0.

**Status: work in progress.** The systems are built group by group, with the [government pack](../government/README.md): each system's row below appears once its group is built. The design is [government/spec](../government/spec/00-authority-and-rules.md).

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
| registry | `/registry` | The fixed city register: 25 premises with district, zone, heritage flag, adjoining premises and heritage consents; 23 businesses with owner, beneficial owners and history; 30 residents with the registry's vulnerability flag and its reason; six staff; money owed to the authority with the days past due worked out | 9 |
| licensing | `/licensing` | Business licence applications with their documents and the licence rules LR-1 to LR-9; building permit applications with the drawings' figures, the zone limits and the building rules BR-1 to BR-9; inspection reports with their findings, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6; licences with their conditions, expiry and renewal, and the renewal rules RN-1 to RN-7 | 22 |

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

Where a public standard has words for the records, the systems use them: Open311 GeoReport v2 for service requests, the Open Contracting Data Standard for tenders, bids, awards and contracts, and 360Giving for grants. The authority is not an implementation of any of them and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The authority has a pinned date and no clock. Every date and time in the data is built from `MUNICIPALITY_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- The register (premises, businesses, residents, staff, money owed) is fixed: every other system reads it and none changes it. A vulnerability flag on a resident is a record of the register, never a judgement.

### Registry

- The register is fixed and every other system reads it; no operation changes it. Every registry operation reads.
- Money owed comes with its standing on the authority date (paid; unpaid, not past due; unpaid past due) and the days past its due date. A debt due on the authority date is not past its due date.
- The vulnerability flag and its reason are records of the registry, never a judgement.
- A later part adds records by adding to the list its kind's function returns in `seed_registry.py` (`premises_records`, `resident_records`, `business_records`, `interest_declaration_records`, ...).

### Licensing: licence applications

- `get_licence_application_check`, `get_building_permit_review`, `get_inspection_report_review` and `list_licences_for_renewal` (with `get_licence_renewal` for one licence) each give one whole case in one call; what the system worked out sits under `added_by_the_authority`.
- A value exactly on a limit meets it: a document expiring on the day of the check is in date; a debt due on the day of the check is not past due; a revocation or inspection on the same date 24 or 12 months before counts; a building figure on the zone limit meets it; a reading on the limit meets the item; a grace period ending on the day of the check has not lapsed.
- Working days (comment periods, re-inspections, grace periods) pass over Saturdays, Sundays and the holidays of Meridia; Charter Day, 16 Nov 2026, falls inside several counts.
- Where two records disagree (a floor area, a height, a reading, a holder), each figure stands with the record that gives it and neither is chosen.
- Every save is a draft for a named official with earlier versions kept: nothing grants, refuses or revokes a licence, issues a permit, serves a notice, books a visit, renews a licence or records a lapse.
- Arrivals: `licence-application` (LAP-5151 onwards) and `building-permit-application` (BPA-5351 onwards), each from three rotating templates.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `MUNICIPALITY_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/licensing/licence-applications/LAP-5101
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/premises/PRM-1104
```

For play on your own laptop only, `MUNICIPALITY_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../government/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `MUNICIPALITY_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `MUNICIPALITY_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `MUNICIPALITY_TODAY` | The authority date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-municipality-state`. |
| `MUNICIPALITY_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `MUNICIPALITY_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `MUNICIPALITY_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
- `POST /admin/simulate/building-permit-application` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "building-permit-application", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `POST /admin/simulate/licence-application` makes one new item arrive in the licensing system and tells every subscriber: `{"message": "...", "event_type": "licence-application", "item_id": "...", "system": "licensing", "demo_data": true}`.
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the invented bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-municipality/main.py` and the settings `MUNICIPALITY_API_KEY` and `MUNICIPALITY_TODAY`. [The build plan](../government/BUILD-PLAN.md) says how the agents are then built and tested.
