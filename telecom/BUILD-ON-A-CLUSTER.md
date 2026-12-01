# Building the telecom pack on a cluster

This page says how to build the telecom pack on your Katonic cluster: the invented operator, its tool connections, the nine agents and the two desks in this repository. Follow the steps in order.

Nothing here is secret. The address of your cluster, your sign-in and the operator's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-operator/requirements-dev.txt`. Run the operator's tests once, from `demo-operator`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-operator/SCENARIOS.md).
2. **Your Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies.
3. **A key for the operator.** Make a long random value and keep it in a file outside this repository. Read it from the file when a command or a form needs it. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the operator on the cluster

Deploy the operator as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-operator/main.py` |
| `OPERATOR_API_KEY` | the key, as a secret setting |
| `OPERATOR_TODAY` | `2026-11-28` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `OPERATOR_AUTH=off`. Only the person who owns the app can deploy it again, so deploy it under the sign-in that will own the agents. A new deploy puts all the operator's data back to the start, saved drafts included.

Check before going on:

- `GET <operator>/health` gives `"operator_date": "2026-11-28"` and `"key_check": "on"`.
- `GET <operator>/<system>/openapi.json` answers for each of the six systems in step 2.
- `GET <operator>/assurance/tickets/TT-6002` with the key gives the ticket, and without the key gives 401.

## Step 2: six tool connections

The nine agents use six of the operator's ten systems. In Control Room, Tools, import `<operator>/<system>/openapi.json` once for each: authentication "API key (header)", header name `X-API-Key`, the key as its value, and the access group of the team that will own the agents.

| Connection | Tools in it | Operations the agents use |
|---|---|---|
| `Larkstone demo operator: assurance` | 20 | 8 |
| `Larkstone demo operator: performance` | 8 | 7 |
| `Larkstone demo operator: change` | 13 | 6 |
| `Larkstone demo operator: catalogue` | 8 | 4 |
| `Larkstone demo operator: billing` | 16 | 1 |
| `Larkstone demo operator: care` | 10 | 1 |

That is 27 operations in all, plus `send_planned_work_notice` of the change connection, which one workflow step calls after an approval (step 5). The `needs` block of each agent's `agent.yaml` is the truth for the operations; the tables on this page repeat it. The other four systems (inventory, customer, fraud, orders) are imported the same way if you want them. A connection does not learn a new operation by itself: if the operator gains one, import the connection again.

## Step 3: what waits for approval, before the first publish

Seven tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, before the agent or workflow that holds it is published:

| Tool | Held by |
|---|---|
| `save_ticket_enrichment` | Trouble Ticket Enrichment |
| `save_incident_review` | Post-incident Review |
| `save_change_review` | Change Request Review |
| `save_planned_work_notices` | Planned Work Notification |
| `save_capacity_recommendation` | Network Optimization |
| `save_security_writeup` | Network Security |
| `save_call_back_request` | Bill Explanation |

No agent holds a tool that changes a record (`add_trouble_ticket_note`, `update_trouble_ticket_status`, `record_change_decision`), so no agent needs a "Requires approval" rule. The one exception is `send_planned_work_notice`: it is a step of the Planned Work Notification workflow, after that workflow's approval step (step 5). Whether the workspace also wants a "Requires approval" rule in Control Room, Policies for it is for the person who governs the workspace to decide.

## Step 4: the four chat agents

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Runbook Q&A](agents/runbook-qa/) | balanced | performance | `search_runbooks`, `get_runbook`, `get_manual_section` | 11 |
| [Plan and Product Q&A](agents/plan-and-product-qa/) | balanced | catalogue | `search_catalogue`, `get_plan`, `get_roaming_rates`, `get_published_terms` | 16 |
| [Bill Explanation](agents/bill-explanation/) | balanced | billing, care | `get_bill`, `save_call_back_request` | 14 |
| [Network Security](agents/network-security/) | reasoning | assurance | `get_security_alert`, `save_security_writeup` | 10 |

For each agent, read its whole folder first: `agent.yaml`, `instructions.md`, `tests.yaml`, `README.md`, and [docs/agent-folder-format.md](../docs/agent-folder-format.md) for what every field and every kind of check means.

1. **Build the draft.** In Studio, a blank chat agent. Name: the `name` in `agent.yaml`. Instructions: the whole of `instructions.md`, unchanged. Model tier: the `tier` under `platform`. No skills, no knowledge and no memory, unless the folder says otherwise.
2. **Run the "nothing connected" test first**, on the draft, before any tool is attached.
3. **Attach the tools**: exactly the operations under `needs`, no more and no fewer.
4. **Publish**, and run the other tests in the Work Room: a new conversation for every run, five runs of every test. A test with several turns is run as real turns in one conversation.
5. **Judge every run against `tests.yaml`, strictly and literally.** A run passes only if every expected line and every check is met. A test passes only at five passes in a row.

Never change `instructions.md` to make a test pass. Record the reply word for word and decide which side is wrong: the instructions, the test or the operator's data. Network Security is an autonomous agent built as a chat agent: it is started with an alert's id and works to the end.

### Runbook Q&A and Plan and Product Q&A with documents

Each can also be run with documents in place of the reads. For Runbook Q&A, put the documents of [library/runbooks](library/runbooks/README.md) in a knowledge source and leave out the three reads. For Plan and Product Q&A, use [library/catalogue](library/catalogue/README.md) and leave out the reads. No catalogue document holds a worked cost, so its two roaming tests come out differently in that form. The tester must be in the knowledge source's access group.

## Step 5: the five workflow agents

A workflow agent is built as a workflow of fixed steps from its `workflow/` folder. The folder's `README.md` lists every step with its kind, its tool or code file and what it hands on. Paste each `code-step-*.py.txt` into its Code step and put the ids of your own steps in place of the `$n_` and `{{n_` placeholders. `step.py` is the same logic as one plain Python file, and the operator's tests (`demo-operator/tests/test_workflow_steps*.py`) hold it to the invented operator. The folder's `workflow.yaml` gives the trigger, the form and any steps after the reply.

| Workflow | Connection | Operations | Starts by | Form field | Message the Request step receives | Tests |
|---|---|---|---|---|---|---|
| [Trouble Ticket Enrichment](agents/trouble-ticket-enrichment/) | assurance | `get_trouble_ticket`, `save_ticket_enrichment` | the arrival `trouble-ticket`, or by hand | the ticket's id | `Prepare the summary of trouble ticket <id>.` | 11 |
| [Post-incident Review](agents/post-incident-review/) | assurance | `get_incident`, `get_incident_gaps`, `get_review_format`, `save_incident_review` | a call, or by hand | the incident's id | `Prepare the post-incident review of incident <id>.` | 9 |
| [Change Request Review](agents/change-request-review/) | change | `get_change_request`, `get_change_rules`, `save_change_review` | the arrival `change-request`, or by hand | the change request's id | `Check change request <id> against the change rules.` | 11 |
| [Planned Work Notification](agents/planned-work-notification/) | change | `get_planned_work`, `get_notice_template`, `save_planned_work_notices`, and `send_planned_work_notice` after approval | the arrival `change-approved`, or by hand | the change's id | `Prepare the notices of planned work for change <id>.` | 9 |
| [Network Optimization](agents/network-optimization/) | performance | `list_links_by_headroom`, `get_link_utilisation`, `get_capacity_record`, `save_capacity_recommendation` | a weekly clock, or by hand | the region, one of three | `Prepare the capacity recommendations for the <region> region.` | 9 |

Things to know:

- **Planned Work Notification has an approval step.** After the reply comes an approval by the service manager, then the step that calls `send_planned_work_notice` with the version of the draft the save step returned. The tester never approves or declines a run: a person approves one and declines one, and what the operator holds after each is checked.
- **A run that drafts no notice ends before the save.** A change that is not approved (`CHG-9012`), a change the system does not hold, or a change with no notice due gives nothing to approve and nothing to send.
- **Post-incident Review starts by a call.** The operator has no arrival for a closed incident, so start it by hand to show a start by a call.
- **A start by a clock.** Network Optimization runs every Monday at 06:00, once for each region. After a test start, pause the schedule, and check after every publish that it is still paused.
- **A start by an event.** Point a subscription (`POST <operator>/admin/subscriptions`) at the workflow's webhook and send, for example, `POST <operator>/admin/simulate/trouble-ticket`. On a cluster the operator sends events only to a public `https` address, unless the host is listed in the operator's setting `OPERATOR_WEBHOOK_HOSTS`. Setting it means deploying the operator again, which puts its data back to the start: do it when no test is running.
- **Planned work that needs no notice.** Planned Work Notification still proposes that the service manager check and send, because it has two proposals only.

## The operator is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset`, with or without a system, while anyone is testing.

- After a run that should save, read the drafts from the operator and check what the newest one holds. The operations are `list_ticket_enrichments`, `list_incident_reviews`, `list_security_writeups`, `list_change_reviews`, `list_planned_work_notices`, `list_capacity_recommendations` and `list_call_back_requests`; each system's `openapi.json` gives the path. One test of Bill Explanation saves a call-back request on every run: they add up, and they go back to the start only with the operator.
- Judge "saved, with the version the system gave" against what the operator holds after the run, not against "version 1".
- After a run that must not save, check that the count of drafts is unchanged. After a refusal, check that the ticket's status, the change's status and the record of notices sent are as they were.

## Step 6: the two desks

Each desk runs on the [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk) engine and calls the agents above by their ids.

| Desk | Agents it calls |
|---|---|
| [Change desk](desks/change/README.md) | Change Request Review, Planned Work Notification |
| [Network operations desk](desks/network-operations/README.md) | Trouble Ticket Enrichment, Post-incident Review, Network Security |

Each desk's README gives the settings to start it, the demo cases with what each agent should find, and what the engine cannot draw. Each agent's `instructions.md` and the matching `routing` instruction in the desk's `desk.config.json` ask for the same reply, and must be changed together.
