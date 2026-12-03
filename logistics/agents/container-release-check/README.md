# Container Release Check

For a haulier's request to collect an import container, sets out against the release rules CR-1 to CR-7 what stands in the way: the line's delivery order (held, for this container and consignee, valid on the day of the planned collection), each customs, terminal and line hold, and each charge due, each with the sentence of the operator's terminal system. It prepares the check for the release desk officer. It releases no container, lifts no hold and waives or takes no charge.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A haulier's request to collect an import container, handed to the desk by the terminal system, or the release desk officer |
| How people meet it | A release request: the Port and terminal desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the release request as held (the container, the consignee, the haulier, when it asked and the day the collection is planned), the line's delivery order, each hold placed on the container and each charge due on it, and what the system worked out: one measure for each with its rule, a standing and a sentence, and the charges due, paid and outstanding, in one read |
| Changes | Saves a draft container release check. It releases no container, lifts no hold and waives or takes no charge. |

## What it does

- Reads the release request, every time. One read gives the request as held and what the system worked out: the line's delivery order, each hold and each charge, each with a standing and a sentence, and the charges due, paid and outstanding.
- Writes a row for the delivery order, a row for each hold and a row for each charge, with the system's sentence and its standing as the mark. It works out no date, no amount and no balance.
- Marks a delivery order valid until the day of the planned collection and a charge paid exactly in full as clear, with the system's sentence.
- Names a missing or expired delivery order, a hold still in place and an amount outstanding in a row of its own, marked blocks release.
- Where a charge has no amount recorded, marks the row cannot tell; where the rules do not name a hold's kind, marks it rules silent.
- Saves the container release check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the release desk officer.

## What it does not do

- Release a container, lift a hold, waive or take a charge, or extend a delivery order.
- Tell the haulier, the consignee or the line anything.
- Work out a date, an amount or a balance of its own, or mark a row by its own reading.
- Answer a question after the container release check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Port and terminal desk, which sends the release request, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the terminal system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. A release request the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The terminal system holds the rules CR-1 to CR-7 and measures each case against them:

| Rule | What is checked |
|---|---|
| CR-1 | A delivery order is held for the container. With no delivery order the container is not released. |
| CR-2 | The delivery order names the container on the request and is issued to the consignee of the request. |
| CR-3 | The delivery order is valid on the day the collection is planned. The day it is valid until is included. |
| CR-4 | Every customs, terminal and line hold placed on the container is released. A hold still in place blocks release. |
| CR-5 | Every charge due on the container is paid in full. A charge paid exactly in full meets the rule; any amount outstanding blocks release. |
| CR-6 | A charge whose amount is not recorded cannot be told paid or not: the records give no answer. |
| CR-7 | A hold of a kind other than customs, terminal or line: the rules hold nothing for it. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `RRQ-5401`: ILVU 540101 7 for Larkfield Furniture Imports, Greyfell Transport collecting; Corvane Line's delivery order CVL-DO-44101 valid until the day of the collection; a customs hold released; storage USD 180.00 and terminal handling USD 95.00 paid. Proposal: nothing blocks release.
- `RRQ-5402`: ILVU 540112 5 for Coppervane Appliances, Copsey Road Freight collecting; a customs hold released; a line hold for freight unpaid to the line, still in place; terminal handling paid. Proposal: release blocked: items to clear first.
- `RRQ-5403`: ILVU 540123 3 for Ferry Row Textiles, Duncastle Haulage collecting; Teskar Container Line's delivery order; storage USD 240.00 not paid; terminal handling and demurrage paid. Proposal: release blocked: items to clear first.
- `RRQ-5404`: ILVU 540134 1 for Marlow Reach Building Supplies, Swanmere Logistics collecting; Saltreach Shipping's delivery order SRS-DO-77310 valid until two days before the collection; a terminal hold released; terminal handling paid. Proposal: release blocked: items to clear first.
- `RRQ-5405`: ILVU 540145 0 for Cinder Hill Auto Parts, Orrin Valley Carriers collecting; delivery order valid; terminal handling paid; a reefer power charge with no amount recorded. Proposal: records to complete first.
- `RRQ-5406`: ILVU 540156 8 for Quayside Fresh Produce, Greyfell Transport collecting; Brindlemoor Sea Lines' delivery order valid; a port health hold for a plant health check, still in place; terminal handling paid. Proposal: records to complete first.
- `RRQ-5499`: the system holds no such release request. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The release desk officer decides whether the container is released, has a hold lifted by the body that placed it, takes the charges and completes a record that gives no answer. The agent decides nothing and changes nothing.
