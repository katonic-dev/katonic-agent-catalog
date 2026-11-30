# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The healthcare desks are the model. A decision on a desk records what an officer decided; it clears no vessel, allocates no berth, accepts no dangerous goods, waives or charges nothing, files no declaration, releases nothing, adjusts no stock, reroutes nothing, pays no invoice, settles no dispute, takes no driver off duty and sends nothing to a customer. No desk calls a change operation of the operator.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A safety point (dangerous goods, a driver over the hours, a vehicle out of inspection) shows a chip of its own.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Port and terminal desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Vessel call | Vessel Call Readiness | The harbour master's office | Ready for the call (recorded: the office clears the call); back to the shipping line; send back |
| Berth and yard plan | Berth and Yard Plan Review | The terminal planning manager | Accept the review (recorded: the manager changes the plan); settle a record first; send back |
| Dangerous goods declaration | Dangerous Goods Declaration Check | The dangerous goods officer | Accept the check (recorded: the officer accepts or refuses the goods); back to the shipper; send back |
| Charge dispute | Demurrage and Detention Review | The commercial manager | Approve the reply (recorded: the manager sends it); decline; send back |

## Customs and trade desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Import declaration | Import Declaration Check | The customs broker supervisor | Ready to file (recorded: the supervisor files it); back to the broker team; send back |
| Document set | Shipment Document Discrepancy Review | The documentation officer | Accept the review; back to the shipper; wait for the issued transport document; send back |
| Free zone stock | Free Zone Stock Reconciliation | The free zone compliance officer | Accept the reconciliation (recorded: the officer explains or reports the differences); settle a record first; send back |

Customer Shipment Q&A is answered in chat and has no desk.

## Freight and fleet desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Shipment exception | Shipment Exception Triage | The operations controller | Accept the route (recorded: the controller moves the shipment, opens the claim or tells the customer); settle a record first; send back |
| Carrier invoice | Carrier Invoice Audit | The freight payables officer | Accept the audit (recorded: the officer pays, queries or holds the invoice); settle a record first; send back |
| Delivery dispute | Proof of Delivery Dispute Review | The customer service team leader | Accept the review (recorded: the team leader answers the customer); settle a record first; send back |
| Driver and vehicle check | Driver Hours and Vehicle Check | The fleet manager | Accept the check (recorded: the manager acts on each driver and vehicle); query a driver's log; settle a record first; send back |
