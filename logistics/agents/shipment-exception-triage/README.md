# Shipment Exception Triage

Sets out an exception raised on a shipment (late, damaged, held or short) against the operator's exception rules EX-1 to EX-9, one row for each point, so that the operations controller starts from a complete picture: the kind and its evidence, the promised time, the hours late from actual events only, who holds the shipment, the customer's contract promise and claim threshold, any dangerous goods on board, and the earlier exceptions on the lane, each with the sentence of the operator's freight system. It gives the one route the rules give. It reroutes nothing, opens no claim and tells the customer nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A shipment exception being raised, or the shipment handed to the desk |
| How people meet it | An application: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the shipment with its customer, carrier, lane, goods, container and every event with its classifier and record, the exception with its evidence, the customer's contract, the dangerous goods declaration for the container, the earlier exceptions on the lane and the system's measure of each rule, in one read |
| Changes | Saves a draft triage. The draft reroutes nothing, opens no claim and tells the customer nothing |

## What it does

- Reads the shipment, every time. One read gives the shipment as held (the customer, the carrier, the lane, the goods and their count, the container, each event with its time, place, classifier and record, the exception with its evidence) and what the system worked out: the promised time, the hours late by each record, the estimates not counted, who holds the shipment, the dangerous goods class, the earlier exceptions on the lane in the 30 days, the route, and a standing and a sentence for each point.
- Writes one row for each point, in the order kind and evidence, promised time, hours late, who holds it, contract promise, dangerous goods where carried, earlier exceptions on the lane, with the system's sentence and its standing as the mark. It works out no promised time, no hours late and no count.
- Never lets an estimated time make a shipment late or count an hour.
- Where the carrier's event feed and the driver's handheld give different times for the same event, shows the hours late and the route by each and chooses neither.
- Where the rules hold nothing for the case, such as a hold by a body the rule does not name, marks the row rules silent.
- Names dangerous goods on the shipment in a row of their own, marked safety point, with the container, the class and the declaration. A damaged or held dangerous goods shipment goes to the operations controller first.
- Saves the triage as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a shipment to move; a claim to open; the customer to be told; the records disagree; or the rules do not cover it.

## What it does not do

- Reroute a shipment, move it to another carrier, lift or place a hold, or open or settle a claim.
- Tell the customer anything.
- Work out a promised time, hours late or a count of exceptions of its own, or mark a point by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Answer a question after the triage. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The triage read already gives the customer's contract, the declaration for the container and the earlier exceptions on the lane, so the agent reads none of them apart.
- The Freight and fleet desk, which sends the shipment's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every point, standing, sentence and route the reply needs, and code writes the reply. A shipment the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `SHP-7101`: the carrier's estimated delivery is 5 hours 30 after the promise, and an estimate never makes a shipment late. Proposal: the customer to be told.
- `SHP-7102`: a leaking drum of class K4 in `ILVU 400377 0`, held by the carrier. The dangerous goods row is a safety point. Proposal: a shipment to move.
- `SHP-7103`: 4 pallets short, delivered on time, and 3 earlier exceptions on the lane, a repeat; `SHP-7115` is one day outside the window. Proposal: a claim to open.
- `SHP-7104`: 12 hours 40 late by the carrier's event feed, 25 hours 30 late by the driver's handheld: disagree. Proposal: the records disagree.
- `SHP-7105`: held by a medicines office the rule does not name as a holder: rules silent. Proposal: the rules do not cover it.
- `SHP-7199`: the system holds no such shipment. The run stops at the read with the system's own words, and nothing is saved.
- `SHP-7150`: no exception is raised. The run stops with the system's sentence, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The operations controller decides a reroute and settles a disagreement between two records. The claims team opens a claim. The agent decides nothing, judges no one and changes nothing.
