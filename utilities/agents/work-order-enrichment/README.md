# Work Order Enrichment

For a work order, gathers what the utility's records hold, so that the planner starts with the whole picture: the asset and its history, the crew's skills against the skills the work needs, the materials in stock at the crew's depot, the switching plan the work needs and the outage it came from. It schedules nothing and assigns no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A work order arriving, or being handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's assets system: the work order with its asset, crew, materials, switching plan and outage, in one read |
| Changes | Saves a draft summary. The draft leaves the work order's status and crew as they were |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026 and published. Passes every test the workflow answers five runs in a row; not yet started from Automations or by its trigger |

## What it does

- Reads the work order, every time. One read gives the work order, its asset from the asset register or the network model, earlier work orders on the asset, the crew with the skills it lacks, each material with the stock at each depot and the shortfall at the crew's depot, the switching plan or the sentence that one is needed, the outage it came from, and the system's standing for each point.
- Writes one row for each point the system checks (the asset, the crew's skills, the materials, the switching plan and, where there are any, the earlier work orders), with the system's sentence and its standing as the mark: ready, not met, not stated, worth a look or disagree.
- Gives a pole's condition as the asset register words it, and earlier work on the same asset with the crew's notes.
- Gives a shortfall as the system works it out, with the stock at each depot. Stock at another depot is not counted for the crew's depot.
- Shows both where the work order names an asset no register holds, and chooses neither.
- Gives the outage the work order came from in the system's sentence, and never gives that outage's cause as the reason for the work.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the planner, ready to schedule; for the planner, a point to settle first; or back to the requester.

## What it does not do

- Schedule work, assign or change a crew, or order, reserve or move stock.
- Name a switching plan for the work order, or change or close a work order.
- Say a crew can do work its skills do not cover, or that a material is in stock where the system says it is short.
- Guarantee the same words on every run. The summary is a draft for the planner. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the outage or the network system: the work order's read already returns the outage, the switching plan and the network asset.
- The Outage and field desk, which sends the work order's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `WO-9001`: a new cross-arm and tree clearance at pole `PL-3307`, raised from `OUT-7004`. Crew and materials ready. The work needs isolation and names no switching plan: not stated. Two earlier work orders on the pole are worth a look. Proposal: a point to settle first.
- `WO-9002`: a bushing on `TX-641`. The crew `CRW-22` holds cable jointing and lacks transformer fitting: not met. Proposal: a point to settle first.
- `WO-9003`: a repair clamp on the burst main `WM-804`. None in stock at any depot, short by 1: not met. Proposal: a point to settle first.
- `WO-9004`: an inspection of pole `PL-3399`, which no register holds. The work order and the register disagree. Proposal: back to the requester.
- `WO-9005`: a thermal survey of the fuse `FUS-1312`, from the ground, with no material needed. Every point ready. Proposal: ready to schedule.
- `WO-9099`: the system holds no such work order. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The planner schedules the work, assigns the crew and orders stock. Where the work order and a register disagree, it goes back to the requester. The agent decides nothing and changes nothing.
