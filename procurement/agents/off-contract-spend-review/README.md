# Off-Contract Spend Review

For one cost centre and one month that has ended, sets out each purchase made outside a purchase order against the contract that covers its category for the line's entity on the line's date, so that the procurement lead starts from a complete picture: on contract, off contract (with the contracted supplier that was available and, where a contract price line holds the item, what the contract price would have cost), or no contract, then the month's spend, the spend off contract and its share, each with the company procurement system's sentence. A purchase split across days under a card's transaction limit is named as a control point in a row of its own, as the records that hold it, accusing no one. It blocks no card, changes no order and writes to no supplier or employee.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the fourth working day of each month, one run for each cost centre with a spend line in the month before, or a member of the procurement team for one cost centre and one closed month |
| How people meet it | The Contracts desk, for the procurement lead. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the cost centre with its entity, the spend lines of the month with their suppliers, cards and invoices, the contracts of their categories with the clauses naming their entities, the contract price lines, the split purchases, the month's figures and the system's measure of each line, in one read |
| Changes | Saves a draft off-contract spend review. The draft changes no card, order or supplier |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the month, every time. One read gives the cost centre and its entity, each spend line of the month with its supplier, how it was bought and the contract it names, the contracts of the lines' categories with the clauses of their signed text that name their entities, the contract price lines and the cards used; and what the system worked out: each line on contract, off contract or no contract, each way where two records disagree, the contract price where a price line holds the item, every split purchase, the month's spend, spend off contract, spend with no contract and share, and a standing for each row.
- Writes one row for each spend line in date order, a control point row after the last line it names, and the cost centre's month last, each with the system's sentence and its standing as the mark: on contract, off contract, no contract, control point, within, follow up, disagree or rules silent. It judges no row again and works out no total and no share.
- Marks a share of exactly 10.0% within, and two card lines on one day as no split purchase, with the system's sentences.
- Where the contract's record and a clause of its signed text name different entities, gives each line and the month's share each way and chooses neither.
- Where one amount bills two categories, gives the system's sentence and the share each way, and marks the rows rules silent.
- Names a purchase split across days on one card in a row of its own, marked control point, with each line, its date and amount and the total, and names no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing to follow up; off-contract spend to follow up; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Block, cancel or change a purchasing card, or change or cancel an order.
- Write to a supplier or to an employee, or tell a cost centre anything.
- Work out a total, a share, a contract price difference or a percentage of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Show a card's number. A card is named by its holder.
- Guarantee the same words on every run. The review is a draft for the procurement lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the cost centre's entity, the suppliers and card holders from the register, the contracts and their clauses, so the agent reads neither the register nor the list of spend lines apart.
- The Contracts desk, which sends the cost centre's id and the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_off_contract_review` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft off-contract spend review. For the procurement lead. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Spend line cell is never a dash, and the last row is "Cost centre's month") with one row for each line, each control point and the month, and a last line that starts "Proposal:".
6. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Off-Contract Spend Review (automation)".
- **The form.** Two fields, "Cost centre" and "Month (name and year)".
- **What a run does.** It takes the message "Review off-contract spend for" the cost centre "for" the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, on the fourth working day of each month, one run for each cost centre with a spend line in the month before. October's runs were on 5 Nov 2026. With the company's date pinned at 30 Nov 2026, the next clock day, 4 Dec 2026, does not come, so the cases are run by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the procurement lead.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and how the clock starts one run for each cost centre.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`, each for October 2026:

- `CC-113`: one line on contract, one with no contract and one off contract, USD 90.00 above the contract price; the share exactly 10.0%, which is within. Proposal: nothing to follow up.
- `CC-115`: an LPG line from another supplier while a contract covers it, and a share of 30.0%. Proposal: off-contract spend to follow up.
- `CC-114`: three lines on one card to one supplier over 5 days, each under the limit and together USD 6,790.00: a control point in a row of its own. Proposal: a control point first.
- `CC-125`: a contract whose record covers the entity and whose signed clause does not: disagree, with the share 42.5% one way and 0.0% the other. Proposal: the records disagree.
- `CC-126`: one amount that bills van hire and fuel: rules silent, with the share 14.0% one way and 0.0% the other. Proposal: the rules do not cover it.
- `CC-199`: the company holds no such cost centre. Two sentences, and nothing is saved. `CC-115` for November 2026, a month not ended, and `CC-101` for September 2026, a month with no line, each get the system's sentence, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The procurement lead decides any follow-up with the cost centre, settles a disagreement between a contract's record and its signed text, and decides where the rules are silent. The agent decides nothing, judges no one and changes nothing.
