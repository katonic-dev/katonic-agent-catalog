# Semantic Model Draft

Reads the query log of one domain over the last 90 days with the tables' keys and the glossary, and drafts a semantic model against the rules DT-SM-1 to DT-SM-4: each join seen in use, each measure and each dimension, with how often it ran and its glossary term and synonyms, and each join whose columns leave out part of the key of the table joined to, or which joins to a table with no key on file, flagged as one that may multiply rows, each with the sentence of the company's reporting and metrics system. It merges and publishes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when a semantic model request is raised for a domain |
| How people meet it | Work Room, Automations, with the form; the analytics engineer reads the result |
| Reads from | The company's reporting and metrics system: the semantic model request as raised, with every join, measure and dimension of its domain's query log, the key of each table joined to and the glossary's terms and synonyms, measured, in one read |
| Changes | Saves a draft semantic model draft. The semantic layer is unchanged; nothing is merged or published. |

## What it does

- Reads the semantic model request, every time. One read gives the request as raised (its domain and the window of the log) and what the system worked out: one standing and one sentence for each join, measure and dimension.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Flags each join whose columns leave out part of the key of the table joined to, or which joins to a table with no key on file.
- Says, for each measure, how often it was read across a join that may multiply rows.
- Gives each measure and dimension its glossary term and synonyms, where one is on file.
- Saves the semantic model draft as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Merge, publish or change the semantic layer.
- Add a join, measure or dimension the query log does not show.
- Say how a join that may multiply rows should be settled.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft semantic model. For the analytics engineer. Not merged.", a five-column table (#, Join, measure or dimension, What the query log shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Semantic Model Draft".
- **The form.** One field, "Semantic model request": the semantic model request's id.
- **What else starts it.** A webhook. When the reporting and metrics system raises a semantic model request for a domain, the arrival `semantic-request` calls the workflow's webhook with the semantic model request's id. On the simulated company, `POST /admin/simulate/semantic-request` makes one arrive, numbered from `DTSM-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTSM-701`: The sales domain: orders joined to customers, to order lines on the order alone, and to a sandbox copy with no key. Proposal: for the analytics engineer, settle each join that may multiply rows before the model is merged.
- `DTSM-702`: The finance domain: month-end balances joined to the ledger entries on account and entity. Proposal: for the analytics engineer, settle each join that may multiply rows before the model is merged.
- `DTSM-703`: The operations domain: stock movements joined to stock cover on the day, the product and the site. Proposal: for the analytics engineer, review and merge the draft model: every join seen matches at most one row.
- `DTSM-499`: the system holds no such semantic model request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analytics engineer settles each join that may multiply rows, reviews the draft and merges it. The agent decides nothing, writes to no one and changes nothing.
