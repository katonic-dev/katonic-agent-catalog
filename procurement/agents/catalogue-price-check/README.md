# Catalogue Price Check

For one vendor and one month, checks each invoice line and each ordered line against the contract price line in force on the line's date, so that the buyer starts from a complete picture: the difference and any overcharge, a price line that expired, a line not in the catalogue, two price lines in force at once and a surcharge line, each with the company procurement system's sentence, then the month's overcharge. A price line created after the line it prices is named as a control point in a row of its own, as the records that hold it, accusing no one. It changes no price, raises no query and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each month, for the month before, once for each vendor with a catalogue, or the vendor and month handed to the desk |
| How people meet it | Catalogue prices: the Supplier desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the vendor's catalogue items with every contract price line, its invoices dated and purchase orders approved in the month, and the system's measure of each line and the month's overcharge, in one read |
| Changes | Saves a draft price check as CPC-vendor-month. The draft changes no price and sends nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the vendor's lines, every time. One read gives the records as held (the vendor, its catalogue items with every price line and when and by whom each was created, its invoices dated in the month and its purchase orders approved in the month) and what the system worked out: the lines checked and the order lines covered by an invoice line, each line's catalogue item, the price line in force, the difference, the tolerance and the overcharge, the last price line where none is in force, each price line created after the line it prices, the month's overcharge, and a standing and a sentence for each line.
- Writes one row for each line the system checks, a row of its own for each control point and the month's overcharge last, with the system's sentence and its standing as the mark: within tolerance, over tolerance, expired, not in catalogue, control point, disagree or rules silent. It judges no row again and works out no difference, overcharge or total.
- Marks a price exactly 1.0% above the price in force as within tolerance, with the system's sentence.
- Where two price lines for an item are in force at different prices, gives the line against each and chooses neither.
- Where a line is a surcharge, marks it rules silent and does not count it as not in the catalogue.
- Names a price line created after the line it prices in a row of its own, marked control point, with the line against the price line in force before it was created, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: prices as contracted; a price query for the supplier; price lines to renew or add; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a price or a price line, raise a price query, or renew or add a price line.
- Write to a supplier.
- Work out a difference, an overcharge or a total of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the buyer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The price check read already gives the catalogue items with their price lines and the invoices and purchase orders from payables, so the agent reads neither the catalogue nor payables apart.
- The Supplier desk, which sends the vendor and the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps find the vendor and the month, check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_catalogue_price_check` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft catalogue price check. For the buyer. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Line cell is never a dash) with one row for each line, each control point and the month's overcharge last, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Catalogue Price Check (automation)".
- **The form.** Two fields: "Vendor", the vendor's id, and "Month", which is left empty for the current month.
- **What a run does.** It takes the message "Check catalogue prices for" with the vendor's id, then "for" and the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each month on the third working day at 07:00, for the month before, one schedule for each vendor. An empty month reads the current month, not the month before, so the clock stays off until the company reads a word for the month before: see the schedule in [`workflow.yaml`](workflow.yaml).
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock once it can name the month before.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`, for November 2026:

- `VEN-525`: one line exactly 1.0% above the price in force, which is within tolerance. Proposal: prices as contracted.
- `VEN-538`: two invoice lines over tolerance, USD 66.00 overcharged in the month. Proposal: a price query for the supplier.
- `VEN-540`: a price line that ended on 31 Oct 2026 and a line not in the catalogue. Proposal: price lines to renew or add.
- `VEN-537`: a price line created on 24 Nov 2026 for a line dated 12 Nov 2026: a control point. Proposal: a control point first.
- `VEN-518`: two price lines in force at USD 410.00 and USD 380.00: disagree. Proposal: the records disagree.
- `VEN-512`: a steel surcharge line, which the rules do not cover. Proposal: the rules do not cover it.
- `VEN-599`: the register holds no such vendor. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The buyer decides on a price query to the supplier and any price line to renew or add, settles two price lines that disagree, and decides on a surcharge line. The agent decides nothing, judges no one and changes nothing.
