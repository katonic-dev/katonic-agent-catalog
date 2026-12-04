# Security Operations Metrics Report

Reads one reporting period and drafts the operational report of the security operations room, so that the security operations lead has the week on one page: how many cases were opened and closed, what the closed ones turned out to be, the median time to triage and to close against target, and the backlog with each case older than 7 days named, every figure worked out by the company's security monitoring system. It changes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a reporting period is closed |
| How people meet it | Work Room, Automations, with the form; the security operations lead reads the result |
| Reads from | The company's security monitoring system: the period as held, and each operational metric worked out from the case log, in one read |
| Changes | Saves a draft metrics report. The period and the case log are unchanged; no case and no target is changed. |

## What it does

- Reads the period, every time. One read gives the period as held and what the system worked out: one standing and one sentence for each metric.
- Writes one row for each metric, in order, with the system's sentence and its standing as the mark: target missed, target met or reported.
- Gives the median time to triage and to close with the target and the longest case.
- Holds a median exactly at its target as meeting it, and a case opened exactly 7 days before the end as not older.
- Names every case in the backlog, and each one older than 7 days.
- Saves the metrics report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Work out, round or change a figure.
- Say why a target was missed.
- Name an analyst.
- Send the report.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft metrics report. For the security operations lead. Not sent.", a five-column table (#, Metric, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Operations Metrics Report".
- **The form.** One field, "Reporting period": the reporting period's id.
- **What else starts it.** A webhook. When security monitoring closes a reporting period, the arrival `period-closed` calls the workflow's webhook with the reporting period's id. On the simulated company, `POST /admin/simulate/period-closed` makes one arrive, numbered from `SEMP-9991`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEMP-9951`: A week of seven cases: the median time to triage is exactly 30 minutes. Proposal: for the security operations lead, send the report: every target is met.
- `SEMP-9952`: A week of eight cases: triage is slow, and one old case is still open. Proposal: for the security operations lead, say what is done about each metric marked target missed before the report goes out.
- `SEMP-9953`: A quiet week of four cases, all closed. Proposal: for the security operations lead, send the report: every target is met.
- `SEMP-9199`: the system holds no such reporting period. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security operations lead decides what the report says is done about a missed target, and sends it. The agent decides nothing, writes to no one and changes nothing.
