# Issue Remediation Plan Draft

Drafts a remediation plan for an issue raised against a control, one row for each step, so that the issue owner dates and commits to a plan built on what worked before: the cause from the issue's notes, and the action and the evidence of done from past plans for similar findings, each picked by a model with the words it rests on, and each with the sentence of the company's control testing system, which checks the topic of each past plan and whether its finding stayed closed. It sets no date and commits no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when a remediation plan is asked for an issue |
| How people meet it | Work Room, Automations, with the form; the issue owner reads the result |
| Reads from | The company's control testing system: a plan request's question (the issue's notes and the past plans by label), then the request with the model's picks measured, in two reads |
| Changes | Saves a draft remediation plan. The issue and the past plans are unchanged; no date is set and no one is committed. |

## What it does

- Reads the request's question, every time: the issue, the control, its notes and the past plans' actions and evidence by label.
- Has a model pick the cause, the action and the evidence, or none, each with the words it rests on. The model writes nothing else.
- Reads the request with the picks measured, and writes one row for each rule, RX-IR-1 to RX-IR-3, with the system's sentence and its standing as the mark.
- Names a past plan for a control on another topic, and one whose finding was raised again.
- Saves the remediation plan as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Set a date or commit anyone.
- Close the issue.
- Write to the issue owner.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the control testing system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's control testing system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft remediation plan. For the issue owner. No date set.", a five-column table (#, Step, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Issue Remediation Plan Draft".
- **The form.** One field, "Plan request": the plan request's id.
- **What else starts it.** A webhook. When a remediation plan is asked for an issue, the arrival `plan-request` calls the workflow's webhook with the plan request's id. On the simulated company, `POST /admin/simulate/plan-request` makes one arrive, numbered from `RXIR-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXIR-9501`: Two call-backs went to the number given in the request, as the change form does not show the number held. Proposal: for the issue owner, every step has a source: set the dates and commit to the plan.
- `RXIR-9502`: Press 2's maintenance slot went to a rush order and was never moved. Proposal: for the issue owner, every step has a source: set the dates and commit to the plan.
- `RXIR-9503`: Two forklift licences lapsed because the renewal spreadsheet was not checked. Proposal: for the issue owner, every step has a source: set the dates and commit to the plan.
- `RXIR-9504`: Two people can key a time sheet correction and approve it themselves since the upgrade. Proposal: for the issue owner, every step has a source: set the dates and commit to the plan.
- `RXIR-9505`: Price changes take effect the day they are keyed, before approval; nothing like it has been fixed before. Proposal: for the issue owner, no past plan fits a step: write it, then set the dates and commit.
- `RXIR-9199`: the system holds no such plan request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The issue owner writes any step no past plan fits, sets the dates and commits to the plan. The agent decides nothing, writes to no one and changes nothing.
