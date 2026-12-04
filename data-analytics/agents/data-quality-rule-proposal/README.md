# Data Quality Rule Proposal

Reads the column profile of a table and proposes a check for each critical column against the rules DT-QR-1 to DT-QR-4, so that the data owner approves from the history: unique for the key where no day held a duplicate, accepted values for a column that held six values or fewer, and for the others a limit on empty values of twice the highest daily share, never below 0.5 percent. A column a monitor already watches, one with fewer than 14 days of history and one whose history is unsettled are marked, with the sentence of the company's pipelines and data quality system. It switches no check on.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a table's columns are profiled |
| How people meet it | Work Room, Automations, with the form; the data owner reads the result |
| Reads from | The company's pipelines and data quality system: the column profile as made, with each column's usage and its daily history of empty and duplicate values, and the monitors, with the checks the system worked out, in one read |
| Changes | Saves a draft check proposal. The profile, the table and its monitors are unchanged; no check is switched on. |

## What it does

- Reads the column profile, every time. One read gives the profile as made (the table, the days of history and each column's usage and history) and what the system worked out: the data owner, the critical columns, and one standing and one sentence for each.
- Writes one row for each critical column, with the system's sentence and its standing as the mark: proposed, already checked, history too short or unsettled. It works out no threshold of its own.
- Proposes unique for the key, accepted values for a short code column and a limit on empty values for the others, each with the history behind it.
- Marks a column a monitor already watches, and proposes nothing more for it.
- Marks a column with fewer than 14 days of history, and one whose highest daily share of empty values is above 5 percent, and gives no threshold for either.
- Saves the check proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Switch a check on, or change a monitor.
- Change data.
- Give a threshold the system does not give.
- Propose a check for a column that is not critical.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft check proposal. For the data owner. Not issued.", a five-column table (#, Column, What the profile shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Quality Rule Proposal".
- **The form.** One field, "Column profile": the column profile's id.
- **What else starts it.** A webhook. When the pipelines and data quality system profiles the columns of a table, the arrival `column-profile` calls the workflow's webhook with the column profile's id. On the simulated company, `POST /admin/simulate/column-profile` makes one arrive, numbered from `DTQ-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTQ-501`: The orders table with 30 days of history: a check for each critical column, with the history behind each threshold. Proposal: for the data owner, approve or change the checks proposed.
- `DTQ-502`: The ledger table, whose cost centre column is already watched by a monitor: no new check for it. Proposal: for the data owner, approve or change the checks proposed.
- `DTQ-503`: The stock movements table, profiled after 9 days: the history is too short for a threshold. Proposal: for the data owner, the history is too short for some checks: wait for more history before they are set.
- `DTQ-504`: The service visits table, one column with a highest share of exactly 5 percent and one of 9 percent: settled and unsettled. Proposal: for the data owner, set the threshold of a column whose history is unsettled, and approve or change the checks proposed.
- `DTQ-499`: the system holds no such column profile. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data owner decides which checks to approve and at what threshold, and sets the threshold where the history is unsettled. The agent decides nothing, writes to no one and changes nothing.
