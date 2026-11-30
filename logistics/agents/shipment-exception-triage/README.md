# Shipment Exception Triage

Sets out an exception raised on a shipment (late, damaged, held or short) against the operator's exception rules EX-1 to EX-9, one row for each point, so that the operations controller starts from a complete picture: the kind and its evidence, the promised time, the hours late from actual events only, who holds the shipment, the customer's contract promise and claim threshold, any dangerous goods on board, and the earlier exceptions on the lane, each with the sentence of the operator's freight system. It gives the one route the rules give. It reroutes nothing, opens no claim and tells the customer nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A shipment exception being raised, or the shipment handed to the desk |
| How people meet it | A shipment exception: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the shipment with its customer, carrier, lane, goods, container and every event with its classifier and record, the exception with its evidence, the customer's contract, the dangerous goods declaration for the container, the earlier exceptions on the lane and the system's measure of each rule, in one read |
| Changes | Saves a draft triage. The draft reroutes nothing, opens no claim and tells the customer nothing |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The triage is a draft for the operations controller. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The triage read already gives the customer's contract, the declaration for the container and the earlier exceptions on the lane, so the agent reads none of them apart.
- The Freight and fleet desk, which sends the shipment's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_exception_triage` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft shipment exception triage. For the operations controller. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Point cell names the point and is never a dash) with one row for each point the system measures, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Shipment Exception Triage (automation)".
- **The form.** One field, "Shipment": the shipment's id.
- **What a run does.** One work step hands the agent the message "Triage shipment exception on" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When an exception is raised on a shipment, the arrival `shipment-exception` calls the workflow's webhook with the shipment's id. On the invented operator, `POST /admin/simulate/shipment-exception` makes one arrive, numbered from `SHP-7170`, with its times on the operator date after 06:00.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `SHP-7101`: the carrier's estimated delivery is 5 hours 30 after the promise, and an estimate never makes a shipment late. Proposal: the customer to be told.
- `SHP-7102`: a leaking drum of class K4 in `ILVU 400377 0`, held by the carrier. The dangerous goods row is a safety point. Proposal: a shipment to move.
- `SHP-7103`: 4 pallets short, delivered on time, and 3 earlier exceptions on the lane, a repeat; `SHP-7115` is one day outside the window. Proposal: a claim to open.
- `SHP-7104`: 12 hours 40 late by the carrier's event feed, 25 hours 30 late by the driver's handheld: disagree. Proposal: the records disagree.
- `SHP-7105`: held by a medicines office the rule does not name as a holder: rules silent. Proposal: the rules do not cover it.
- `SHP-7199`: the system holds no such shipment. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The operations controller decides a reroute and settles a disagreement between two records. The claims team opens a claim. The agent decides nothing, judges no one and changes nothing.
