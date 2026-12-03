# Vegetation Work Prioritisation

For a vegetation patrol of an overhead feeder, ranks the spans for cutting, so that the vegetation manager sees at once which spans come first and why: the clearance the patroller measured on each span, the tree faults recorded on it, and the one vegetation rule the utility's assets system applies with its band and rank. It raises no work order and books no crew.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A vegetation patrol being closed, or a member of the vegetation team |
| How people meet it | Work Room, Automations, or a call from the assets system |
| Reads from | The utility's assets system: the patrol with each span measured, its tree faults counted and its rank worked out, in one read |
| Changes | Saves a draft cutting list. The draft raises no work order and leaves the patrol as it was |

## What it does

- Reads the patrol, every time. One read gives the patrol as closed (the feeder, the region, who patrolled and when, and each span with its place, clearance, species and the customers behind it) and, for each span, the system's measures with a sentence: its clearance, its tree faults counted over the 24 months to the utility date with an earlier one listed and not counted, the one vegetation rule that applies, its standing and its rank.
- Writes one row for each span: the ranked spans in the cutting order, then the spans with no cut needed, then the spans not measured. The mark is the system's standing: priority 1, priority 2, priority 3, no cut needed or cannot be told.
- Puts vegetation within 0.5 m of the conductor first whatever the fault history, lifts a span under 1.5 m with a tree fault in the 24 months to priority 1, and gives the system's sentence where an older fault, or a fault on a span of 1.5 m or more, lifts nothing.
- Where a span has no clearance measured, gives no rank and names it as the span to measure first.
- Saves the cutting list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the cutting list is ready, or a span to measure first.

## What it does not do

- Raise, plan or change a work order, book a cutting crew, or change a span or the patrol.
- Move a span up or down the order by its own reading of a species, a note or a fault.
- Fill in a clearance or a fault the records do not hold.

## What you set up

- No model: the workflow has no model step.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The patrol's read already gives each span's tree faults and rule, so the agent reads neither the fault records nor the vegetation rules apart.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

The workflow has no model step: the utility's read gives every figure, rank and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `VGP-2101`, Orchard Gate feeder: SPN-1312 (exactly 1.5 m) and SPN-1313 (2.2 m) priority 3 under VG-4, SPN-1311 and SPN-1314 no cut needed. Proposal: the cutting list is ready.
- `VGP-2102`, Quayside feeder: SPN-1111 (0.3 m) and SPN-1112 (exactly 0.5 m) priority 1 under VG-1, SPN-1113 priority 2, SPN-1114 (exactly 3.0 m) no cut needed.
- `VGP-2103`, Mill Cross feeder: SPN-1211 (1.3 m, faults VFT-3101 and VFT-3102) priority 1 under VG-2; SPN-1213 stays priority 2 (VFT-3103 is before the 24 months); SPN-1214 stays priority 3 (a fault does not lift a span of 2.8 m).
- `VGP-2104`, Tanner Row feeder: SPN-1222 has no clearance measured, so it is cannot be told under VG-6. Proposal: a span to measure first.
- `VGP-2199`: the system holds no such patrol. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The vegetation manager decides what is cut and when, raises the work and has an unmeasured span measured. The agent decides nothing and changes nothing.
