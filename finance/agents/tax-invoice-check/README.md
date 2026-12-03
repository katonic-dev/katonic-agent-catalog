# Tax Invoice Check

Reads an incoming tax invoice line by line against the tax rules for the vendor's sales tax registration, so that the accounts payable officer starts from a complete picture: the tax each line should carry (12% on a standard-rated line from a registered vendor, 0% on a zero-rated line, none from a vendor not registered) against the tax charged, and the tax total, each with the payables system's sentence. A missing or wrong tax line is named in a row of its own with the amount, and an invoice from a vendor with no registration on file cannot be told. It pays nothing, rejects nothing and writes to no vendor.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The accounts payable officer, with an incoming tax invoice |
| How people meet it | The Payables desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's payables system: the tax invoice with each line's net, rate printed and tax charged, the vendor's sales tax registration as held, and the system's measure of each line and the total, in one read |
| Changes | Saves a draft tax invoice check. The draft pays and sends nothing |

## What it does

- Reads the tax invoice, every time. One read gives each line and the vendor's registration, and what the payables system worked out: the tax due on each line against the tax charged, with a standing and a sentence, and the tax total.
- Writes one row for each line and one for the tax total, with the system's sentence and its standing as the mark: correct, missing tax, wrong tax, cannot tell or worked out. It works out no tax of its own.
- Marks a zero-rated line with no tax as correct.
- Names a registered vendor's standard-rated line with no tax as missing tax, and tax from a vendor not registered as wrong tax.
- Says the tax cannot be told where no registration is on file for the vendor.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the tax is right; back to the vendor for a corrected tax invoice; or the vendor's registration first.

## What it does not do

- Pay or reject an invoice, or change a tax line.
- Write to a vendor.
- Work out a tax, a rate or a total of its own.
- Judge a person, or say why the tax is as it is.

## What you set up

- No model: the workflow has no model step.
- The company's payables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Payables desk, which sends the invoice's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the payables system's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A tax invoice the payables system does not hold ends the run at its read step, with the payables system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Tax Invoice Check".
- **The form.** One field, "Tax invoice": the invoice's id.
- **What else starts it.** Nothing else: the accounts payable officer starts it when a tax invoice comes in.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TXI-6601`: Brackwater Steel Supplies, registered: steel sheet at 12%, USD 288.00, and zero-rated carriage with no tax. Proposal: the tax is right.
- `TXI-6602`: Yarrow Lubricants, registered: oil drums of USD 1,850.00 with no tax, USD 222.00 missing. Proposal: back to the vendor for a corrected tax invoice.
- `TXI-6603`: Harrowgate Office Supplies, not registered, charges USD 72.00 of tax. Proposal: back to the vendor for a corrected tax invoice.
- `TXI-6605`: Whitlow Spares, no registration on file: cannot tell. Proposal: the vendor's registration first.
- `TXI-6699`: the payables system holds no such invoice. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The accounts payable officer decides whether the invoice goes back to the vendor, and settles a vendor's registration where none is on file. The agent decides nothing, judges no one and changes nothing.
