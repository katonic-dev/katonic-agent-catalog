# Proof of Delivery Dispute Review

Answers each fact a customer disputes about a delivery (delivered, on time, complete, undamaged, signed by an authorised person) yes, no or unknown from the records under the operator's delivery rules PD-1 to PD-8, so that the customer service team leader starts from a complete picture: the delivery event, the vehicle tracker's times inside the customer's geofence, the signature and the photo present, the printed name against the customer's authorised receivers, and the driver's and the consignee's notes, each with the sentence of the operator's freight system. It checks that a proof is present and never judges whether a signature is genuine. It settles nothing, credits nothing and writes nothing to the customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A customer disputing a delivery, or the dispute handed to the desk |
| How people meet it | A delivery dispute: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the dispute with the customer's account, the shipment with its count and appointment, the delivery event, the vehicle tracker's times, the proof of delivery, the customer's authorised receivers and the system's answer for each disputed fact, in one read |
| Changes | Saves a draft review. The draft settles nothing, credits nothing and writes nothing to the customer |

## What it does

- Reads the dispute, every time. One read gives the dispute as held (the customer, the shipment, the time raised, the customer's account, the facts it disputes) and what the system worked out: the promised time, the delivery event, the tracker's times inside the geofence, the proof of delivery as received, the customer's list of authorised receivers, the delivery time against the promise by each record, and a standing and a sentence for each disputed fact.
- Writes one row for each fact the customer disputes, in the order delivered, on time, complete, undamaged, signed by an authorised person, with the system's sentence and its standing as the mark. A fact the customer does not dispute takes no row.
- Marks a delivery exactly at the appointment on time, and never answers damage from a photo alone.
- Records a customer's statement about a signature in a row of its own, as the customer's account, and never says whether a signature is genuine.
- Where the delivery event and the vehicle tracker give different answers, shows both and chooses neither.
- Where the rules hold nothing for the case, such as a customer who holds no list of authorised receivers, marks the fact rules silent.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every disputed fact yes; a disputed fact no; a disputed fact unknown; the records disagree; or the rules do not cover it.

## What it does not do

- Settle a dispute, give or promise a credit or a refund, or write to the customer.
- Say whether a signature is genuine or forged.
- Work out a time against the promise or a difference in a count of its own, or answer a fact by its own reading.
- Judge a person, the driver or the customer, or name a cause or a motive the records do not show.
- Answer a question after the review. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the shipment, the proof of delivery and the customer's authorised receivers, so the agent reads none of them apart.
- The Freight and fleet desk, which sends the dispute's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every disputed fact, answer, standing and sentence the reply needs, and code writes the reply. A dispute the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `POD-7301`: a delivery event inside the geofence times, signed by a person on the customer's list. The customer's "nobody of ours signed for it" is recorded in a row of its own. Proposal: every disputed fact yes.
- `POD-7302`: 18 cartons against 20, received in good order. Proposal: a disputed fact no.
- `POD-7303`: delivered exactly at the 12:00 appointment, and the goods signed for unchecked. Proposal: a disputed fact unknown.
- `POD-7304`: 50 minutes before the appointment by the delivery event, 1 hour 25 after it by the tracker: disagree. Proposal: the records disagree.
- `POD-7305`: the customer holds no list of authorised receivers: rules silent. Its statement on the signature is recorded, not judged. Proposal: the rules do not cover it.
- `POD-7399`: the system holds no such dispute. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The customer service team leader settles the dispute, decides any credit and settles a disagreement between two records. The agent decides nothing, judges no one, judges no signature and changes nothing.
