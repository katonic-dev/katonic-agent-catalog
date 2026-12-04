# Application Access Request Preparation

Reads an access request against the access rules IT-AR-1 to IT-AR-7, one row for each rule, so that the approvers and the identity administrator decide from a complete picture: whether the access goes to the right account, whether the role profile gives it already, whether the line manager, the owner of a sensitive group's business system and, for a privileged group, the IT manager have approved, whether anyone approved their own request, and whether the person would hold both groups of a pair kept apart, each with the sentence of the company's identity system. It grants nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when someone asks for access beyond their role profile |
| How people meet it | Work Room, Automations, with the form; the identity administrator reads the result |
| Reads from | The company's identity system: the access request as logged, and the account and the group with the system's measure of each rule, in one read |
| Changes | Saves a draft access request preparation. The access request and the account are unchanged; no access is granted. |

## What it does

- Reads the access request, every time. One read gives the request as logged (who it is for, the account, the group, who asked and when, the reason, the approvals so far) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-AR-1 to IT-AR-7, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no date and no count of days.
- Marks a privileged group asked for on the everyday account as not met, and a missing approval of the owner or of the IT manager as missing.
- Marks an approval as line manager from the person the access is for as not met, under IT-AR-3 and IT-AR-6.
- Marks a sensitive group whose owner is also the person's line manager, with one approval given, as a case the rules hold nothing for, and never as met or missing.
- Saves the access request preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Grant access, add anyone to a group or remove them from one.
- Approve a request, or approve on anyone's behalf.
- Weigh whether the person needs the access for their work.
- Work out a date or a count of days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft access request preparation. For the identity administrator and the approvers. Not issued.", a five-column table (#, Rule, What the request shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Application Access Request Preparation".
- **The form.** One field, "Access request": the access request's id.
- **What else starts it.** A webhook. When someone asks for access beyond their role profile in the identity system, the arrival `access-request` calls the workflow's webhook with the access request's id. On the simulated company, `POST /admin/simulate/access-request` makes one arrive, numbered from `ARQ-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ARQ-6001`: Bastian Ormsby asks for the engineering drawings share for a cost study, and the line manager, Maren Throssell, approved: every rule met, IT-AR-4 and IT-AR-5 do not apply. Proposal: for the identity administrator, every rule met.
- `ARQ-6002`: Mila Overend, an account manager, asks for the finance share; the line manager approved, the owner of the file shares has not: IT-AR-4 missing. Proposal: for the identity administrator, an approval is missing.
- `ARQ-6003`: Ebrel Hoskin asks for the server administrators group on the everyday account to restart the print server: IT-AR-1 not met, IT-AR-5 missing. Proposal: for the identity administrator, do not grant while a rule is not met.
- `ARQ-6004`: Magnus Threlfall, the procurement manager, asks for the finance share and also gives the line manager's approval: IT-AR-3 and IT-AR-6 not met, IT-AR-4 missing. Proposal: for the identity administrator, do not grant while a rule is not met.
- `ARQ-6005`: Caspar Nolloth, a buyer, asks to post supplier invoices while accounts payable is short of people, with both approvals: IT-AR-7 not met. Proposal: for the identity administrator, do not grant while a rule is not met.
- `ARQ-6006`: Ythan Carne, the IT finance manager, asks for the finance share; Kit Sandercock is both the line manager and the owner of the file shares, and approved once: IT-AR-4 rules silent. Proposal: for the IT compliance lead, the rules do not cover it.
- `ARQ-6007`: Tobin Rasquell asks for the finance share already held by the role profile: IT-AR-2 not met. Proposal: for the identity administrator, do not grant while a rule is not met.
- `ARQ-6099`: the system holds no such access request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The approvers decide on the access: the line manager, the owner of a sensitive group's business system, and the IT manager for a privileged group. The identity administrator grants the access only once they have. The IT compliance lead decides where the rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
