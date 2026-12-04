# Audit Sample Selection Proposal

Reads the whole population of an audit test and prepares the sample selection proposal, so that the auditor sets the sample from a complete picture: one row for each set rule run over every item, with every item that breaks it, each with the sentence of the company's internal audit system, and the method and counts the sampling rules give for the rest. It selects no sample.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when an auditor opens a sampling request |
| How people meet it | Work Room, Automations, with the form; the auditor reads the result |
| Reads from | The company's internal audit system: the sampling request as opened, with every item of the population and the set rules, in one read |
| Changes | Saves a draft sample selection proposal. The population and the request are unchanged; no sample is selected. |

## What it does

- Reads the sampling request, every time. One read gives the request as opened (the area, the population, the threshold and the set rules) and what the system worked out: one standing and one sentence for each set rule.
- Writes one row for each set rule, with the system's sentence and its standing as the mark: exceptions found or none found.
- Names every item that breaks a set rule.
- Gives the method proposed for the population left, and the counts it implies.
- Saves the sample selection proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Select a sample or pick items.
- Call an exception an error.
- Change the population.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the internal audit system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft sample selection proposal. For the auditor. No sample selected.", a five-column table (#, Set rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Audit Sample Selection Proposal".
- **The form.** One field, "Sampling request": the sampling request's id.
- **What else starts it.** A webhook. When an auditor opens a sampling request, the arrival `sampling-request` calls the workflow's webhook with the sampling request's id. On the simulated company, `POST /admin/simulate/sampling-request` makes one arrive, numbered from `RXSS-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXSS-9601`: Supplier payments for the quarter: three large ones, one keyed and approved by the same person, and one paid twice. Proposal: for the auditor, items break a set rule: decide whether to test each in full and set the sample from the rest.
- `RXSS-9602`: Two payroll changes approved by the person who keyed them, and one with no approver. Proposal: for the auditor, items break a set rule: decide whether to test each in full and set the sample from the rest.
- `RXSS-9603`: Forty credit notes, nothing large and no one approving their own. Proposal: for the auditor, no item breaks a set rule: set the method and the sample.
- `RXSS-9604`: One write-off well over the limit, one exactly at it. Proposal: for the auditor, items break a set rule: decide whether to test each in full and set the sample from the rest.
- `RXSS-9605`: Treasury payments: one payment made twice, and the rest just at the size boundary. Proposal: for the auditor, items break a set rule: decide whether to test each in full and set the sample from the rest.
- `RXSS-9199`: the system holds no such sampling request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The auditor sets the method and the sample, and decides how each exception is tested. The agent decides nothing, writes to no one and changes nothing.
