# Non-Human Identity Review

Reads one non-human identity review, a list of app registrations, AI agents or tokens, and lists each identity with its owner, its last use and its granted permissions, so that the identity security engineer sees every identity with no owner, every broad grant, and every identity unused for 90 days, each in the sentence of the company's access security system. It revokes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when a non-human identity review is opened |
| How people meet it | Work Room, Automations, with the form; the identity security engineer reads the result |
| Reads from | The company's access security system: the review as held, and each identity of its scope measured for owner, last use and broad grants, in one read |
| Changes | Saves a draft identity review list. The review and its identities are unchanged; no grant is revoked and no identity is disabled. |

## What it does

- Reads the review, every time. One read gives the review as held (its scope and its identities) and what the system worked out: one standing and one sentence for each identity.
- Writes one row for each identity, the ones to act on first, with the system's sentence and its standing as the mark: no owner, broad and unused, broad grant, unused or in order.
- Names each grant, and marks as broad a permission that reaches every mailbox, file or calendar.
- Holds exactly 90 days without use as unused.
- Covers AI agents beside app registrations and tokens.
- Saves the identity review list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Revoke a grant, disable an identity or change an owner.
- Judge whether a grant is needed.
- Contact an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft identity review list. For the identity security engineer. Nothing revoked.", a five-column table (#, Identity, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Non-Human Identity Review".
- **The form.** One field, "Identity review": the identity review's id.
- **What else starts it.** A webhook. When access security opens a review of app registrations, AI agents or tokens, the arrival `identity-review` calls the workflow's webhook with the identity review's id. On the simulated company, `POST /admin/simulate/identity-review` makes one arrive, numbered from `SENR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SENR-8801`: App registrations: one owned by a leaver, one reading every calendar unused for exactly 90 days, one reading every mailbox. Proposal: for the identity security engineer, find an owner for each identity marked no owner before anything else is done.
- `SENR-8802`: AI agents: one with no owner, one reading and writing every file, one reading every calendar used 89 days before. Proposal: for the identity security engineer, find an owner for each identity marked no owner before anything else is done.
- `SENR-8803`: Tokens: a report export token unused for 120 days, and the build pipeline token in use. Proposal: for the identity security engineer, ask the owner of each identity marked unused whether it is still needed.
- `SENR-8199`: the system holds no such identity review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity security engineer decides, with each owner, whether a broad grant is needed and what is done with each identity. The agent decides nothing, writes to no one and changes nothing.
