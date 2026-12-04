# KPI Movement Breakdown

Reads a metric's monthly series by region and channel and prepares the breakdown of its change between two months against the rules DT-KM-1 to DT-KM-4, so that the analyst explains it from a complete picture: the total change, each region's and each channel's share of it, largest first, and the members that moved against the total, each with the sentence of the company's reporting and metrics system. It states contribution, not cause.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when someone asks why a metric moved between two months |
| How people meet it | Work Room, Automations, with the form; the analyst reads the result |
| Reads from | The company's reporting and metrics system: the movement request as asked, with the metric's monthly series by region and channel and the breakdown the system worked out, in one read |
| Changes | Saves a draft KPI movement breakdown. The request is unchanged and not answered; no explanation is written and nothing is sent. |

## What it does

- Reads the movement request, every time. One read gives the request as asked (the metric and the two months) and what the system worked out: one standing and one sentence for each rule of the breakdown.
- Writes one row for each rule, DT-KM-1 to DT-KM-4, with the system's sentence and its standing as the mark. It works out no figure or share of its own.
- Gives the total change as a figure and a percentage, and treats a change of exactly 0.5% as a movement.
- Gives each region's and each channel's change and share of the total, largest first, and says where one member carries half of it or more.
- Names the members that moved against the total.
- Saves the KPI movement breakdown as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Say why the metric or a member moved.
- Work out a share of a flat change.
- Send the breakdown to anyone.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft KPI movement breakdown. For the analyst. Not sent.", a five-column table (#, Rule, What the series shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "KPI Movement Breakdown".
- **The form.** One field, "Movement request": the movement request's id.
- **What else starts it.** A webhook. When someone asks the reporting and metrics system why a metric moved between two months, the arrival `movement-asked` calls the workflow's webhook with the movement request's id. On the simulated company, `POST /admin/simulate/movement-asked` makes one arrive, numbered from `DTKM-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTKM-201`: Net revenue up 3.6% from one month to the next, most of it North, with South down. Proposal: for the analyst, write the explanation, naming the members that moved against the total.
- `DTKM-202`: Orders down 2.3%, all of it online, with trade and the West up. Proposal: for the analyst, write the explanation, naming the members that moved against the total.
- `DTKM-203`: Net revenue all but unchanged between two months: flat, and not broken down. Proposal: for the analyst, the change is flat: say so, and break down no share of it.
- `DTKM-204`: Orders up exactly 0.5%: a movement, spread across the regions. Proposal: for the analyst, write the explanation, starting from the member that carries most of the change.
- `DTKM-499`: the system holds no such movement request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analyst writes the explanation and decides what to say of the cause. The agent decides nothing, writes to no one and changes nothing.
