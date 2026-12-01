# Matter Budget Report

Each month, once for each open matter with a budget, or for one matter and month by hand, sets out each phase's budget against the spend the law firms invoiced to the month's end, within, near or over, the matter's total and the month's spend, each with the company legal system's sentence, so that the matter's responsible lawyer starts from a complete picture. A firm billing the matter with no engagement on it is named as a control point in a row of its own, as the record that holds it, accusing no one. Spend in a phase the budget does not hold is marked rules silent. It changes no budget and pays nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the fourth working day of each month at 08:00, for the month before, once for each open matter with a budget; or a member of the legal team by hand, for one matter and month |
| How people meet it | A matter budget: the Matters desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the matter with its budget by phase, its engagements with their fees estimates, the responsible lawyer, the invoices on the matter to the month's end, and the system's measure of each matter budget rule, in one read |
| Changes | Saves a draft report for the matter and month. The draft changes no budget |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the matter's budget for the month, every time. One read gives the matter as held and what the system worked out: the spend by phase, the total, the month's spend, a standing and a sentence for each row, and the proposal the rules give.
- Writes one row for each phase in the budget's order, each phase outside it, each firm not engaged and the matter's total last, with the system's sentence, its share and its standing as the mark: within, near, over, control point, disagree or rules silent. It works out no figure and judges no row again.
- Marks a phase at exactly 100.0% of its budget near, not over, with the system's sentence.
- Gives the matter's total and the month's spend as the system gives them.
- Where the matter's budget record and the engagement's fees estimate give a different total, gives the share each way and chooses neither.
- Where the firms invoiced a phase the budget does not hold, gives the spend and marks it rules silent; the spend is counted in the total.
- Names an invoice on the matter from a firm with no engagement on it in a row of its own, marked control point, and names no person or firm as to blame and no motive.
- Saves the report as a draft for the matter and month, and says it was saved only if the system's reply says so.
- Ends with one proposal line: within budget; near the budget; over budget; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a budget or a phase, or ask the general counsel to change one.
- Approve or pay an invoice, or write to a firm.
- Work out a spend, a share or a total of its own, or mark a row by its own reading.
- Report a month that has not ended, or a matter with no budget.
- Judge a person or a firm, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The report is a draft for the responsible lawyer. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Matters desk, which sends the matter's id and the month, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): two Code steps take the matter and the month, a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft. No model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_matter_budget_report` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft matter budget report. For the responsible lawyer. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Phase or check cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Matter Budget Report".
- **The form.** Two fields, "Matter" (the matter's id) and "Month (name and year)".
- **What a run does.** It takes the message "Prepare the budget report for" with the matter's id, "for" and the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A clock, on the fourth working day of each month at 08:00, one schedule for each open matter with a budget, each carrying its matter's id and the month before. October's runs were on 5 Nov 2026 and the next clock day is 4 Dec 2026, so on the invented company, whose date is pinned at 30 Nov 2026, every case is run by hand.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and how the clock is set to start one run for each matter with the month before.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`, each for October 2026:

- `MAT-4401`: every phase within; total USD 18,000.00 of USD 80,000.00, 22.5%. Proposal: within budget.
- `MAT-4402`: pleadings USD 20,000.00 of USD 20,000.00, exactly 100.0%: near, not over. Proposal: near the budget.
- `MAT-4403`: pleadings 112.5%: over; total 87.1%, near. Proposal: over budget.
- `MAT-4404`: OCI-4621 from Brindle and Coombe, USD 1,800.00, with no engagement on the matter: a control point. Proposal: a control point first.
- `MAT-4405`: total 84.0% of the budget record, near, and 70.0% of ENG-4705's estimate, within: disagree. Proposal: the records disagree.
- `MAT-4406`: USD 2,400.00 on mediation, a phase the budget does not hold: rules silent. Proposal: the rules do not cover it.
- `MAT-4402` for November 2026: the system's sentence that the month has not ended, and nothing is saved. `MAT-4411`: the system's sentence that it holds no budget.
- `MAT-4499`: the system holds no such matter. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented. Nothing here is legal advice.

## Where it stops for a person

The matter's responsible lawyer decides whether the budget stands or asks the general counsel to change it, settles a budget record that disagrees with the fees estimate, decides how spend in a phase the budget does not hold is treated, and decides what is done about a firm billing with no engagement. The agent decides nothing, judges no one and changes nothing.
