# Journal Entry Review

For a manual journal submitted for posting with its approval recorded, checks it against the ledger rules, one row for each check in a fixed order, so that the finance controller starts from a complete picture before posting it: debits against credits, the preparer against the approver, the approver's limit for manual journals on the date approved, the period by the three lock dates, a line on an account that takes automatic postings only, the supporting document, the journal a reversal names, and two flags, round amounts and an entry made outside working hours, each with the sentence of the company's ledger. Each control point is named in a row of its own, as the record that holds it, accusing no one. It posts nothing, corrects nothing and gives no score.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A manual journal submitted for posting, or the finance controller |
| How people meet it | A journal: the Close and controls desk. The finance controller can also start it from Work Room, Automations |
| Reads from | The company's ledger: the journal with its lines, approval, supporting documents and any delegation, the preparer and approver from the register, the lock dates and the system's measure of each of the nine checks, in one read |
| Changes | Saves a draft journal entry review. The draft posts nothing and leaves the journal in its state |

## What it does

- Reads the journal, every time. One read gives the journal as held (its entity, type, description, posting date, who or what entered it and when, the approver and when, its lines, its documents, the journal a reversal names and any delegation) and what the system worked out: the totals and their difference, whether the preparer is the approver, the approver's limit on the date approved, the lock dates, each line on an account marked automatic only, and a standing and a sentence for each of the nine checks.
- Writes nine rows in a fixed order, with the system's sentence and its standing as the mark: met, error, control point, flag, not flagged, disagree, rules silent or does not apply. It judges no row again and works out no total, limit, lock date or working day.
- Marks a total exactly on the approver's limit, a posting date the day after a lock date, and a journal the schedule made on a day that is not a working day as the system does, with the system's sentence: none of them is a finding. A posting date on a lock date is locked.
- Names no journal for a reversal that names none, even where another journal in the ledger holds the same amount.
- Where a supporting document gives another amount than the journal, shows both and chooses neither.
- Where the rules hold nothing for the case, such as an approval recorded under a delegation, marks the limit rules silent and gives the approver's own limit and the delegation's figure.
- Names a preparer who approved their own journal, an approver over the limit or with none, and a line on an account that takes automatic postings only, each in a row of its own, marked control point, with the record that holds it, and names no motive. A round amount and an entry outside working hours are flags, with no score.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to post; back to the preparer; a control point first; flags to weigh; the records disagree; or the rules do not cover it.

## What it does not do

- Post, approve, correct or reverse a journal, or send it back itself.
- Run a leading-digit test or any other test of a population on one journal, or give a score.
- Name a journal for a reversal on its amount.
- Work out a total, a difference, a limit, a lock date or a working day of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.

## What you set up

- No model: the workflow has no model step.
- The company's ledger, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review read already gives the preparer and approver from the register, the approval limit and the lock dates, so the agent reads neither the register nor the rules apart.
- The Close and controls desk, which sends the journal's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Journal Entry Review".
- **The form.** One field, "Journal", the journal's id.
- **What else starts it.** A manual journal submitted for posting: the company's arrival `manual-journal` adds a journal from JE-8170 upward and starts one run for it. A recurring journal the system's schedule makes waits for approval in the same way and is reviewed by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `JE-8101`: a depreciation journal made by the schedule on a day that is not a working day, not flagged. Proposal: ready to post.
- `JE-8102`: out of balance by USD 27.00, dated on the month lock date, no document, a reversal that names no journal. Proposal: back to the preparer.
- `JE-8103`: the preparer approved the journal, and a line is on trade payables, two control points. Proposal: a control point first.
- `JE-8104`: exactly on the approver's limit and a reversal that names its journal, neither a finding; a round amount and an entry on a Sunday night, two flags. Proposal: flags to weigh.
- `JE-8105`: the vendor's statement of loads gives USD 3,600.00 more than the journal. Proposal: the records disagree.
- `JE-8106`: an approval recorded under a delegation, which the rules do not cover. Proposal: the rules do not cover it.
- `JE-8199`: not held. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The finance controller posts a journal, sends it back to the preparer and settles a disagreement between two records. The agent decides nothing, judges no one and changes nothing.
