# Lineage Gap Check

Reads the lineage graph as the catalogue harvested it, with the table inventory and the job inventory, and lists against the rules DT-LG-1 to DT-LG-4 each critical table of a domain, and each dashboard that reads one, as traced back to a source table loaded by a job on file, with missing lineage where the graph lacks an edge the inventory names, or with broken lineage where a job is not on file or a table upstream is itself missing or broken, each with its owner and the sentence of the company's data catalogue. It records, repairs and changes no lineage.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data catalogue, when the lineage check of a domain is opened |
| How people meet it | Work Room, Automations, with the form; the data steward reads the result |
| Reads from | The company's data catalogue: the lineage check as opened, with each critical table of its domain and each dashboard that reads one, traced through the lineage graph against the table inventory and the job inventory, measured, in one read |
| Changes | Saves a draft lineage gap list. The lineage graph and the inventory are unchanged. |

## What it does

- Reads the lineage check, every time. One read gives the check as opened (its domain) and what the system worked out: one standing and one sentence for each critical table and each dashboard that reads one.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each table or dashboard whose lineage is missing, with the table the graph holds no edge for.
- Names each table or dashboard whose lineage is broken, with the job not on file or the table upstream where it stops.
- Gives each its owner, or names it as having none.
- Saves the lineage gap list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Record, repair or change lineage.
- Say how a gap came about or how to repair it.
- Write to an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data catalogue's fields and sentences.
- The company's data catalogue, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft lineage gap list. For the data steward. Not investigated.", a five-column table (#, Table or dashboard, Its lineage back to source, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Lineage Gap Check".
- **The form.** One field, "Lineage check": the lineage check's id.
- **What else starts it.** A webhook. When the data catalogue opens the lineage check of a domain, the arrival `lineage-check` calls the workflow's webhook with the lineage check's id. On the simulated company, `POST /admin/simulate/lineage-check` makes one arrive, numbered from `DTLC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTLC-801`: Sales: customers built by a retired job, and two dashboards whose target read is not in the graph. Proposal: for the data steward, find how each table or dashboard with missing lineage is built and have its lineage recorded.
- `DTLC-802`: Finance: month-end balances with no edge from the ledger entries. Proposal: for the data steward, find how each table or dashboard with missing lineage is built and have its lineage recorded.
- `DTLC-803`: Field service: visits to visit performance to two dashboards, all on file. Proposal: for the data steward, nothing to investigate: every critical table and dashboard traces back to source.
- `DTLC-499`: the system holds no such lineage check. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data steward investigates each gap and has the lineage recorded or repaired. The agent decides nothing, writes to no one and changes nothing.
