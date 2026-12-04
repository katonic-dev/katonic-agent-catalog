# Dashboard Retirement Review

Reads a quarterly retirement review of one BI workspace and lists every dashboard of it against the rules DT-DR-1 to DT-DR-3, so that the BI lead decides what to retire from a complete picture: each dashboard's owner, its last view and its views in the window, and the tables it reads, marked in use, unused or owner missing, each with the sentence of the company's reporting and metrics system. It retires, hides and deletes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when a quarterly retirement review of a BI workspace is opened |
| How people meet it | Work Room, Automations, with the form; the BI lead reads the result |
| Reads from | The company's reporting and metrics system: the retirement review as opened, with every dashboard of its workspace, its owner, its view log and the tables it reads, measured, in one read |
| Changes | Saves a draft dashboard retirement list. Every dashboard is unchanged; nothing is retired, hidden or deleted, and no owner is written to. |

## What it does

- Reads the retirement review, every time. One read gives the review as opened (the workspace, its dashboards and the window) and what the system worked out: one standing and one sentence for each dashboard.
- Writes one row for each dashboard, in the order of the workspace, with the system's sentence and its standing as the mark. It works out no date or count of its own.
- Marks a dashboard viewed in the window in use, one not viewed in it unused, and one with no owner owner missing.
- Treats a last view exactly at the end of the window as within it.
- Gives the tables each dashboard reads, so that their owners know what a retirement would touch.
- Saves the dashboard retirement list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Retire, hide or delete a dashboard.
- Write to an owner.
- Call a dashboard safe to delete.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft dashboard retirement list. For the BI lead. Nothing retired.", a five-column table (#, Dashboard, What the view log shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Dashboard Retirement Review".
- **The form.** One field, "Retirement review": the retirement review's id.
- **What else starts it.** A webhook. When the reporting and metrics system opens a quarterly retirement review of a BI workspace, the arrival `retirement-review` calls the workflow's webhook with the retirement review's id. On the simulated company, `POST /admin/simulate/retirement-review` makes one arrive, numbered from `DTRV-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTRV-301`: The sales workspace: one legacy report unused for 141 days, a tracker with no owner, a target tracker viewed exactly 90 days ago. Proposal: for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm.
- `DTRV-302`: The operations workspace: both dashboards in use, nothing to retire. Proposal: for the BI lead, nothing to retire: every dashboard was viewed in the window.
- `DTRV-303`: The service workspace: the technician league table is viewed but has no owner. Proposal: for the BI lead, find an owner for each dashboard marked owner missing, or decide on its retirement.
- `DTRV-304`: The finance and people workspace: a trial dashboard never viewed since it was published. Proposal: for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm.
- `DTRV-499`: the system holds no such retirement review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The BI lead decides which dashboards to retire, and each owner confirms. A dashboard with no owner gets one, or a decision on its retirement, from the BI lead. The agent decides nothing, writes to no one and changes nothing.
