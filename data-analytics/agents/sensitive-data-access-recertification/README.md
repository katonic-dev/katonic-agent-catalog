# Sensitive Data Access Recertification

Reads the grants of read access on one data owner's restricted and personal tables, with when each was last used and the holder's department when it was granted and now, and lists against the rules DT-RA-1 to DT-RA-4 each grant whose holder's role has changed, with whether the access policy lists the new department, each grant unused for 90 days or more, and each grant in use, each with the sentence of the company's data warehouse. It changes no grant.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data warehouse, when the access recertification of a data owner is opened |
| How people meet it | Work Room, Automations, with the form; the data owner reads the result |
| Reads from | The company's data warehouse: the access recertification as opened, with each grant on the owner's restricted and personal tables, its last use, and the holder's department when it was granted and now from the company register, measured, in one read |
| Changes | Saves a draft recertification list. Every grant is unchanged; none is revoked. |

## What it does

- Reads the access recertification, every time. One read gives the recertification as opened (its data owner) and what the system worked out: one standing and one sentence for each grant on the owner's sensitive tables.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each grant whose holder's department has changed, with whether the policy lists the new one.
- Names each grant unused for 90 days or more, or never used.
- Gives each grant in use its last use.
- Saves the recertification list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Revoke, keep or change a grant.
- Say whether a grant should be revoked or kept.
- Write to a holder.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data warehouse's fields and sentences.
- The company's data warehouse, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft recertification list. For the data owner. Not decided.", a five-column table (#, Grant, What its use and holder show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Sensitive Data Access Recertification".
- **The form.** One field, "Access recertification": the access recertification's id.
- **What else starts it.** A webhook. When the data warehouse opens the access recertification of a data owner, the arrival `access-recertification` calls the workflow's webhook with the access recertification's id. On the simulated company, `POST /admin/simulate/access-recertification` makes one arrive, numbered from `DTRT-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTRT-501`: The finance data owner: one grant idle for exactly 90 days and one held by someone now in procurement. Proposal: for the data owner, revoke or keep each grant whose holder's role has changed.
- `DTRT-502`: The sales data owner: a customer service adviser who never used access to customer records. Proposal: for the data owner, revoke or keep each grant unused for 90 days.
- `DTRT-503`: The people data owner: two grants on headcount, both in use. Proposal: for the data owner, confirm the grants: each is in use by a holder whose role has not changed.
- `DTRT-499`: the system holds no such access recertification. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data owner revokes or keeps each grant. The agent decides nothing, writes to no one and changes nothing.
