# Work Order Enrichment

For a work order, gathers what the utility's records hold, so that the planner starts with the whole picture: the asset and its history, the crew's skills against the skills the work needs, the materials in stock at the crew's depot, the switching plan the work needs and the outage it came from. It schedules nothing and assigns no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A work order arriving, or being handed to it |
| How people meet it | An application: the Outage and field desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's assets system: the work order with its asset, crew, materials, switching plan and outage, in one read |
| Changes | Saves a draft summary. The draft leaves the work order's status and crew as they were |
| State | Written. Not yet built on a cluster |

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

- A model for the Reasoning tier.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent needs nothing from the outage or the network system: the work order's read already returns the outage, the switching plan and the network asset.
- The Outage and field desk, which sends the work order's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_work_order_summary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft work order summary. For the planner. Not issued.", a five-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Work Order Enrichment (automation)".
- **The form.** One field, "Work order": the work order's id.
- **What a run does.** One work step hands the agent the message "Prepare the summary of work order" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a work order arrives at the utility, the arrival `work-order` calls the workflow's webhook with the new work order's id. On the invented utility, `POST /admin/simulate/work-order` makes one arrive, numbered from `WO-9051`. Such a work order has every point ready.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the utility holds after each, and one real start by the arrival.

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
