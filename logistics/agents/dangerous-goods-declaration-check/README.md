# Dangerous Goods Declaration Check

Checks a dangerous goods declaration against the operator's segregation and declaration rules SG-1 to SG-9 and its class table, one row for each rule, so that the dangerous goods officer starts from a complete picture: the class and packing group, the emergency contact, the net quantity against the class's limit, the distances in the yard and on board, the signature, the limited quantity mark, the class on the booking and a class the table does not hold, each with the sentence of the operator's terminal system. The dangerous goods themselves are always named in a row of their own, first. It accepts or rejects no dangerous goods and moves no container.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A dangerous goods declaration being received, or handed to the desk |
| How people meet it | A declaration: the Port and terminal desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the declaration with the container, the class, the packing group, the quantity, the marks, the contact and the signature, the booking, the yard slot and the stowage, the class table's row and the system's measure of each rule, in one read |
| Changes | Saves a draft check. The draft accepts or rejects no dangerous goods, moves no container and leaves the declaration as it was |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The check is a draft for the dangerous goods officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives the class table's row, the distances and the shipper from the register, so the agent reads neither the class table nor the register apart.
- The Port and terminal desk, which sends the declaration's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_dangerous_goods_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft dangerous goods declaration check. For the dangerous goods officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the first row is the dangerous goods, then one row for each rule), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Dangerous Goods Declaration Check (automation)".
- **The form.** One field, "Dangerous goods declaration": the declaration's id.
- **What a run does.** One work step hands the agent the message "Check dangerous goods declaration" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a declaration is received, the arrival `dg-declaration` calls the workflow's webhook with the declaration's id. On the invented operator, `POST /admin/simulate/dg-declaration` makes one arrive, numbered from `DGD-5270`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `DGD-5201`: hand sanitiser, 21,000 kg against K1's 18,000 kg, but marked limited quantity: the quantity and distance rules do not apply. Proposal: every rule met.
- `DGD-5202`: pool chlorine 10.0 m from a K1 container against 12 m in the yard; the quantity and the on board distance from a K2 container exactly on the limit. Proposal: a quantity or segregation rule not met.
- `DGD-5203`: no emergency contact and no signature. Proposal: back to the shipper for a corrected declaration.
- `DGD-5204`: K3 by the declaration, K4 by the booking, and the yard distance falls a different way under each: disagree. Proposal: the records disagree.
- `DGD-5205`: class K8, which the class table does not hold, and the container already in the yard: rules silent. Proposal: the rules do not cover it.
- `DGD-5299`: the system holds no such declaration. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The dangerous goods officer accepts or rejects the dangerous goods and settles a disagreement between the declaration and the booking. The terminal planning manager places the container. The agent decides nothing, judges no one and changes nothing.
