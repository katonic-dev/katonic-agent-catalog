# Contract Renewal Watch

Each working day, or for one contract when a member of the procurement team asks, sets out each active contract whose notice date falls in the next 60 days, so that the category manager named on each contract starts from a complete picture: the renewal type, the end date, the notice period, the notice date the company procurement system works out in calendar or working days as the contract says, the next term against the five years a contract may run, the spend of the last twelve months against the yearly value, and any price review falling due, each with the system's sentence. Spend more than 10.0% above the yearly value is named as a control point in a row of its own, as the records that hold it, accusing no one. It renews nothing, gives no notice and writes to no supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day at 07:00, for today, or a member of the procurement team, for one contract or for today |
| How people meet it | The Contracts desk, for the category manager of each contract listed. Staff can also start it from Work Room, Automations |
| Reads from | The company's procurement system: the contracts with their suppliers, category managers, clauses of the signed text on the term and the category spend, the notice dates, the next terms, the spend against the yearly value, the price reviews and the system's measure of each contract, in one read |
| Changes | Saves a draft renewal watch. The draft renews nothing and leaves every contract as it was |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the watch, every time. One read gives each contract read (its record with the supplier from the register and the category manager, the clauses of its signed text that give an end date, a notice period or a renewal term, and its spend rows) and what the system worked out: the window, the notice date each way the records give it with how it was counted and any holiday left out, its days ahead, the next term against the last allowed day, the spend against the yearly value, any price review in the window, and a standing and three table cells for each row. For today the system reads every active contract whose notice date falls in the window, in the order of the earliest notice date.
- Writes one row for each contract and each control point the system gives, with the system's cells and its standing as the mark: renew, give notice, review terms, nothing due, control point, disagree or rules silent. It judges no row again and works out no date, no count of days and no percentage.
- Marks a notice date exactly 60 days ahead as in the window, a next term ending exactly on the last allowed day as within, and spend exactly 10.0% above the yearly value as no control point, with the system's sentences.
- Where the contract's record and a clause of its signed text give a different notice period, shows the notice date each way and chooses neither.
- Where a contract renews in a way the rules do not cover, gives the system's sentence and marks the row rules silent.
- Names spend more than 10.0% above the yearly value in a row of its own, marked control point, with both figures, and names no motive.
- Saves the watch as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a renewal to decide; give notice; review terms; nothing due; the records disagree; or the rules do not cover it.

## What it does not do

- Renew a contract, give notice, take up or let lapse an option, or review a contract's terms.
- Write to a supplier or tell anyone anything.
- Work out a notice date, a count of days, a last allowed day, a spend or a percentage of its own, or mark a row by its own reading.
- Judge a supplier or a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The watch is a draft for the category manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The watch read already gives each contract's supplier and category manager from the register, its clauses and its spend, and for today it finds the contracts in the window itself, so the agent reads neither the register nor the list of contracts apart.
- The Contracts desk, which sends the contract's id or today, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. Since 30 November 2026 a workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_renewal_watch` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft renewal watch. For the category manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Contract cell is never a dash) with one row for each contract and each control point, and a last line that starts "Proposal:".
6. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Contract Renewal Watch (automation)".
- **The form.** One field, "Contract id or today".
- **What a run does.** It takes the message "Prepare the renewal watch for" with the contract's id or today. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each working day at 07:00, with the field set to today. On the invented company, whose date is pinned at 30 November 2026, the clock's run is the watch for that day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the category manager of each contract it lists.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CTR-8601`: notice date 29 Jan 2027, 40 working days before the end with a holiday left out, exactly 60 days ahead, and a next term ending exactly on the last allowed day. Renew. Proposal: a renewal to decide.
- `CTR-8602`: the next term would run past five years, and spend exactly 10.0% above the yearly value, which is not a control point. Proposal: give notice.
- `CTR-8603`: a price review on 1 Jan 2027, and spend 113.1% of the yearly value in a control point row of its own. Proposal: review terms.
- `CTR-8604`: a fixed-end contract whose notice date is 61 days ahead, one day past the window. Proposal: nothing due.
- `CTR-8605`: the record gives 90 days' notice and the signed clause 60: disagree. Proposal: the records disagree.
- `CTR-8606`: a contract that continues month to month: rules silent. Proposal: the rules do not cover it.
- `today`: the six rows in the window, in the order of their notice dates. Proposal: the rules do not cover it.
- `CTR-8699`: the system holds no such contract. Two sentences, and nothing is saved. `CTR-8650`, a draft, and a date other than today each get the system's sentence, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The category manager named on each contract decides whether it renews, gives any notice to the supplier, reviews its terms, settles a disagreement between the record and the signed text, and decides where the rules are silent. The agent decides nothing, judges no one and changes nothing.
