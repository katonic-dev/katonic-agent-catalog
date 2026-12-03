# Fixed Asset Addition Check

Reads a capital invoice before it is posted and checks each line against the capitalisation rules, one row for each line, so that the financial accountant starts from a complete picture: the cost that counts (the lines of one asset added up), whether the line is a repair, the useful life given, and how the rules say it should be coded against how it is coded, each with the ledger's sentence. A line expensed that should be capitalised, a line capitalised that should be expensed, and a line with no useful life are named in rows of their own, as the records that hold them, judging no one. It recodes nothing and posts nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The financial accountant, with a capital invoice before it is posted |
| How people meet it | The Close and controls desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's ledger: the capital invoice with each line, its cost, the useful life given, any asset reference and the account it is coded to, and the ledger's measure of each line, in one read |
| Changes | Saves a draft fixed asset check. The draft recodes nothing |

## What it does

- Reads the capital invoice, every time. One read gives each line as held and what the ledger worked out: the cost that counts, how the line should be coded and a standing and a sentence for each line.
- Writes one row for each line the ledger measures, with the ledger's sentence and its standing as the mark: capitalised rightly, expensed rightly, should be capitalised, should be expensed or cannot tell. It judges no row again and works out no cost or threshold.
- Counts lines of one asset reference together, as the ledger adds them up.
- Marks a cost of exactly USD 5,000.00 with a life of more than one year as capitalised, with the ledger's sentence.
- Marks a repair as expensed whatever it costs.
- Marks a line of USD 5,000.00 or more with no useful life as cannot tell.
- Saves the check as a draft, and says it was saved only if the ledger's reply says so.
- Ends with one proposal line: coded rightly; recode before posting; or lines that cannot be told first.

## What it does not do

- Recode a line, post an invoice or capitalise an asset.
- Write to a requester or a vendor.
- Give a line a cost, a useful life or a coding of its own.
- Judge a person, or say why a line was coded as it is.

## What you set up

- No model: the workflow has no model step.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Close and controls desk, which sends the invoice's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the ledger's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A capital invoice the ledger does not hold ends the run at its read step, with the ledger's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Fixed Asset Addition Check".
- **The form.** One field, "Capital invoice": the invoice's id.
- **What else starts it.** Nothing else: the financial accountant starts it before an invoice is posted.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CAP-4101`: a rack server of exactly USD 5,000.00 capitalised, a call-out repair expensed, and a one-year software licence of USD 5,400.00 expensed. Proposal: coded rightly.
- `CAP-4102`: a hoist frame of USD 3,400.00 and its motor of USD 2,900.00, one asset of USD 6,300.00, both expensed: should be capitalised. Proposal: recode before posting.
- `CAP-4103`: a pump repair of USD 8,200.00 and a battery of USD 4,600.00 capitalised: should be expensed; a control unit upgrade rightly capitalised. Proposal: recode before posting.
- `CAP-4104`: a test bench of USD 7,800.00 with no useful life: cannot tell. Proposal: lines that cannot be told first.
- `CAP-4199`: the ledger holds no such invoice. The run stops with the ledger's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The financial accountant recodes a line, asks a requester for a useful life and posts the invoice. The agent decides nothing, judges no one and changes nothing.
