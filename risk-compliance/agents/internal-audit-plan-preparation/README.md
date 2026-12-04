# Internal Audit Plan Preparation

Reads the audit universe, the prior audits, the incidents logged against each area's risks and the findings still open, and prepares the draft audit plan, so that the chief audit executive proposes it from a complete picture: one row for each area, in or out of the plan with the reason, each with the sentence of the company's internal audit system, and the audit days against those available. It approves no plan.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when the chief audit executive opens a plan draft |
| How people meet it | Work Room, Automations, with the form; the chief audit executive reads the result |
| Reads from | The company's internal audit system: the plan draft as opened, the audit universe, the prior audits, the links to the risk register and its incidents, and the findings, in one read |
| Changes | Saves a draft internal audit plan. The audit universe, the prior audits and the findings are unchanged; no plan is approved. |

## What it does

- Reads the plan draft, every time. One read gives the draft as opened (the scope, the plan year and the days available) and what the system worked out: one standing and one sentence for each area.
- Writes one row for each area of the scope, with the system's sentence and its standing as the mark: risk event, open findings, cycle due or out of cycle.
- Names each incident since the last audit and each finding still open.
- Gives the audit days of the areas in the plan against the days available.
- Saves the internal audit plan as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve the plan.
- Change an area's rating.
- Drop an area to fit the days.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the internal audit system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft internal audit plan. For the chief audit executive and the audit committee. Not approved.", a five-column table (#, Area, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Internal Audit Plan Preparation".
- **The form.** One field, "Plan draft": the plan draft's id.
- **What else starts it.** A webhook. When the chief audit executive opens a plan draft, the arrival `plan-draft` calls the workflow's webhook with the plan draft's id. On the simulated company, `POST /admin/simulate/plan-draft` makes one arrive, numbered from `RXIP-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXIP-9701`: Next year's plan for the whole universe, with 180 audit days. Proposal: for the chief audit executive, an area has an incident since its last audit: set its scope, and approve or change the plan before it goes to the audit committee.
- `RXIP-9702`: The finance areas for next year: purchase to pay, payroll, order to cash and treasury, 80 days. Proposal: for the chief audit executive, an area has findings still open: set the follow-up, and approve or change the plan before it goes to the audit committee.
- `RXIP-9703`: The operations areas: warehouse, plant safety, installation projects and fleet, 90 days. Proposal: for the chief audit executive, an area has an incident since its last audit: set its scope, and approve or change the plan before it goes to the audit committee.
- `RXIP-9704`: The finance director wants treasury in next year's plan. Proposal: for the chief audit executive, no area of the scope is due: confirm the plan leaves them out.
- `RXIP-9705`: IT general controls for next year with 30 days, though the audit takes 35. Proposal: for the chief audit executive, an area has findings still open: set the follow-up, and approve or change the plan before it goes to the audit committee.
- `RXIP-9199`: the system holds no such plan draft. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The chief audit executive proposes the plan and decides what is done when the days run short; the audit committee approves it. The agent decides nothing, writes to no one and changes nothing.
