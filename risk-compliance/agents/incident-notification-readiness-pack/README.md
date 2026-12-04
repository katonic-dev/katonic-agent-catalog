# Incident Notification Readiness Pack

Reads an incident reported from any department against the notification rule matrix and prepares the readiness pack, so that the compliance officer decides from a complete picture before a clock runs out: one row for each regime that may apply, with each criterion against the facts, the clock, the facts still missing and the regulator's form filled in, each with the sentence of the company's risk system. Every regime and regulator here is simulated. It decides nothing and sends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The risk system, when a department reports an incident |
| How people meet it | Work Room, Automations, with the form; the compliance officer reads the result |
| Reads from | The company's risk system: the incident notification case as reported, with its facts, and the notification rule matrix, in one read |
| Changes | Saves a draft notification readiness pack. The incident and the matrix are unchanged; nothing is sent to any regulator. |

## What it does

- Reads the case, every time. One read gives the incident as reported (department, owner, times and the facts known) and what the system worked out: one standing and one sentence for each regime that may apply.
- Writes one row for each regime, with the system's sentence and its standing as the mark: criteria met, facts missing or not met.
- Gives the clock of each regime and when it runs out.
- Names the facts still missing, and fills in each regulator's form, naming the blank fields.
- Sets the major ICT incident worksheet out criterion by criterion.
- Saves the notification readiness pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Decide whether to notify.
- Send or file a notification.
- Say a notification is not needed.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the risk system's fields and sentences.
- The company's risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft notification readiness pack. For the compliance officer. Nothing sent.", a five-column table (#, Regime, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Incident Notification Readiness Pack".
- **The form.** One field, "Incident notification case": the incident notification case's id.
- **What else starts it.** A webhook. When a department reports an incident, the arrival `incident-reported` calls the workflow's webhook with the incident notification case's id. On the simulated company, `POST /admin/simulate/incident-reported` makes one arrive, numbered from `RXNC-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXNC-9001`: The payment portal was down for 30 hours, 12% of clients hit; it was classified major at 09:15. Proposal: for the compliance officer, a regime's criteria are met on the facts held: decide whether to notify before its clock runs out.
- `RXNC-9002`: A leaver's account read 1,840 customer records; nobody has worked out what it means for the customers yet. Proposal: for the incident owner, facts the criteria turn on are missing: find them before the clock runs out.
- `RXNC-9003`: A press operator's arm was caught at press 2; twelve days off work so far. Proposal: for the compliance officer, a regime's criteria are met on the facts held: decide whether to notify before its clock runs out.
- `RXNC-9004`: A supplier payment of USD 38,500 went to a fraudster's account. Proposal: for the compliance officer, no regime's criteria are met on the facts held: confirm no notification is needed.
- `RXNC-9005`: A release showed customers each other's orders; 620 records, and the ICT classification is still open. Proposal: for the compliance officer, a regime's criteria are met on the facts held: decide whether to notify before its clock runs out.
- `RXNC-9199`: the system holds no such incident notification case. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The compliance officer decides whether to notify each regulator and sends any notification; the incident owner finds the missing facts. The agent decides nothing, writes to no one and changes nothing.
