# Customs Hold Summary

For a customer of the customs broker, reads the shipments customs holds and drafts the summary the customer is sent: each hold by reason and age under the hold rules HS-1 to HS-6, the open holds by reason with the oldest of each, and the holds open more than 10 days named first, each with the sentence of the operator's customs system. It prepares the summary for the customer service officer. It sends nothing to the customer, releases no hold, files no document and pays no duty.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A customer asking about its held shipments, handed to the desk, or the customer service officer |
| How people meet it | A customer's hold account: the Customs and trade desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customs system: the customer's hold account as held (each shipment customs held, with its container, its customs entry, the reason customs recorded, the day placed and the day released, if it was), and what the system worked out: each hold's age from the day placed to the operator date, one measure for each hold with its rule, a standing and a sentence, and the open holds by reason with the oldest age of each, in one read |
| Changes | Saves a draft customs hold summary. Nothing was sent to the customer and no hold was released. |

## What it does

- Reads the customer's hold account, every time. One read gives each hold with its container, entry, reason and days, and what the system worked out: each hold's age, a standing and a sentence, and the open holds by reason with the oldest of each.
- Writes a row for each hold, with the system's sentence and its standing as the mark. It counts no days of its own.
- Marks a hold open exactly 10 days as open, not aged, with the system's sentence.
- Names each hold open more than 10 days first, and gives the open holds by reason and age for the customer.
- Where a hold has no reason recorded, marks it cannot tell; where its reason is not on the customs list, marks it rules silent.
- Saves the customs hold summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the customer service officer.

## What it does not do

- Send the summary or any message to the customer.
- Release a hold, file or amend a document, or pay duty or tax.
- Count days of its own, give a hold a reason, or mark a row by its own reading.
- Answer a question after the customs hold summary. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's customs system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Customs and trade desk, which sends the hold account, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the customs system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. A hold account the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The customs system holds the rules HS-1 to HS-6 and measures each case against them:

| Rule | What is checked |
|---|---|
| HS-1 | The summary lists the holds open on the operator date. A hold released is shown as released and is not open. |
| HS-2 | A hold's age is the days from the day it was placed to the operator date. |
| HS-3 | Holds are grouped by the reason customs recorded, among the reasons on the customs list: documents missing, examination, duty and tax unpaid, permit needed. |
| HS-4 | A hold open more than 10 days is aged and is raised with the customer first. Exactly 10 days is not aged. |
| HS-5 | A hold with no reason recorded cannot be grouped: the records give no answer. |
| HS-6 | A reason not on the customs list: the rules hold nothing for it. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `CSA-6401`: Quellmoor Seafoods: a hold for documents missing (the certificate of origin), released; a hold for examination, released. Proposal: nothing on hold to report.
- `CSA-6402`: Pellbury Agri Supplies: documents missing (the packing list), placed 10 days before; two examinations, 4 and 2 days; duty and tax unpaid, released. Proposal: a summary of open holds ready to send.
- `CSA-6403`: Brannock Tile Supply: permit needed (the import permit for floor tiles), placed 14 days before; duty and tax unpaid, 3 days. Proposal: holds aged over 10 days to raise first.
- `CSA-6404`: Fenwold Interiors: a hold with no reason recorded, 6 days; an examination, 2 days. Proposal: hold records to complete first.
- `CSA-6405`: Corrow Cycles: a hold held for the port health office, 5 days; documents missing (the commercial invoice), 1 day. Proposal: hold records to complete first.
- `CSA-6499`: the system holds no such hold account. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The customer service officer decides what is sent to the customer and when, has a hold record completed before anything is sent, and raises an aged hold with the customer and the customs broker team. The agent decides nothing and sends nothing.
