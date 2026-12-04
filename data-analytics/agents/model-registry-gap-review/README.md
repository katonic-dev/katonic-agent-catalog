# Model Registry Gap Review

Reads a registry gap review of one environment and checks each model version deployed to it against the rules DT-RG-1 to DT-RG-4: an owner, a validation where production or a pilot needs one, and a signed model record, each with the sentence of the company's model operations system naming each gap and what is on file. It changes no registry entry and no deployment.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The model operations system, when a registry gap review of an environment is opened |
| How people meet it | Work Room, Automations, with the form; the machine learning lead reads the result |
| Reads from | The company's model operations system: the registry gap review as opened, with each registry entry deployed to the environment checked for an owner, a validation and a signed model record, in one read |
| Changes | Saves a draft registry gap list. Every registry entry and every deployment is unchanged. |

## What it does

- Reads the registry gap review, every time. One read gives the review as opened (its environment) and what the system worked out: one standing and one sentence for each deployed entry.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each gap with its rule.
- Gives what is on file for each entry, with the owner, the validation and when the record was signed.
- Treats an entry in staging as needing no validation.
- Saves the registry gap list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change a registry entry or a deployment.
- Say whether a model should be taken out of an environment.
- Write to a model owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the model operations system's fields and sentences.
- The company's model operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft registry gap list. For the machine learning lead. Not decided.", a five-column table (#, Registry entry, Gaps and what is on file, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Model Registry Gap Review".
- **The form.** One field, "Registry gap review": the registry gap review's id.
- **What else starts it.** A webhook. When the model operations system opens a registry gap review of an environment, the arrival `registry-gap-review` calls the workflow's webhook with the registry gap review's id. On the simulated company, `POST /admin/simulate/registry-gap-review` makes one arrive, numbered from `DTGP-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTGP-501`: Production: one model without a signed record, one never validated, one with no owner. Proposal: for the machine learning lead, decide what is done about each entry with gaps.
- `DTGP-502`: The pilot: two model versions, both complete. Proposal: for the machine learning lead, note the review: no entry has a gap.
- `DTGP-503`: Staging: a new version of the visit duration model, not yet validated. Proposal: for the machine learning lead, note the review: no entry has a gap.
- `DTGP-499`: the system holds no such registry gap review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The machine learning lead decides what is done about each gap. The agent decides nothing, writes to no one and changes nothing.
