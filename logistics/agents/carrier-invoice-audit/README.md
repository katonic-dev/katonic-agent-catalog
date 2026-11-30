# Carrier Invoice Audit

Checks each line of a carrier invoice against the carrier's contract under the operator's audit rules AU-1 to AU-9 when the invoice arrives, one row for each line, so that the freight payables officer starts from a complete picture: the rate card in force on the shipment date, the accessorials the contract names, the expected amount and the variance both ways against the tolerance, each with the sentence of the operator's freight system. A row for duplicates and a row for the invoice total follow. It approves, disputes and pays nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the freight system when a carrier invoice arrives, or the invoice handed to the desk |
| How people meet it | A carrier invoice: the Freight and fleet desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the invoice with its lines, the carrier's contract with its rate cards, each shipment's lane, container and times at the site by each record, the carrier's other invoices and the system's measure of each line, in one read |
| Changes | Saves a draft audit. The draft approves nothing, disputes nothing and pays nothing |
| State | Written. Not yet built on a cluster |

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
- Guarantee the same words on every run. The audit is a draft for the freight payables officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The audit read already gives the carrier's contract and its other invoices, so the agent reads neither apart.
- The Freight and fleet desk, which sends the invoice's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_carrier_invoice_audit` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft carrier invoice audit. For the freight payables officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Line cell names the line and is never a dash) with one row for each invoice line, then the rows Duplicates and Invoice total, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Carrier Invoice Audit (automation)".
- **The form.** One field, "Carrier invoice": the invoice's id.
- **What a run does.** One work step hands the agent the message "Audit carrier invoice" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call. When a carrier invoice arrives, the freight system calls the workflow with the invoice's id. On the invented operator, `POST /admin/simulate/carrier-invoice` makes one arrive, numbered from `CIN-7270`, its lines on the delivered shipments `SHP-7150` to `SHP-7159`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the call.

## Try it

Against the invented operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `CIN-7201`: line 1 is 10.60 over, exactly at the tolerance, so within it; line 4 is priced by card A, in force on the shipment date. Proposal: every line within the tolerance.
- `CIN-7202`: fuel at 15% where the card gives 10%, waiting time billed 20.00 under, and a congestion surcharge the contract does not name. Proposal: lines outside the tolerance.
- `CIN-7203`: the invoice number `DH-5502` was used before on `CIN-7213`, line 1 repeats a container and shipment date, line 2 is the same container on another date, and line 3 bills `SHP-7199`, which is not held. Proposal: a duplicate or a shipment not held.
- `CIN-7204`: waiting time of 90.00 by the driver's handheld, 48.75 by the site's gate log: disagree. Proposal: the records disagree.
- `CIN-7205`: a 45 ft container on a rail card that prices 20 ft and 40 ft only: rules silent. Proposal: the rules do not cover it.
- `CIN-7299`: the system holds no such invoice. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The freight payables officer approves, disputes and pays carrier invoices, and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
