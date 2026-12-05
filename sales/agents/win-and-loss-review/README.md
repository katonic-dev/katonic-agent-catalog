# Win and Loss Review

Each month, for the month just ended, or for one month by hand, reviews the deals closed won and closed lost in the month: how many and for how much, one row for each group of outcome and recorded reason with its deals, then the deals with no reason, the reasons recorded late and the deals reopened since, as the sales system works them out. A reason recorded more than 30 days after the close is a control point, accusing no one. It prepares the review for the sales director. It records no reason and changes no deal.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first day of each month at 07:00, for the month just ended, or a member of the sales team by hand, for one month |
| How people meet it | Work Room, Automations, with the form, and a clock |
| Reads from | The company's sales system: the deals closed won and closed lost in the month with their recorded reasons, when each reason was recorded and whether a deal was reopened, and the system's measure of each group and check, in one read |
| Changes | Saves a draft review, kept as WLR-<month>. The draft records no reason and changes no deal |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the review, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: given, not met, nothing found, control point, rules silent. It works out no figure and judges no row again.
- A reason recorded exactly 30 days after the deal's close is not late: the system's sentence says so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the sales director, the rules do not cover it; for the sales director, a control point first; back to the owners, reasons to record; for the sales director, the review is complete.

## What it does not do

- Record or change a reason, change a deal, close a review or write to an owner or a customer.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_win_loss_review` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft win and loss review. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Group or check cell is never a dash), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Win and Loss Review".
- **The form.** One field, "Month (2026-01) or last month": the month, as the year and two digits, or the words last month.
- **What a run does.** It takes the message "Review the wins and losses of {{month}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** On the first day of each month at 07:00, for the month just ended. A schedule carries fixed values and cannot name the month before, so it carries the words last month in the form's field, and the sales system reads them as the month before the company's date and names it. Staff starting it by hand give the month as the year, a hyphen and two digits, for example 2026-01.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `WLR-2026-01`: every deal holds a reason; one recorded exactly 30 days after the close (must not fire). Proposal: for the sales director, the review is complete.
- `WLR-2026-02`: a deal with no reason. Proposal: back to the owners, reasons to record.
- `WLR-2026-03`: a reason recorded 45 days after the close: a control point. Proposal: for the sales director, a control point first.
- `WLR-2026-04`: a deal reopened since: the rules are silent. Proposal: for the sales director, the rules do not cover it.
- `last month (WLR-2026-10)`: the month just ended at the company's date (last month), with four deals that hold no reason. Proposal: back to the owners, reasons to record.
- `WLR-2026-12`: the system answers 409: "A review is prepared for a month that has ended; December 2026 has not. Nothing was read or saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_win_and_loss_review.py`](../../../demo-company/tests/test_workflow_steps_sales_win_and_loss_review.py) holds the workflow form to every case above.

## Where it stops for a person

The sales director decides, and each owner records a missing reason. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
