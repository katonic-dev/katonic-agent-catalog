# Data Quality Incident Brief

Reads a quality incident, opened from a monitor's alert on one table, and prepares its brief against the rules DT-QI-1 to DT-QI-4, so that the data engineer acts from a complete picture: the first bad run from the monitor's readings, the likely cause from the change log with its evidence, the tables built from the monitored table by the lineage, and the dashboards that read any of them, each with its owner and the sentence of the company's pipelines and data quality system. It changes no data, reruns nothing and tells no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when it opens a quality incident from a monitor's alert |
| How people meet it | Work Room, Automations, with the form; the data engineer reads the result |
| Reads from | The company's pipelines and data quality system: the incident as opened, the monitor and its readings, the run log, the change log, and the tables and dashboards it reaches by the lineage, with the brief the system worked out, in one read |
| Changes | Saves a draft quality incident brief. The incident, the data and the pipeline are unchanged; nothing is rerun and no one is told. |

## What it does

- Reads the quality incident, every time. One read gives the incident as opened (the monitor and when) and what the system worked out: the table, the monitor and its limit, the pipeline and its owner, and one standing and one sentence for each rule of the brief.
- Writes one row for each rule, DT-QI-1 to DT-QI-4, with the system's sentence and its standing as the mark: found, not found, affected, none affected or owner missing. It works out no run, cause or count of its own.
- Gives the first bad run with its reading, the limit and the run before it, and treats a reading exactly on the limit as within it.
- Gives the change the change log holds between the last good run and the first bad run as the likely cause, with its evidence, and says so where the log holds none.
- Lists the affected tables and dashboards with their owners, and marks one with no owner on file as owner missing.
- Saves the quality incident brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change data, or fix a table.
- Rerun or redeploy a pipeline.
- Say a change is the proven cause, or add a cause the change log does not hold.
- Tell the owner of a table or a dashboard anything.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft quality incident brief. For the data engineer. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Quality Incident Brief".
- **The form.** One field, "Quality incident": the quality incident's id.
- **What else starts it.** A webhook. When the pipelines and data quality system opens a quality incident from a monitor's alert, the arrival `quality-incident` calls the workflow's webhook with the quality incident's id. On the simulated company, `POST /admin/simulate/quality-incident` makes one arrive, numbered from `DTI-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTI-401`: Sales orders loading no rows after a source column changed type: the first bad run, the source change as the likely cause, and two tables and three dashboards with their owners. Proposal: for the data engineer, act on the incident from the brief.
- `DTI-402`: Empty cost centres in the ledger after a night whose reading was exactly on the limit, with no change on file: the cause is not on file. Proposal: for the data engineer, the records do not show the first bad run or its cause: look into it before acting.
- `DTI-403`: Stock movements with no site on every run of the log: the first bad run is earlier than the log, and the cause is not on file. Proposal: for the data engineer, the records do not show the first bad run or its cause: look into it before acting.
- `DTI-404`: Service visits loading a fifth of their rows after a filter was added to the model, with a dashboard that has no owner: owner missing. Proposal: for the data engineer, act on the incident, and for the data governance lead, name the owner that is missing.
- `DTI-499`: the system holds no such quality incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data engineer decides what to fix, what to rerun and whom to tell. The data governance lead names an owner where a table or a dashboard has none. The agent decides nothing, writes to no one and changes nothing.
