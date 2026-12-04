# Dormant and Ownerless Account Check

Reads one account check, a list of the directory's accounts, and lists each account against the leaver list and the sign-in limits, so that the identity security engineer sees the accounts of leavers still enabled, the service accounts with no owner, and the dormant accounts, each with the proposed action in the sentence of the company's access security system. It disables nothing and changes no owner.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when an account check of a department or of the service accounts is opened |
| How people meet it | Work Room, Automations, with the form; the identity security engineer reads the result |
| Reads from | The company's access security system: the check as held, and each account of its scope measured against the leaver list and the sign-in limits, in one read |
| Changes | Saves a draft account check list. The check and its accounts are unchanged; no account is disabled and no owner is changed. |

## What it does

- Reads the check, every time. One read gives the check as held (its scope and its accounts) and what the system worked out: one standing and one sentence for each account.
- Writes one row for each account, the ones to act on first, with the system's sentence and its standing as the mark: holder has left, no owner, dormant, already disabled or active.
- Holds exactly 60 days without a sign-in as dormant for a person's account, and exactly 90 for a service account.
- Marks a service account whose owner has left, or which has none, as no owner.
- Saves the account check list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Disable an account or change an owner.
- Judge why an account is unused.
- Contact a holder or an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft account check list. For the identity security engineer. Nothing disabled.", a five-column table (#, Account, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Dormant and Ownerless Account Check".
- **The form.** One field, "Account check": the account check's id.
- **What else starts it.** A webhook. When access security opens an account check of a department or of the service accounts, the arrival `account-check` calls the workflow's webhook with the account check's id. On the simulated company, `POST /admin/simulate/account-check` makes one arrive, numbered from `SEAK-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEAK-8601`: Finance's accounts: a leaver still enabled, one account exactly 60 days unused and one 59. Proposal: for the identity security engineer, raise the disabling of each account marked holder has left with the service desk.
- `SEAK-8602`: The service accounts: two with no owner, one exactly 90 days unused and one 89. Proposal: for the identity security engineer, find an owner for each account marked no owner before anything else is done.
- `SEAK-8603`: Customer service's accounts: a leaver, an account already disabled, and two never signed in. Proposal: for the identity security engineer, raise the disabling of each account marked holder has left with the service desk.
- `SEAK-8199`: the system holds no such account check. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity security engineer decides what is done with each account, and asks holders and owners where needed. The agent decides nothing, writes to no one and changes nothing.
