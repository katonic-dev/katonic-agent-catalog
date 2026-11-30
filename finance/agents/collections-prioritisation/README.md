# Collections Prioritisation

Each Monday, or for a day and an entity the credit controller names, sets out the overdue accounts in the order the company's receivables system gives, so that the credit controller starts from a complete picture: each account's amount overdue, its ageing buckets, its score and the dunning stage due under the collections rules, then the accounts the rules leave out (a whole dispute, a live promise to pay, a receipt not yet matched to an invoice) and each payment short within the tolerance, each with the system's sentence. A credit note no one approved is a control point in a row of its own, as the record that holds it, accusing no one. For the account first in the order, when its stage is due and its records agree, it drafts the dunning letter. The workflow then stops for the credit controller, who approves the letter before it is sent. The agent sends nothing, writes off nothing and changes no invoice.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The clock each Monday at 08:00, for that day and all three entities, or the credit controller naming a day and an entity |
| How people meet it | A collections list: the Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the collections list of the day, worked out from the records as they stood at 08:00, with each account's invoices, receipts, credit notes and letters, the system's measure of each account, and the figures of the letter, in one read |
| Changes | Saves a draft collections list with its letter. The draft sends nothing and changes no invoice. The letter is recorded as sent only by the workflow, after the credit controller approves |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the list, every time. One read gives the list of the day, for one entity or all three, and what the system worked out: the time receipts were last matched to invoices, and for each account in the order its amount counted, its buckets, its score by its four parts and its stage due with its fee and pay-by date, or the date the next stage falls due, each with a standing and a sentence; the figures of the letter for the account first in the order; and the rows further down to name.
- Writes one row for each account and finding the system measures, with the system's sentence and its standing as the mark: stage due, no stage due, excluded, within tolerance, control point, disagree or rules silent. It judges no row again and works out no days, score, stage, fee or total.
- Marks an invoice exactly 14 days past due, or a letter exactly 13 days old, as no stage due, with the date the next stage falls due.
- Leaves out an account under a whole dispute, a live promise to pay or a receipt matched to no invoice, in a row of its own with the reason, and never chases it.
- Marks a payment exactly USD 5.00 short as within tolerance, treated as paid, and says the shortfall is the credit controller's to write off.
- Where an invoice prints other terms than the register's, shows the figures by each and chooses neither. Where a stated part of an invoice is disputed, gives the figures counted in full and with the part left out, and says the rules are silent.
- Names a credit note no one approved in a row of its own, marked control point, and names no motive.
- Drafts the dunning letter for the account first in the order, only when its stage is due and its row is neither disagree nor rules silent, with every invoice, earlier letter, fee, total and pay-by date as the system gives them. The letter threatens nothing and promises no waiver, credit or extension.
- Saves the list and the letter as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the credit controller to approve, a letter is drafted; no letter is due; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Send a letter, record one as sent, or tell a customer anything.
- Write off a balance or a shortfall, or change an invoice.
- Work out days past due, a bucket, a score, a stage, a fee or a total of its own, or mark a row by its own reading.
- Draft a letter for an account further down the list.
- Judge a person, or name a motive the records do not show.
- Guarantee the same words on every run. The list and the letter are a draft for the credit controller. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The list read already gives every account, its invoices, receipts, credit notes and letters, and the figures of the letter, so the agent reads nothing apart.
- In the workflow only, the send of a dunning letter (`send_dunning_letter`), as a step after the approval. The agent itself does not hold it.
- The Receivables and planning desk, which sends the entity and the day, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_collections_list` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft collections list. For the credit controller. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Account cell is never a dash) with one row for each account and finding, the heading "The letter" with the letter where one is drafted, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Collections Prioritisation (automation)".
- **The form.** Two fields: "Entity", a choice of all three entities or one of the three by name and id; and "Day", the word today or a day such as 23 Nov 2026.
- **What a run does.** The work step hands the agent the message "Prepare the collections list for" the entity "for" the day. It is the same message the tests send, so what was tested is what runs. Where the saved draft holds a letter, the run stops at an approval step for the credit controller, who sees the table and the whole letter. Only on approval does the send step record the letter as sent, in the credit controller's name. On a decline nothing is sent. The workflow's result is the agent's reply, word for word, either way.
- **What else starts it.** A clock, each Monday at 08:00, with the entity field set to all three entities and the day field set to today.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, one approval and one decline by a person, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- Tarnwell Distribution (ENT-2), 30 Nov 2026: CUS-602 first with a final notice due, CUS-615's letter 13 days old and not yet due, CUS-609 held back by a receipt matched to no invoice. The final notice to CUS-602 is drafted, total now due USD 36,550.00. Proposal: for the credit controller to approve, a letter is drafted.
- All three entities, today: fourteen rows, a credit note no one approved on CUS-616, and the same final notice. Proposal: a control point first.
- Tarnwell Services (ENT-3), 30 Nov 2026: CUS-610's invoice prints net 30 against the register's net 45: disagree, and no letter. Proposal: the records disagree.
- Tarnwell Manufacturing (ENT-1), 30 Nov 2026: CUS-617 disputes a part of an invoice, CUS-618 is 14 days past due, CUS-611 paid USD 5.00 short. Proposal: the rules do not cover it.
- Tarnwell Distribution (ENT-2), 23 Nov 2026: CUS-602 first with no stage due, so no letter, although CUS-609 has one. Proposal: no letter is due.
- 7 Dec 2026, or ENT-4: two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The credit controller approves a dunning letter before it is sent, decides on any write-off, and settles a disagreement between an invoice and the register. The agent decides nothing, judges no one and changes nothing.
