# Dangerous Goods Declaration Check

Checks a dangerous goods declaration against the operator's segregation and declaration rules SG-1 to SG-9 and its class table, one row for each rule, so that the dangerous goods officer starts from a complete picture: the class and packing group, the emergency contact, the net quantity against the class's limit, the distances in the yard and on board, the signature, the limited quantity mark, the class on the booking and a class the table does not hold, each with the sentence of the operator's terminal system. The dangerous goods themselves are always named in a row of their own, first. It accepts or rejects no dangerous goods and moves no container.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A dangerous goods declaration being received, or handed to the desk |
| How people meet it | A declaration: the Port and terminal desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the declaration with the container, the class, the packing group, the quantity, the marks, the contact and the signature, the booking, the yard slot and the stowage, the class table's row and the system's measure of each rule, in one read |
| Changes | Saves a draft check. The draft accepts or rejects no dangerous goods, moves no container and leaves the declaration as it was |

## What it does

- Reads the declaration, every time. One read gives the declaration as held (the shipper, the container, the proper shipping name, the class, the packing group, the net quantity, the limited quantity mark, the booking, the vessel call, the yard slot, the stowage, the emergency contact, the signature) and what the system worked out: the class table's row, the distances in the yard and on board to each class the table names, the rules the limited quantity mark takes out, the figures under each class where the declaration and the booking differ, and a standing and a sentence for each rule.
- Names the dangerous goods first, in a row of their own, marked safety point: the class, the proper shipping name, the net quantity, the container, the yard block and the vessel call.
- Writes one row for each rule, SG-1 to SG-9, with the system's sentence and its standing as the mark: met, not met, does not apply, disagree or rules silent. It judges no rule again and works out no quantity or distance.
- Marks a quantity or a distance exactly on its limit as met, with the system's sentence.
- Under the limited quantity mark, marks the quantity and the distance rules does not apply, and says the system's figures raise nothing.
- Where the declaration and the booking give different classes, shows both with the figures under each and chooses neither.
- Where the class table holds nothing for the class, marks the quantity and the distance rules rules silent and takes no limit from another class.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; back to the shipper for a corrected declaration; a quantity or segregation rule not met; the records disagree; or the rules do not cover it.

## What it does not do

- Accept or reject dangerous goods.
- Move or place a container, or change a declaration or a booking.
- Write to the shipper.
- Work out a quantity, a margin or a distance of its own, or mark a rule by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Answer a question after the check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the class table's row, the distances and the shipper from the register, so the agent reads neither the class table nor the register apart.
- The Port and terminal desk, which sends the declaration's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the terminal system's read gives every rule, figure, standing and sentence the reply needs, and code writes the reply. A declaration the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DGD-5201`: hand sanitiser, 21,000 kg against K1's 18,000 kg, but marked limited quantity: the quantity and distance rules do not apply. Proposal: every rule met.
- `DGD-5202`: pool chlorine 10.0 m from a K1 container against 12 m in the yard; the quantity and the on board distance from a K2 container exactly on the limit. Proposal: a quantity or segregation rule not met.
- `DGD-5203`: no emergency contact and no signature. Proposal: back to the shipper for a corrected declaration.
- `DGD-5204`: K3 by the declaration, K4 by the booking, and the yard distance falls a different way under each: disagree. Proposal: the records disagree.
- `DGD-5205`: class K8, which the class table does not hold, and the container already in the yard: rules silent. Proposal: the rules do not cover it.
- `DGD-5299`: the system holds no such declaration. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The dangerous goods officer accepts or rejects the dangerous goods and settles a disagreement between the declaration and the booking. The terminal planning manager places the container. The agent decides nothing, judges no one and changes nothing.
