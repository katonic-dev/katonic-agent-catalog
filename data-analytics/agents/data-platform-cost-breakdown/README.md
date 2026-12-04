# Data Platform Cost Breakdown

Reads a billing month of the data warehouse and prepares its cost breakdown against the rules DT-CB-1 to DT-CB-5, so that the data platform owner decides from a complete picture: the compute spend by team and by workload from the query history, the three costliest lines, the change from the month before with every line that rose above the limits, and the savings options from the warehouse settings and the dashboard refreshes, each with its saving and the sentence of the company's data warehouse. It never resizes or suspends a pool and changes no refresh.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data warehouse, when the month's bill is closed and the billing month is opened for review |
| How people meet it | Work Room, Automations, with the form; the data platform owner reads the result |
| Reads from | The company's data warehouse: the billing month as closed, the compute usage of the query history for the month and the month before, the pools' settings and the scheduled dashboard refreshes, with the breakdown the system worked out, in one read |
| Changes | Saves a draft cost breakdown. The bill, the pools and their settings are unchanged; nothing is resized, suspended or rescheduled. |

## What it does

- Reads the billing month, every time. One read gives the billing month as closed (the month, the price per credit and when the bill was closed) and what the system worked out: the compute spend, and one standing and one sentence for each rule of the breakdown.
- Writes one row for each rule, DT-CB-1 to DT-CB-5, with the system's sentence and its standing as the mark. It works out no amount, share, percent or saving of its own.
- Gives the spend of each team and each workload with its share, and puts the spend of an account with no team on file on a line of its own.
- Names the three costliest lines of the month.
- Gives the change from the month before, with every line that rose by more than 25 percent and by more than USD 250, and treats a rise of exactly 25 percent as not counting.
- Gives the savings options, a pool whose idle time cost more than 10 percent of its cost and a dashboard refreshed more often than once an hour for few opens, each with its saving.
- Saves the cost breakdown as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Resize, suspend or resume a compute pool, or change its settings.
- Change a dashboard's refresh.
- Name a team for an account with no team on file.
- Give a saving the system does not give.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data warehouse's fields and sentences.
- The company's data warehouse, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft cost breakdown. For the data platform owner. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Platform Cost Breakdown".
- **The form.** One field, "Billing month": the billing month's id.
- **What else starts it.** A webhook. When the data warehouse closes the month's bill and opens the billing month for review, the arrival `cost-review` calls the workflow's webhook with the billing month's id. On the simulated company, `POST /admin/simulate/cost-review` makes one arrive, numbered from `DTC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTC-310`: The last full month, with the reporting pool idle for a fifth of its cost and a dashboard refreshed every 15 minutes: two savings options. Proposal: for the data platform owner, weigh the savings options.
- `DTC-309`: The month before, when model training on the data science pool rose by 150 percent: the spend that rose, and no savings option. Proposal: for the data platform owner, look into the spend that rose.
- `DTC-308`: A month in which an account with no team on file ran ad hoc queries: spend not attributed. Proposal: for the data platform owner, spend on an account with no team on file: name its team before the breakdown is shared.
- `DTC-307`: A month with a rise of exactly 25 percent and an idle cost of exactly 10 percent: both on the limit, nothing to act on. Proposal: for the data platform owner, nothing in the month's spend to act on.
- `DTC-499`: the system holds no such billing month. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data platform owner decides whether to take a savings option and what to do about spend that rose, and names the team of an account with no team on file. The agent decides nothing, writes to no one and changes nothing.
