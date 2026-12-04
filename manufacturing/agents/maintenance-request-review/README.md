# Maintenance Request Review

When a maintenance request is raised, sets out from the records of the company's CMMS what the maintenance planner needs before accepting it: the asset and its criticality, the three details a request records (symptom, production impact, safety concern), the open work orders and requests on the same asset as possible duplicates, the asset's work orders in the year before, and the priority the rules propose, each against the rules MX-1 to MX-6. So the planner starts from one review. It accepts nothing and raises no work order.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A maintenance request being raised, or a maintenance planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's CMMS: the maintenance request as held, and the system's row for the asset, each detail, the duplicates, the history and the priority, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft request review. The draft accepts nothing and leaves the request and the work orders as they were |

## What it does

- Reads the request, every time. One read gives the request as held and what the CMMS worked out: seven rows, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for the asset, each detail, the duplicates, the history and the priority, in the system's order, with the system's sentence and its standing as the mark.
- Says which details are missing, and guesses none.
- Names each open work order and open request on the same asset as a possible duplicate, and judges none.
- Gives the priority the rules propose, or says it cannot be told.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: check the possible duplicate first; details missing, ask the requester; or ready to accept at the proposed priority.

## What it does not do

- Accept, decline or merge a request.
- Raise, change or close a work order.
- Set a priority.
- Say what caused a fault or how to repair it.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the CMMS's fields and sentences.
- The company's CMMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft request review. For the maintenance planner. Not accepted.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Maintenance Request Review".
- **The form.** One field, "Maintenance request": the request's id.
- **What else starts it.** A webhook. When a maintenance request is raised, the arrival `maintenance-request-raised` calls the workflow's webhook with the request's id. On the simulated company, `POST /admin/simulate/maintenance-request-raised` makes one arrive, numbered from `MNR-5470`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `MNR-5401`: a warm-up alarm on the horizontal machining centre AST-5002, running reduced: every detail recorded, no duplicate, priority 2. Proposal: ready to accept at the proposed priority.
- `MNR-5402`: the moulding press AST-5006 already has the open work order MWO-5104 for the lower platen heater band. Proposal: check the possible duplicate first.
- `MNR-5403`: the test rig water pump AST-5010 already has the open request MNR-5411. Proposal: check the possible duplicate first.
- `MNR-5404`: the coolant pump request records no production impact, so no priority can be proposed. Proposal: details missing: ask the requester.
- `MNR-5405`: oil on the floor near the press bay, with a safety concern and no asset named: priority 1, the rest cannot be told. Proposal: details missing: ask the requester.
- `MNR-5406`: the overhead crane hoist brake slips under load, line stopped, with a safety concern: priority 1. Proposal: ready to accept at the proposed priority.
- `MNR-5499`: the system holds no such maintenance request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner accepts or declines the request, sets its priority and asks the requester for what is missing. The agent decides nothing, accepts nothing and raises no work order.
