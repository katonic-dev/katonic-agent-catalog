# Contractor Permit to Work Check

Sets a contractor's request for a permit to work against the isolation records and the contractor's competency records, check by check, so that the permit issuer sees at once whether anything stands in the way of issue: each point of isolation locked off and earthed, the permit holder authorised for the voltage, each worker's cards in date for the work on the planned start, and the method statement approved. It flags each gap. It issues no permit and applies no isolation.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A contractor's permit request arriving, or a member of the control team |
| How people meet it | Work Room, Automations, or a call from the assets system |
| Reads from | The utility's assets system: the request with each check measured against the isolation and competency records, in one read |
| Changes | Saves a draft permit check. The draft issues no permit and leaves the request as it was |

## What it does

- Reads the request, every time. One read gives the request as received (the contractor, the work, the place, the voltage, the planned start, the points of isolation, the permit holder, the workers, the competencies the work needs and the method statement) and one check for each point of isolation, the permit holder, each worker and the method statement, each with the permit rule, a standing and a sentence.
- Writes one row for each check, in the order the system gives them. The mark is the system's standing: in place, gap or cannot be told.
- Flags a point of isolation with no record, or not locked off or not earthed; a permit holder's card that has expired; a worker without a card for a competency the work needs. A card that expires on the planned start is in date that day.
- Where a person's competency record is not held, says it cannot be told and names it as the record to settle.
- Saves the check as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Issue, refuse or sign a permit, or apply or remove an isolation.
- Change a request, an isolation record or a competency record.
- Say that the work is safe to start, or assume a card or an isolation the records do not hold.

## What you set up

- No model: the workflow has no model step.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `PRQ-5101`, Hatherby Line Services at Kiln Street: every check in place; CW-1103's first aid card expires on the planned start and is in date that day. Proposal: no gap found.
- `PRQ-5102`, Brannock Cabling at Weir Lane: ISL-6103 is not earthed and no isolation is recorded at FUS-1222. Proposal: a gap to close before issue.
- `PRQ-5103`, Orrin Tree and Line at Cooper's Yard: the permit holder's authorised person card expired on 2 Nov 2026, and CW-1106 holds no card for tree work near live lines. Proposal: a gap to close before issue.
- `PRQ-5104`, Saltings Electrical at Saltings Road: no competency record of CW-1109 is held. Proposal: a record to settle first.
- `PRQ-5199`: the system holds no such request. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The permit issuer decides whether the permit is issued and has each gap closed first. The agent decides nothing and changes nothing.
