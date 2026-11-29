# Halverne Health (invented)

Halverne Health is invented, and so is every patient, practitioner, referral, appointment, admission, claim, bill, incident and record in this service. Nothing here describes a real hospital, a real payer, a real patient or a real person. No real code set, drug or device is named.

This is one small service that plays the systems of a hospital and clinic network, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address, the way a real authority keeps separate systems. It is built on the same skeleton as [the invented utility](../demo-utility/README.md).

Every JSON answer carries `"demo_data": true` at the top level, and every response carries the header `X-Demo-Data: invented`.

Licence: Apache-2.0.

**Status: work in progress.** {status}

## The systems

| System | Path | What it holds | Operations |
|---|---|---|---|
{rows}

Each system serves, under its path: `openapi.json` (OpenAPI 3.0.3), `docs` (a page that loads nothing from the internet), and the MCP addresses `mcp` (streamable HTTP) and `sse`. Every operation is an MCP tool with the same name and description.

The records use the resource names of the HL7 FHIR standard where they fit (Patient, Practitioner, Location, Organization, ServiceRequest, Appointment, Encounter, Coverage, Claim, ClaimResponse, AdverseEvent). The organisation is not an implementation of that standard and claims no conformance. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Things to know

- The organisation has a pinned date and no clock. Every date and time in the data is built from `HEALTH_TODAY`; the right answers are written for `2026-11-30`.
- The system does the sums: areas, percentages, setbacks, fees, working days, deadlines, thresholds and weighted scores are returned as figures, each with a sentence where a rule turns on it.
- A saved draft is not part of a record's read: the read gives only `drafts_on_file`, and a separate read lists the drafts. A draft changes nothing else. A change needs a named person and is refused with 409 when its precondition fails.
- The register (patients, practitioners, locations, organisations) is fixed: every other system reads it and none changes it. A safeguarding or vulnerability flag on a patient is a record of the register, never a judgement.

{things}

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

The first start prints a key on the terminal, because `HEALTH_API_KEY` was not set. Use it:

```
curl -H "X-API-Key: <key>" http://localhost:8080/access/referrals/REF-6101
curl -H "Authorization: Bearer <key>" http://localhost:8080/registry/patients/PAT-1101
```

For play on your own laptop only, `HEALTH_AUTH=off` turns the key check off. The landing page then shows a warning.

Tests: `pip install -r requirements-dev.txt` then `pytest`. One test file for each system proves the right answers of SCENARIOS.md against the service. `tests/test_scenarios_page.py` keeps SCENARIOS.md in step with the sections in `scenarios/` (write it again with `python tools/join_scenarios.py`) and checks that every case id of a built area file is on it. `tests/test_agent_folders.py` checks every agent folder in `../healthcare/agents` against the service. This page is written by `python tools/make_readme.py` from the notes in `scenarios/`.

## Sign-in

Data operations, the MCP addresses and the admin routes need the key, as the header `X-API-Key: <key>` or as `Authorization: Bearer <key>`. Open without a key: `/`, `/health`, `/healthz`, the docs pages and the OpenAPI documents.

## Environment variables

| Variable | Meaning |
|---|---|
| `HEALTH_API_KEY` | The key. On a laptop, if it is not set, a random key is made at start and printed once on the terminal. On a cluster the service does not start without it. It is never shown on a page and never written by the logger. |
| `HEALTH_AUTH` | `off` turns the key check off, on a laptop only: on a cluster the service refuses to start with it. `/health` says whether the key check is on. |
| `HEALTH_TODAY` | The organisation date, `YYYY-MM-DD`. Default is today. With the same date the data is identical on every start. The right answers in SCENARIOS.md are written for `2026-11-30`. |
| `DATA_DIR` | A writable folder. State is written there as one JSON file. |
| `KATONIC_DATASET_PATH` | If `DATA_DIR` is not set and this is, state goes to `<KATONIC_DATASET_PATH>/demo-health-state`. |
| `HEALTH_WEBHOOKS` | A JSON list of subscriptions, each `{"event_kind": "...", "url": "...", "header_name": "...", "secret_value": "..."}`. |
| `HEALTH_WEBHOOK_HOSTS` | Host names the service may send events to, separated by commas. If set, it sends to no other host. If not set, on a cluster it sends only to a public `https` address; on a laptop it sends anywhere. A redirect is never followed. |
| `HEALTH_PUBLIC_SCHEME` | `https` or `http`. Forces the scheme in every address the service prints. |

With none of `DATA_DIR` and `KATONIC_DATASET_PATH`, the service writes no file at all. State lives in memory.

## Events

These routes need the key.

- `POST /admin/reset` puts the data back to the start; `POST /admin/reset/<system>` puts back only what that one system has changed.
- `GET /admin/state` gives counts, and under `changed_by` which system has changed what.
- `GET`, `POST` and `DELETE /admin/subscriptions` manage subscriptions: an event kind (one of those below, or `*`), a URL, a header name and a secret value.
{events}
- `GET /admin/events` shows what was sent and the outcome.

## Connecting it to a platform

The steps are the same as for the invented bank: [install guide](../demo-bank/docs/install-on-katonic.md), with the main file `demo-health/main.py` and the settings `HEALTH_API_KEY` and `HEALTH_TODAY`. [The build plan](../healthcare/BUILD-PLAN.md) says how the agents are then built and tested.
