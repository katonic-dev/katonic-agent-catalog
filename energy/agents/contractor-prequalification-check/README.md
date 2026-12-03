# Contractor Prequalification Check

For a contractor's prequalification submission, checks it against the prequalification requirements PQ-1 to PQ-6 as the company's HSE system measures them on the day of the review, so that the contractor HSE adviser sees what is expired, missing or failed: the insurance and HSE management system certificates, the safety record of each of the last three years for a high risk service, the trade certificates the service needs and the code of conduct declaration. It prequalifies no one.

| | |
|---|---|
| Type and form | Workflow, by-hand agent |
| What starts it | The contractor HSE adviser, when a contractor's submission is in |
| How people meet it | Work Room, Automations: the contractor HSE adviser reads the result |
| Reads from | The company's hse system: the submission with its certificates, safety record and declaration, and the system's measure of each requirement, in one read |
| Changes | Saves a draft prequalification check. The submission is unchanged: the contractor is neither prequalified nor refused. |

## What it does

- Reads the submission, every time, in one read: the submission as held and what the system worked out.
- Gives one row for each certificate, the safety record and the declaration.
- Marks a certificate that expires on the day of the review as in date, with the system's sentence that says so.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, expired, missing, failed, does not apply, rules silent. It judges no rule again and works out no date or figure.
- Saves the prequalification check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the contractor HSE adviser, the requirements are silent; for the contractor HSE adviser, items expired, missing or failed; for the contractor HSE adviser, ready for review.

## What it does not do

- Prequalify or refuse a contractor.
- Write to the contractor.
- Say a contractor is safe to work.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hse system's fields and sentences.
- The company's hse system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft prequalification check. For the contractor HSE adviser. Not prequalified.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Contractor Prequalification Check".
- **The form.** One field, "Prequalification submission": the submission's id.
- **What else starts it.** Nothing else: it is started by hand for one submission.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `PQ-6101`: every requirement met, the insurance expiring on the day of the review, a year of exactly 1.0. Proposal: for the contractor HSE adviser, ready for review.
- `PQ-6102`: an expired insurance certificate and an unsigned declaration. Proposal: for the contractor HSE adviser, items expired, missing or failed.
- `PQ-6103`: a safety record over the limit and a trade certificate missing. Proposal: for the contractor HSE adviser, items expired, missing or failed.
- `PQ-6104`: a service category the requirements do not cover. Proposal: for the contractor HSE adviser, the requirements are silent.
- `PQ-6199`: the system holds no such prequalification submission. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The contractor HSE adviser decides whether the contractor is prequalified, what the contractor is asked for, and how a service the requirements do not cover is treated. The agent decides nothing and changes nothing.
