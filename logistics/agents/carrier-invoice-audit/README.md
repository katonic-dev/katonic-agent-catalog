# Carrier Invoice Audit

Checks each line of a carrier invoice against the carrier's contract under the operator's audit rules AU-1 to AU-9 when the invoice arrives, one row for each line, so that the freight payables officer starts from a complete picture: the rate card in force on the shipment date, the accessorials the contract names, the expected amount and the variance both ways against the tolerance, each with the sentence of the operator's freight system. A row for duplicates and a row for the invoice total follow. It approves, disputes and pays nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the freight system when a carrier invoice arrives, or the invoice handed to the desk |
| How people meet it | A carrier invoice: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the invoice with its lines, the carrier's contract with its rate cards, each shipment's lane, container and times at the site by each record, the carrier's other invoices and the system's measure of each line, in one read |
| Changes | Saves a draft audit. The draft approves nothing, disputes nothing and pays nothing |

## What it does

- Reads the invoice, every time. One read gives the invoice as held (the carrier, its own invoice number, the date received, each line with its shipment, container, charge and amount) and what the system worked out: the card in force on each shipment date, the expected amount, the variance and the tolerance, the waiting minutes by each record, any duplicate, any shipment not held, the totals, and a standing and a sentence for each row.
- Writes one row for each invoice line, then a row Duplicates and a row Invoice total, with the system's sentence and its standing as the mark. It works out no expected amount, no variance, no tolerance and no total.
- Prices a line with the card in force on the shipment date, not on the invoice's date, and marks a variance exactly at the tolerance within tolerance, with the system's sentence.
- Reports an undercharge as well as an overcharge, and a charge the contract does not name with an expected amount of 0.00.
- Names a duplicate by invoice number or by container and shipment date, and says when the same container on another date is not a duplicate.
- Where the driver's handheld and the site's gate log give different times at the site, shows the waiting charge by each and chooses neither.
- Where the card holds nothing for a line, such as a container size it does not price, marks the line rules silent and prices nothing.
- Saves the audit as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every line within the tolerance; lines outside the tolerance; a duplicate or a shipment not held; the records disagree; or the rules do not cover it.

## What it does not do

- Approve, dispute, short-pay or pay a carrier invoice, or raise a credit note.
- Write to the carrier.
- Work out an expected amount, a variance or a total of its own, or mark a line by its own reading.
- Judge a person or a carrier, or name a cause or a motive the records do not show.
- Answer a question after the audit. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The audit read already gives the carrier's contract and its other invoices, so the agent reads neither apart.
- The Freight and fleet desk, which sends the invoice's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every line, amount, standing and sentence the reply needs, and code writes the reply. An invoice the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `CIN-7201`: line 1 is 10.60 over, exactly at the tolerance, so within it; line 4 is priced by card A, in force on the shipment date. Proposal: every line within the tolerance.
- `CIN-7202`: fuel at 15% where the card gives 10%, waiting time billed 20.00 under, and a congestion surcharge the contract does not name. Proposal: lines outside the tolerance.
- `CIN-7203`: the invoice number `DH-5502` was used before on `CIN-7213`, line 1 repeats a container and shipment date, line 2 is the same container on another date, and line 3 bills `SHP-7199`, which is not held. Proposal: a duplicate or a shipment not held.
- `CIN-7204`: waiting time of 90.00 by the driver's handheld, 48.75 by the site's gate log: disagree. Proposal: the records disagree.
- `CIN-7205`: a 45 ft container on a rail card that prices 20 ft and 40 ft only: rules silent. Proposal: the rules do not cover it.
- `CIN-7299`: the system holds no such invoice. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The freight payables officer approves, disputes and pays carrier invoices, and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
