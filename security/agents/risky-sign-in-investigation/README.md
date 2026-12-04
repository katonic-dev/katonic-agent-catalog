# Risky Sign-In Investigation

Reads one risky sign-in investigation and drafts a note on the account, so that the identity security engineer sees each sign-in risk rule measured on the account's sign-ins over the window: a new country, impossible travel, repeated multi-factor prompts, an unmanaged device and many failed sign-ins, each risk found, not enough records or no risk found, with the sign-ins as evidence in the sentence of the company's access security system. It is about the account, not the person, and it revokes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when the directory raises the risk of an account's sign-ins |
| How people meet it | Work Room, Automations, with the form; the identity security engineer reads the result |
| Reads from | The company's access security system: the investigation as held, and each sign-in risk rule measured on the account's sign-ins in the window, in one read |
| Changes | Saves a draft investigation note. The investigation and the account are unchanged; no session is ended, no password is reset and no account is disabled. |

## What it does

- Reads the investigation, every time. One read gives the investigation as held (the account and the window) and what the system worked out: one standing and one sentence for each risk rule.
- Writes one row for each risk rule, SE-RS-1 to SE-RS-5 in order, with the system's sentence and its standing as the mark: risk found, not enough records or no risk found.
- Holds exactly 900 km an hour as no risk, and exactly three denied prompts and exactly ten failures as a risk, with the system's sentence that says so.
- Marks a rule not enough records where a sign-in's place is not located, and guesses no place.
- Saves the investigation note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- End a session, reset a password or disable an account.
- Draw a conclusion about the person who holds the account.
- Measure a rule by its own reading.
- Look an address up outside the company's stored records.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft investigation note. For the identity security engineer. About the account. Nothing revoked.", a five-column table (#, Risk rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Risky Sign-In Investigation".
- **The form.** One field, "Sign-in investigation": the sign-in investigation's id.
- **What else starts it.** A webhook. When the directory raises the risk of an account's sign-ins and access security opens an investigation, the arrival `sign-in-risk` calls the workflow's webhook with the sign-in investigation's id. On the simulated company, `POST /admin/simulate/sign-in-risk` makes one arrive, numbered from `SERI-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SERI-8201`: An account manager's account: a flight that is exactly as fast as a journey allows, and three denied prompts before an approved one. Proposal: for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel.
- `SERI-8202`: An accounts payable account: a sign-in from a new country, eighteen minutes after one at home, on an unmanaged device. Proposal: for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel.
- `SERI-8203`: A service planner's account: twelve failed sign-ins from one address in under an hour, none succeeding. Proposal: for the identity security engineer, confirm the sign-ins marked risk found with the account holder through a known channel.
- `SERI-8204`: A customer service account: one sign-in from an address the directory cannot place. Proposal: for the identity security engineer, find the records the investigation lacks before it is closed.
- `SERI-8199`: the system holds no such sign-in investigation. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity security engineer decides what the sign-ins mean for the account and what is done, with the account holder where needed. The agent decides nothing, writes to no one and changes nothing.
