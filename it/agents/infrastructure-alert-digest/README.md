# Infrastructure Alert Digest

Reads the alert report monitoring writes for a night and lists its alerts as groups, by configuration item and time, so that the infrastructure lead starts the day from a complete picture: the groups that began and cleared inside a maintenance window, set aside; the groups on an item with an open incident, to add to it; the groups that call for a ticket, each with a suggested ticket; the warnings that cleared, with no ticket; and the alerts the rules hold nothing for, each with the sentence of the company's operations system. It opens no incident and acts on no alert.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The operations system, when monitoring writes the alert report of a night |
| How people meet it | Work Room, Automations, with the form; the infrastructure lead reads the result |
| Reads from | The company's operations system: the alert report as written, its alerts grouped by configuration item and time, the maintenance windows held in the night and the open incidents, with the system's measure of each group, in one read |
| Changes | Saves a draft alert digest. The report, the alerts and the tickets are unchanged; no incident is opened, no alert is silenced or acted on and no one is told. |

## What it does

- Reads the alert report, every time. One read gives the report as written (the period, the alerts that began in it and the maintenance windows held in it) and what the system worked out: the groups, the suggested tickets, and one standing and one sentence for each group.
- Writes one row for each group, in the order the groups began, with the system's sentence and its standing as the mark: set aside, add to the incident, ticket suggested, no ticket or rules silent. It makes no group and works out no minutes of its own.
- Takes alerts on one configuration item as one group where each began within 30 minutes of the one before, exactly 30 included, as the system grouped them.
- Sets aside a group that began inside a maintenance window of its item's service and cleared before the window ended, and not one that began before the window or was still on when it ended.
- Marks a group on a configuration item with an open incident as add to the incident, and suggests no new ticket for it.
- Gives a suggested ticket, with its support group and title, for each group with a critical alert, a warning of 30 minutes or longer, or an alert still on when the period ended.
- Marks an alert on an item the configuration records do not hold as a case the rules hold nothing for.
- Saves the alert digest as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Open an incident, or add anything to one.
- Silence an alert or act on one.
- Say what caused an alert, or set a priority.
- Call or tell anyone.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft alert digest. For the infrastructure lead. Not issued.", a five-column table (#, Group, What the alerts show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Infrastructure Alert Digest".
- **The form.** One field, "Alert report": the alert report's id.
- **What else starts it.** A webhook. When monitoring writes an alert report in the operations system, the arrival `alert-report` calls the workflow's webhook with the alert report's id. On the simulated company, `POST /admin/simulate/alert-report` makes one arrive, numbered from `ALR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ALR-8501`: A quiet night: a device management warning inside the daily window, and two short warnings that cleared: no ticket called for. Proposal: for the infrastructure lead, no ticket is called for.
- `ALR-8502`: A night with a critical alert on the warehouse handheld network, a payroll warning of exactly 30 minutes and an ERP warning of 29: two tickets suggested. Proposal: for the infrastructure lead, open the tickets suggested.
- `ALR-8503`: A night with three ERP warnings, two exactly 30 minutes apart and the third 31 minutes after, and a remote access warning still on at 06:00. Proposal: for the infrastructure lead, open the tickets suggested.
- `ALR-8504`: A night with a critical alert on a host the configuration records do not hold: rules silent. Proposal: for the IT manager, the rules do not cover a group.
- `ALR-8505`: The night of the weekly infrastructure window: file server warnings inside it, a core switch alert two minutes before it and a backup warning past its end. Proposal: for the infrastructure lead, open the tickets suggested.
- `ALR-8506`: The night that ended on the company date: a file server warning while SDT-4601 is open on the server, and a critical device management alert inside the daily window. Proposal: for the infrastructure lead, add the groups marked to their open incidents.
- `ALR-8599`: the system holds no such alert report. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The infrastructure lead decides which tickets are opened and what is added to an open incident. The IT manager decides where the alert rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
