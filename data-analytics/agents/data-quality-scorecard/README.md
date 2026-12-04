# Data Quality Scorecard

Reads a domain's quality check results for the last full month and the three months before it, and the domain's open quality incidents, and prepares the scorecard against the rules DT-QS-1 to DT-QS-4: each quality dimension's pass rate against the target of 98.0% and its trend against the quarter, each dimension with no checks, and each open incident with its age, each with the sentence of the company's pipelines and data quality system. It changes no check, threshold or incident.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when the monthly scorecard of a domain is opened |
| How people meet it | Work Room, Automations, with the form; the domain owner and the chief data officer reads the result |
| Reads from | The company's pipelines and data quality system: the scorecard as opened, with the domain's check tallies by quality dimension for the month and the quarter before, and its open quality incidents, measured, in one read |
| Changes | Saves a draft data quality scorecard. Every check, threshold and incident is unchanged. |

## What it does

- Reads the quality scorecard, every time. One read gives the scorecard as opened (its domain and month) and what the system worked out: one standing and one sentence for each quality dimension and each open incident.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Gives each dimension's pass rate against the target, and its trend against the quarter before.
- Names each dimension with no checks in the month.
- Lists each open incident of the domain, oldest first, with its age.
- Saves the data quality scorecard as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change a check, a threshold or an incident.
- Say why a dimension moved or what should be done.
- Write to a domain owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft data quality scorecard. For the domain owner and the chief data officer. Not reviewed.", a five-column table (#, Dimension or incident, What the checks show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Quality Scorecard".
- **The form.** One field, "Quality scorecard": the quality scorecard's id.
- **What else starts it.** A webhook. When the pipelines and data quality system opens the monthly quality scorecard of a domain, the arrival `quality-scorecard` calls the workflow's webhook with the quality scorecard's id. On the simulated company, `POST /admin/simulate/quality-scorecard` makes one arrive, numbered from `DTSC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTSC-801`: Sales: validity fell to 95.8% and timeliness reached the target exactly, with one incident open. Proposal: for the domain owner and the chief data officer, review each dimension below its target.
- `DTSC-802`: Operations: completeness fell, timeliness has no checks, and a stock incident has been open for weeks. Proposal: for the domain owner and the chief data officer, review each dimension below its target.
- `DTSC-803`: Customer service: every dimension on target and nothing open. Proposal: for the domain owner and the chief data officer, review the scorecard: every dimension meets its target and no incident is open.
- `DTSC-499`: the system holds no such quality scorecard. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The domain owner and the chief data officer review the scorecard and decide what follows. The agent decides nothing, writes to no one and changes nothing.
