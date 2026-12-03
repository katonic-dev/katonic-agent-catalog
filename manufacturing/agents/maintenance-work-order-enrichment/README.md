# Maintenance Work Order Enrichment

For a maintenance work order, sets out from the company's CMMS the job pack a technician needs before the job is scheduled: the asset with its criticality and whether it is safety-critical, the earlier work orders with the same failure code in the last 90 days, each spare part against the stock on hand, a permit for each hazard, issued and valid on the planned day, and the isolation points, against the rules MW-1 to MW-6. So the maintenance planner starts from one page. It schedules nothing, issues no permit and reserves no part.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A maintenance work order being raised, or a maintenance planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's CMMS: the work order as held, and the system's row for the asset, the history, each part, each permit and the isolation, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft job pack. The draft schedules nothing, issues no permit, reserves no part and leaves the work order as it was |

## What it does

- Reads the work order, every time. One read gives the work order as held and what the CMMS worked out: the asset, the history, each part, each permit and the isolation, the headline, who decides and the proposal the rules give.
- Writes one row for each in the system's order, with the system's sentence and its standing as the mark: recorded, repeat, no repeat, in stock, short, issued, not issued or cannot tell.
- Gives the earlier work orders with the same failure code as the system lists them, and marks a repeat failure only as the system counts it.
- Treats a permit that runs to the planned day as one that holds it, as the system does.
- Says that the isolation cannot be told where the CMMS records no isolation point, and names none.
- Saves the job pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: not ready to schedule; cannot tell, isolation points missing; ready, with a repeat failure to look at; or ready to schedule.

## What it does not do

- Schedule the job, assign a technician or change the planned day.
- Issue, extend or sign a permit, or reserve or order a part.
- Name a cause of the fault, a repair method or an isolation point the CMMS does not hold.
- Work out a count of days or a quantity of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the CMMS's fields and sentences.
- The company's CMMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft job pack. For the maintenance planner. Not issued.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Maintenance Work Order Enrichment".
- **The form.** One field, "Maintenance work order": the work order's id.
- **What else starts it.** A webhook. When a work order is raised, the arrival `maintenance-work-order-raised` calls the workflow's webhook with the work order's id. On the simulated company, `POST /admin/simulate/maintenance-work-order-raised` makes one arrive, numbered from `MWO-5170`, with no permit yet.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `MWO-5101`: A new spindle belt on the CNC lathe: the belt in stock, isolation permit PTW-5301 issued, MWO-5113 outside the 90 days. Proposal: ready to schedule.
- `MWO-5102`: A new relief valve on the safety-critical pump test rig: none on hand, short by 1. Proposal: not ready to schedule.
- `MWO-5103`: A fan bearing at height with hot work: PTW-5303 for work at height is issued, PTW-5304 for hot work is only requested. Proposal: not ready to schedule.
- `MWO-5104`: A heater band on the moulding press, the third with failure code HB-FAIL: MWO-5111 and MWO-5112 fall in the 90 days. PTW-5305 runs to the planned day and holds it. Proposal: ready, with a repeat failure to look at.
- `MWO-5105`: Press cylinder seals on the valve assembly press: the CMMS records no isolation point for AST-5007. Proposal: cannot tell, isolation points missing.
- `MWO-5199`: the system holds no such maintenance work order. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner decides when the job is scheduled and who does it, and arranges the parts and permits that are not ready; permits are issued by the permit issuer. The agent decides nothing, issues nothing and changes nothing.
