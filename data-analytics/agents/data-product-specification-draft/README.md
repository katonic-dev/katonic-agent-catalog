# Data Product Specification Draft

Reads a data product specification request with a domain's tables and the service level its owner proposes, and drafts the specification against the rules DT-PS-1 to DT-PS-7: the schema with each table's columns, classification and certification, the service level against 30 days of refresh history, the monitors and tests that check each table, the dashboards that read it, the access policy of each classification, and the owner, each with the sentence of the company's data catalogue. It publishes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data catalogue, when a domain asks for a data product specification |
| How people meet it | Work Room, Automations, with the form; the domain owner reads the result |
| Reads from | The company's data catalogue: the data product request as opened, with the product's tables, their refresh history, monitors, tests, the dashboards that read them and the access policy, measured, in one read |
| Changes | Saves a draft data product specification. Every table, monitor, test and policy is unchanged; no specification is published. |

## What it does

- Reads the data product request, every time. One read gives the request as opened (the domain, the tables and the proposed level) and what the system worked out: one standing and one sentence for each rule DT-PS-1 to DT-PS-6.
- Writes one row for each rule, with the system's sentence and its standing as the mark.
- Names each table not certified, each below the proposed service level and each with no check.
- Gives the consumers, the permitted uses and the owner.
- Treats a table on time on exactly the proposed number of days as meeting the level.
- Saves the data product specification as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Publish a data product specification.
- Change a table, monitor, test or policy.
- Set a service level of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data catalogue's fields and sentences.
- The company's data catalogue, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft data product specification. For the domain owner. Not published.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Product Specification Draft".
- **The form.** One field, "Data product request": the data product request's id.
- **What else starts it.** A webhook. When a domain opens a data product specification request in the data catalogue, the arrival `data-product-request` calls the workflow's webhook with the data product request's id. On the simulated company, `POST /admin/simulate/data-product-request` makes one arrive, numbered from `DTPS-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTPS-301`: The sales orders and revenue product: a target table not certified or checked, and late order loads. Proposal: for the domain owner, settle each point marked before the specification is published.
- `DTPS-302`: The finance month-end balances product: certified, on time and checked. Proposal: for the domain owner, read the specification and publish it.
- `DTPS-303`: The visit performance product: one table one day short of the proposed level. Proposal: for the domain owner, settle each point marked before the specification is published.
- `DTPS-499`: the system holds no such data product request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The domain owner settles each point and publishes the specification. The agent decides nothing, writes to no one and changes nothing.
