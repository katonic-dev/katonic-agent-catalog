# Indicator Sighting Check

Reads one list of indicators and drafts an enrichment table, so that the threat intelligence analyst sees at once which reported addresses and domains appear in the company's own logs: each indicator with the stored lookup and its verdict, or that there is none, and every log entry of the last 30 days that names it. It contacts no external infrastructure.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when an indicator list is received |
| How people meet it | Work Room, Automations, with the form; the threat intelligence analyst reads the result |
| Reads from | The company's security monitoring system: the list as held, and each indicator enriched from the stored lookups and checked against the events and the connection log, in one read |
| Changes | Saves a draft enrichment table. The list, the stored lookups and the logs are unchanged; nothing outside the company is contacted. |

## What it does

- Reads the list, every time. One read gives the list as held (its source, the day it was received and its indicators) and what the system worked out: one standing and one sentence for each indicator.
- Writes one row for each indicator, the sighted ones first, with the system's sentence and its standing as the mark: sighted, no stored lookup or not sighted.
- Names each log entry that is a sighting, with its time and host.
- Holds an entry exactly 30 days before as a sighting, and names an older entry as outside the 30 days.
- Gives the stored lookup's verdict, and says where the store holds none.
- Saves the enrichment table as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Look an indicator up outside the company.
- Visit, contact or block an address or a domain.
- Give a verdict of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft enrichment table. For the threat intelligence analyst. Nothing contacted.", a five-column table (#, Indicator, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Indicator Sighting Check".
- **The form.** One field, "Indicator list": the indicator list's id.
- **What else starts it.** A webhook. When security monitoring receives a list of indicators, the arrival `indicator-list` calls the workflow's webhook with the indicator list's id. On the simulated company, `POST /admin/simulate/indicator-list` makes one arrive, numbered from `SEIX-9691`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEIX-9601`: Four indicators from a scanning bulletin: two addresses in the firewall log, one not, one domain with no lookup. Proposal: for the threat intelligence analyst, open a case for each indicator marked sighted.
- `SEIX-9602`: Three indicators: an address seen in the cloud audit log, a domain reached exactly 30 days before, one 31 days before. Proposal: for the threat intelligence analyst, open a case for each indicator marked sighted.
- `SEIX-9603`: Two indicators from a mail fraud bulletin, neither in the company's logs. Proposal: for the threat intelligence analyst, file the list: no indicator was sighted.
- `SEIX-9199`: the system holds no such indicator list. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The threat intelligence analyst decides whether a case is opened for a sighting, and whether an indicator with no stored lookup is looked up. The agent decides nothing, contacts nothing and changes nothing.
