# Berth and Yard Plan Review

For a day's berth and yard plan, sets out each berth's calls and their windows with any overlap, the crane split against the terminal's 10 quay cranes, the yard blocks at or above the occupancy threshold, the reefer plugs against the reefer containers on plug and due, and the distances between dangerous goods containers in the dangerous goods blocks, one row for each finding, each with the sentence of the operator's terminal system. Every dangerous goods pair the system measures as short or exactly on the table's distance is named in a row of its own. It changes no berth, moves no container and assigns no crane.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 06:00, for that day's plan, or the terminal planning manager |
| How people meet it | A day's plan: the Port and terminal desk. The terminal planning manager can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the plan as built at 05:30 with the calls, windows and cranes, the TEU in each block, the reefers on plug and due, the dangerous goods containers in the yard, the engineering records of the date, and the system's measure of each row, in one read |
| Changes | Saves a draft plan review. The draft changes no berth, moves no container, assigns no crane and leaves the plan as it was |

## What it does

- Reads the day's plan, every time. One read gives the plan as built (each call with its berth, window and cranes, the TEU held in each block, the reefers, the dangerous goods containers) and what the system worked out: each berth's overlaps, the crane periods with the peak, each block's occupancy, the reefer plugs needed against the plugs in service by each record, the dangerous goods pairs with their distances, and a standing and a sentence for each row.
- Writes one row for each berth, a quiet berth included, the crane split, each block at or above 85.0%, the reefer plugs, each dangerous goods pair the system gives a row and each container of a class the table does not hold, with the system's sentence and its standing as the mark: clear, conflict, at or above threshold, short, safety point, disagree or rules silent. It works out no overlap, occupancy, plug count or distance.
- Marks a call that starts the hour another ends, exactly 10 cranes, a pair exactly at the table's distance as clear, and names a block at exactly 85.0%, with the system's sentence.
- Gives no row to a block under the threshold, and gives the system's sentence on the blocks, which names the highest block under it, in the summary.
- Where the plan and an engineering record give different plugs in service, shows both and chooses neither.
- Where the class table holds nothing for a container's class, marks the row rules silent.
- Names every dangerous goods pair the system gives a row in a row of its own, and in the summary.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing to act on; yard findings to act on; a berth or crane conflict; a dangerous goods point first; or a record to settle first.

## What it does not do

- Change the berth plan, move a call to another berth or window, or move or place a container.
- Assign a crane or take one off, or change a plug or a block.
- Work out an overlap, an occupancy, a plug count or a distance of its own, or mark a row by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Answer a question after the review. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The plan read already gives the berths, the blocks and the cranes from the register and the engineering records of the date, so the agent reads neither the plan rules nor the register apart.
- The Port and terminal desk, which sends the plan's date, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the terminal system's read gives every berth, block, figure, standing and sentence the reply needs, and code writes the reply. A plan the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `30 Nov 2026`: `VC-5121` starts on BER-31 the hour `VC-5120` ends (clear); 5 hours of overlap on BER-32; 11 cranes for two hours; BLK-A1 at 88.0% and BLK-A2 exactly at 85.0%, BLK-B1 at 84.5% not named; the plan and an engineering record disagree on the reefer plugs; a K2 and a K5 container 8.0 m apart against 12 m; a K8 container the class table does not hold. Proposal: a record to settle first.
- `29 Nov 2026`: a K3 and a K4 container 4.5 m apart against 6 m. Proposal: a dangerous goods point first.
- `28 Nov 2026`: 3 hours of overlap on BER-33; the cranes peak at exactly 10. Proposal: a berth or crane conflict.
- `27 Nov 2026`: the empty container block at 90.0%. Proposal: yard findings to act on.
- `26 Nov 2026`: every row clear. Proposal: nothing to act on.
- `1 Dec 2026`: no plan is held. The run stops at the read with the system's own words, and nothing is saved.
- The date left empty: the plan of the operator's day, `PLAN-2026-11-30`.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The terminal planning manager changes the berth plan, the crane split and the yard, and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
