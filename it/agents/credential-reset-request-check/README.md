# Credential Reset Request Check

Reads a credential reset request against the reset rules IT-CR-1 to IT-CR-6, one row for each rule, so that the service desk analyst decides from a complete picture: whether the account is enabled and belongs to the person, whether the person who asks may ask, how the person was confirmed, where the new password is to go, whether an admin account has a second analyst's confirmation, and how long a text message is to stand in, each with the sentence of the company's identity system. It resets nothing and unlocks nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when an analyst logs a credential reset request |
| How people meet it | Work Room, Automations, with the form; the service desk analyst reads the result |
| Reads from | The company's identity system: the reset request as logged, and the account with the system's measure of each rule, in one read |
| Changes | Saves a draft reset request check. The reset request and the account are unchanged; nothing is reset or unlocked. |

## What it does

- Reads the reset request, every time. One read gives the request as logged (the account, who it is for, who asked and how, how the person was confirmed, where the new password is to go) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-CR-1 to IT-CR-6, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no date and no count of days.
- Marks a text message asked for as a stopgap for exactly 30 days as keeping to the most, with the system's sentence that says so.
- Marks a confirmation by security questions as not met, and a request with no confirmation as missing.
- Marks a service account, which has an owner and no holder, as a case the rules hold nothing for, and never as met or not met.
- Saves the reset request check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Reset a password, set up or remove a sign-in method, or unlock an account.
- Send a password or a code to anyone.
- Confirm a person, or judge whether a caller is who they say they are.
- Work out a date or a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reset request check. For the service desk analyst. Not issued.", a five-column table (#, Rule, What the request shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Credential Reset Request Check".
- **The form.** One field, "Credential reset request": the credential reset request's id.
- **What else starts it.** A webhook. When an analyst logs a credential reset request in the service desk tool, the arrival `reset-request` calls the workflow's webhook with the credential reset request's id. On the simulated company, `POST /admin/simulate/reset-request` makes one arrive, numbered from `PWR-5901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PWR-5001`: Petra Ollerby's own request by phone, confirmed by a prompt in the authenticator app: every rule met, IT-CR-5 and IT-CR-6 do not apply. Proposal: for the service desk analyst, every rule met.
- `PWR-5002`: Elodie Sparrowe's new authenticator app after the phone was crushed, confirmed on a video call, with a text message as a stopgap for exactly 30 days: IT-CR-6 met. Proposal: for the service desk analyst, every rule met.
- `PWR-5003`: Ottilie Varden's request from a personal email address not on record, asking for the new password at that address, with no confirmation: IT-CR-3 missing, IT-CR-4 not met. Proposal: for the service desk analyst, no reset while a rule is not met.
- `PWR-5004`: Morgelyn Yeo's admin account ADM-3604, confirmed on a video call by one analyst only: IT-CR-5 missing. Proposal: for the service desk analyst, complete what is missing before any reset.
- `PWR-5005`: Odette Quarmby asks for Halla Prothero's password while Halla is on leave, confirmed by security questions, the password to go to Odette: IT-CR-2, IT-CR-3 and IT-CR-4 not met. Proposal: for the service desk analyst, no reset while a rule is not met.
- `PWR-5006`: Linnea Torbett asks for the password of the service account SVA-401 Warehouse scanner sync, owned by Fergus Wainhouse: IT-CR-2 rules silent. Proposal: for the service desk lead, the rules do not cover it.
- `PWR-5007`: Tamsin Rookwood, line manager of Emrys Collander, asks for a text message to stand in for 90 days: IT-CR-6 not met, 60 days more than the most. Proposal: for the service desk analyst, no reset while a rule is not met.
- `PWR-5099`: the system holds no such credential reset request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The service desk analyst decides whether to reset the password or set up the sign-in method, and confirms any person not yet confirmed. The service desk lead decides where the rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
