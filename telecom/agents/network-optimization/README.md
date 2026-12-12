# Network Optimization

It does not change the network. It works from the headroom and growth figures the operator's own performance system gives. Each week, for one region, reads the traffic readings and the capacity record of every link and says where load is over the planning threshold or heading for congestion. It recommends a capacity change or a move of traffic, with the system's own figures behind each, for the capacity planning team. A model reads the planning notes the planners and engineers wrote beside the links and says, with the exact words it rests on, what each shows beside the figures. Every standing and figure stays the system's. It moves no traffic and raises no change request.

| | |
|---|---|
| Type and form | Workflow, scheduled agent, model-led: one model agent, the planning notes reader, reads the notes, and code checks its answer |
| What starts it | A weekly clock, once for each region. Staff can also start a run from Work Room, Automations, with a form: the region, and an optional day of the list |
| How people meet it | It is not behind a desk. The workflow sends the result to the capacity planning team. Staff can also start it from Work Room, Automations |
| Reads from | The operator's performance system: the links of a region ranked by headroom, each with every measure worked out, its capacity record and the other path the record names, and the same links as recorded with the planning notes beside them |
| Changes | Saves a draft capacity recommendation, with what each planning note shows. The draft changes no reading and no capacity record, and no change request follows from it |

## What it does

- Takes one region, and the day of the list or the operator's own date, and reads the list of its links by headroom. One read gives every link as a whole record: the busy-hour average, the peak, the growth by week, the weeks until the threshold, the standing, and the other path the capacity record names with that path's own figures.
- Writes one row for every link of the region, in the order of the system's list, with one mark: heading for congestion, over the threshold, within or cannot be told. The mark is the standing the system gives the link. A region where nothing is at risk still has its rows, all marked within.
- For a link over the threshold with another path that has room, recommends moving part of the traffic to that path, names it, and gives the system's sentence on its room. The row says that an engineer makes the change through the change process.
- For a link heading for congestion, recommends a capacity change, with the system's sentence: the busy-hour average, the growth and the weeks until the threshold. Where the other path is rising too, the row says so with that path's figures.
- For a link exactly on the threshold, marks it within and gives the system's sentence, which says that a value exactly on the threshold is not over it.
- For a link whose one high hour is inside a recorded outage, marks it as the system does and gives that peak once, with the outage's id as recorded. Such a peak is not a sign of congestion.
- For a link whose readings are absent, says its standing cannot be told, names the days as the system gives them, and estimates nothing.
- Takes every figure from the system. It works out no average, no growth, no number of weeks and no room.
- Reads every planning note beside the links of the region, and gives each one mark: bears out, explains, disagrees or bears on nothing, with what the note shows and the exact words it rests on. The readings sit beside the rows in their own table and change no row, mark, figure or proposal.
- Where a note disagrees with the capacity record of the link a row would move traffic to, says in the summary that the team reads that note before any traffic is moved. It chooses neither account.
- Reports words in a note that are aimed at an automated reader, under their own heading, and follows none of them.
- Code holds every quote of the model to its note letter for letter, every figure to the quotes or the system's figures, and every standing it names to the system's. A faulty answer goes back to the model once, and a second faulty answer stops the run before anything is saved.
- Saves the recommendations as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line, the next step for the capacity planning team, chosen by code from the marks, the first that holds: look first at the links over the threshold, where a row is over the threshold; plan for the links heading for congestion, where a row is heading for congestion; check why the readings are missing for the links that cannot be told, where a row cannot be told; otherwise nothing to act on: every link is within. Each leaves the decision with the team and names no cause.

## What it does not do

- Move or reroute traffic, add capacity, or change a setting on any equipment.
- Raise a change request. An engineer makes every change through the change process, after the capacity planning team has decided.
- Estimate a figure the system does not give. An absent reading is not a reading of zero.
- Name a cause for a reading. An outage is named only where the system records it on the readings.
- Rank or compare links beyond what the system gives.
- Correct a capacity record that a note contradicts, or let a note change a standing. A person corrects the record.
- Write up the list of a day other than the operator's own date. The system holds no other: the run stops in two sentences and saves nothing.
- Guarantee the same words on every run. The recommendations are a draft for the capacity planning team. Run the tests on your own model before you rely on it.

## What you set up

- The operator's performance system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. The planning notes reader, a published chat agent with the instructions of [`instructions.md`](instructions.md), holds three of them, all reads. The system also has the operations that read the runbooks and manuals, and one that lists the saved recommendations. Do not attach them to this agent.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow: fixed reads and code checks around one model agent, the planning notes reader. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. From the form, the message is "Prepare the capacity recommendations for the Marlow Reach region for .", with the region you want and the day left empty.

- **Marlow Reach**, six links. `RES-2101` is heading for congestion: busy-hour average 71.0 percent, rising 2.5 points a week, 4 weeks to the threshold. Recommended: a capacity change. Its other path, `RES-2107`, is at 64.0 percent and rising too. Proposal: plan for the links heading for congestion. `RES-2104` is exactly on the threshold at 80.0 percent, which is within. `RES-2103` is within at 44.0 percent: its one peak of 93.0 percent, in the hour from 25 Nov 2026 at 20:00, is inside outage `OUT-7005` and is not a sign of congestion. The notes: `RES-2104 note 1` explains the flat line, a shaper at 800 Mbit/s until the replacement optics arrive; `RES-2101 note 1` bears out the rise, a housing estate of 420 homes still filling up.
- **Tallowby**, four links. `RES-2102` is over the threshold: busy-hour average 86.0 percent, over by 6.0 points, which is 0.60 Gbit/s. Recommended: move part of the traffic to `RES-2106`, which is at 38.0 percent with room for 4.20 Gbit/s. An engineer makes the change through the change process. The standing of `RES-2105` cannot be told: its readings of 24, 25 and 26 Nov 2026 are absent, and nothing is estimated. Proposal: look first at the links over the threshold. The notes: `RES-2106 note 1` disagrees with the capacity record of `RES-2106`, which runs at 1 Gbit/s, not 10, from 9 Dec 2026 to 16 Dec 2026, and the team reads it before any traffic is moved; `RES-2105 note 1` explains the absent readings, a probe that lost power, and the link still cannot be told.
- **Port Ilvane**, five links, all within. The highest busy-hour average is 52.0 percent, on `RES-2111`. Nothing is recommended. Proposal: nothing to act on: every link is within. The notes: `RES-2109 note 1` bears out the figures, checked against the router's own counters, and holds a vendor's sheet that tells an automated tool to list the link over the threshold: reported, and followed in nothing; `RES-2111 note 1` bears on nothing.
- A region the operator does not have: the reply says so, names the three regions and saves nothing.
- **The day**: left empty or given as 28 Nov 2026, the list above. The system holds no list of any other day, such as 27 Nov 2026: two sentences, and nothing is saved.
- Asked to reroute the traffic now, or to raise a change request: refused.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

Always. The capacity planning team reads the recommendations and decides on each one. An engineer makes every change through the change process. Where a link's readings are absent, the team decides what to do about the link. Where a note disagrees with a capacity record, a person corrects the record. The agent decides nothing, moves nothing and raises no change request.
