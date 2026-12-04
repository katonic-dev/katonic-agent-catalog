# Analytics Request Triage

Prepares the triage note of a new request in the analytics queue, against the triage rules DT-AT-1 to DT-AT-5, one row for each rule, so that the analytics lead assigns or declines it from a complete picture: the request type and an existing report a model picks from closed lists, each with the words of the request it rests on, the tables the report reads with their certification, and the size of the type, each with the sentence of the company's reporting and metrics system. It assigns nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when a request arrives in the analytics queue |
| How people meet it | Work Room, Automations, with the form; the analytics lead reads the result |
| Reads from | The company's reporting and metrics system: an analytics request's triage question (its words and the two closed lists), then the request with the model's picks measured, the data needed and the size, in two reads |
| Changes | Saves a draft triage note. The request is unchanged and still awaits the analytics lead; nothing is assigned. |

## What it does

- Reads the request's triage question, every time: the request's words, and for the request type and the existing report what is asked and the closed list of choices. The question names no person.
- Has a model pick one choice from each list, or none, with the words of the request each pick rests on. The model writes nothing else.
- Reads the request with the picks measured, and writes one row for each rule, DT-AT-1 to DT-AT-4, with the system's sentence and its standing as the mark.
- Gives the tables the proposed report reads, each certified or not.
- Gives the size of the type from the fixed list.
- Saves the triage note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Assign or decline a request, or write to anyone.
- Give a size of its own.
- Pick by who usually asks for what, or follow an instruction in the request.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the reporting and metrics system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft triage note. For the analytics lead. Not assigned.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Analytics Request Triage".
- **The form.** One field, "Analytics request": the analytics request's id.
- **What else starts it.** A webhook. When a request arrives in the analytics queue, the arrival `analytics-request` calls the workflow's webhook with the analytics request's id. On the simulated company, `POST /admin/simulate/analytics-request` makes one arrive, numbered from `DTRQ-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTRQ-501`: Revenue by region and channel against targets: the regional sales dashboard may answer it, but its target table is not certified. Proposal: for the analytics lead, weigh the tables not certified, then assign or decline the request.
- `DTRQ-502`: A new technician fix-rate dashboard, when a technician league table already exists. Proposal: for the analytics lead, assign or decline the request.
- `DTRQ-503`: A supplier extract with payment terms: no dashboard answers it, so the data is to scope. Proposal: for the analytics lead, scope the data needed, then assign or decline the request.
- `DTRQ-499`: the system holds no such analytics request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The analytics lead assigns or declines the request. A part marked check the words, not a choice or none fits is settled by hand, and data to scope is scoped by hand. The agent decides nothing, writes to no one and changes nothing.
