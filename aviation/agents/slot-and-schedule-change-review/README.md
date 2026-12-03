# Slot and Schedule Change Review

Reviews one schedule change request against its slots, curfews, connections and aircraft rotation, for the network planning manager, from the records operations control keeps.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The network planning manager asking for one change request, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the change request with its six constraints measured |
| Changes | Saves a draft schedule change review on the change request. It moves no flight and files no slot |

## What it does

- Reads one schedule change request: the flight, the stations, the old and the new departure, the slots confirmed, the connections it feeds and the aircraft's next departure.
- Gives six rows, always in the same order: the slot at each station, the curfew at each station, the connections at the home base and the aircraft rotation.
- Takes a movement exactly at a curfew's end as allowed, and a connection exactly on the minimum connection time as holding.
- Marks the rotation cannot tell when no aircraft is assigned.
- Saves the review as a draft and proposes what the network planning manager looks at first.

## What it does not do

- Move, add or cancel a flight, or change the schedule.
- File, swap or give back a slot.
- Weigh the commercial reason for a change.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft schedule change review. For the network planning manager. Not a schedule change or a slot filing.", a five-column table (the first column is # and the fifth is called Mark) with one row for each constraint, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Slot and Schedule Change Review".
- **The form.** One field, "Schedule change request": the change request's id, such as SCH-0000.
- **What else starts it.** Another system can start it by a call with the change request's id, for example when network planning raises one.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `SCH-6101`: a twenty-minute move with every constraint kept.
- `SCH-6102`: the arrival slot still at the old time; a change that breaks a constraint.
- `SCH-6103`: an arrival at 23:20 into a curfew from 23:00; a change that breaks a constraint.
- `SCH-6104`: one connection of 35 minutes against 45, one of exactly 45; a change that breaks a constraint.
- `SCH-6105`: a departure at exactly 06:00 and no aircraft; a schedule record to complete.
- `SCH-6199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The network planning manager decides whether the change goes ahead, files or gives back any slot, and has an aircraft assigned where none is.
